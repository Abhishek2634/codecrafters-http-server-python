import socket
import threading
import sys
import os
import gzip

class HTTPRequest:
    def __init__(self, data: bytes):
        # 1. Split data into "Headers part" and "Body part" using the blank line (\r\n\r\n)
        parts = data.split(b"\r\n\r\n", 1)
        header_section = parts[0].decode()
        # The body remains as bytes (important for file writing)
        self.body = parts[1] if len(parts) > 1 else b""

        lines = header_section.split('\r\n')
        
        # 2. Parse Request Line
        self.method, self.path, self.protocol = lines[0].split()
        
        # 3. Parse Headers
        self.headers = {}
        for line in lines[1:]:
            if ":" in line:
                key, value = line.split(":", 1)
                self.headers[key.strip().lower()] = value.strip()

def handle_request(client_socket, directory):
    try:
        while True:
            data = client_socket.recv(1024)
            if not data:
                return
            
            request = HTTPRequest(data)

            # --- ROUTING LOGIC ---

            # PATH: /files/{filename}
            if request.path.startswith("/files/"):
                filename = request.path[len("/files/"):]
                filepath = os.path.join(directory, filename)

                # --- CASE 1: GET (Reading a file) ---
                if request.method == "GET":
                    if os.path.exists(filepath):
                        with open(filepath, "rb") as f:
                            content = f.read()
                        headers = (
                            f"HTTP/1.1 200 OK\r\n"
                            f"Content-Type: application/octet-stream\r\n"
                            f"Content-Length: {len(content)}\r\n\r\n"
                        ).encode()
                        response = headers + content
                    else:
                        response = b"HTTP/1.1 404 Not Found\r\n\r\n"

                # --- CASE 2: POST (Creating a file) ---
                elif request.method == "POST":
                    # Write the request body to the file
                    # Use "wb" to write in binary mode
                    with open(filepath, "wb") as f:
                        f.write(request.body)
                    
                    # Success response code for POST
                    response = b"HTTP/1.1 201 Created\r\n\r\n"

            # --- OTHER ROUTES ---
            elif request.path == "/user-agent":
                user_agent = request.headers.get("user-agent", "")
                body = user_agent.encode()
                response = (f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(body)}\r\n\r\n").encode() + body

            elif request.path.startswith("/echo/"):
                content = request.path[len("/echo/"):]
                body = content.encode()
                
                # 1. Check if the client supports gzip
                # We look for "gzip" in the "Accept-Encoding" header
                accept_encoding = request.headers.get("accept-encoding", "")
                supported_encodings = [e.strip() for e in accept_encoding.split(",")]
                
                encoding_header = ""
                if "gzip" in supported_encodings:
                    encoding_header = "Content-Encoding: gzip\r\n"
                    # 2. Actually compress the body
                    body = gzip.compress(body)

                # 3. Build the response
                # Note: Content-Length must be the length of the body AFTER compression
                headers = (
                    f"HTTP/1.1 200 OK\r\n"
                    f"{encoding_header}"
                    f"Content-Type: text/plain\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    f"\r\n"
                ).encode()
                
                response = headers + body

            elif request.path == "/":
                response = b"HTTP/1.1 200 OK\r\n\r\n"

            else:
                response = b"HTTP/1.1 404 Not Found\r\n\r\n"

            client_socket.sendall(response)
            
            if request.headers.get("connection", "").lower() == "close":
                break
    finally:
        client_socket.close()

def main():
    directory = "."
    if len(sys.argv) >= 3 and sys.argv[1] == "--directory":
        directory = sys.argv[2]

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    while True: 
        client_socket, client_address = server_socket.accept() 
        threading.Thread(target=handle_request, args=(client_socket, directory)).start()

if __name__ == "__main__":
    main()