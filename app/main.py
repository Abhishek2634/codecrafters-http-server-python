import socket
import threading
import sys
import os

class HTTPRequest:
    def __init__(self, data: bytes):
        self.raw_string = data.decode()
        lines = self.raw_string.split('\r\n')
        
        # Parse Request Line
        self.method, self.path, self.protocol = lines[0].split()
        
        # Parse Headers
        self.headers = {}
        for line in lines[1:]:
            if line == "":
                break
            if ":" in line:
                key, value = line.split(":", 1)
                self.headers[key.strip().lower()] = value.strip()

def handle_request(client_socket, directory):
    try:
        data = client_socket.recv(1024)
        if not data:
            return
        
        request = HTTPRequest(data)

        # --- ROUTING LOGIC ---

        # 1. Files Route (/files/{filename})
        if request.path.startswith("/files/"):
            filename = request.path[len("/files/"):]
            filepath = os.path.join(directory, filename)

            if os.path.exists(filepath):
                # Read the file in binary mode
                with open(filepath, "rb") as f:
                    body = f.read()
                
                headers = (
                    f"HTTP/1.1 200 OK\r\n"
                    f"Content-Type: application/octet-stream\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    f"\r\n"
                ).encode()
                response = headers + body
            else:
                response = b"HTTP/1.1 404 Not Found\r\n\r\n"

        # 2. User-Agent Route
        elif request.path == "/user-agent":
            user_agent = request.headers.get("user-agent", "")
            body = user_agent.encode()
            headers = (
                f"HTTP/1.1 200 OK\r\n"
                f"Content-Type: text/plain\r\n"
                f"Content-Length: {len(body)}\r\n"
                f"\r\n"
            ).encode()
            response = headers + body

        # 3. Echo Route
        elif request.path.startswith("/echo/"):
            content = request.path[len("/echo/"):]
            body = content.encode()
            headers = (
                f"HTTP/1.1 200 OK\r\n"
                f"Content-Type: text/plain\r\n"
                f"Content-Length: {len(body)}\r\n"
                f"\r\n"
            ).encode()
            response = headers + body

        # 4. Home Route
        elif request.path == "/":
            response = b"HTTP/1.1 200 OK\r\n\r\n"

        # 5. 404 Default
        else:
            response = b"HTTP/1.1 404 Not Found\r\n\r\n"

        client_socket.sendall(response)
    finally:
        client_socket.close()

def main():
    # --- GET DIRECTORY FROM ARGUMENTS ---
    # Usage: python3 server.py --directory /tmp/
    directory = "." # Default to current directory
    if len(sys.argv) >= 3 and sys.argv[1] == "--directory":
        directory = sys.argv[2]

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    
    while True: 
        client_socket, client_address = server_socket.accept() 
        # Pass the directory to the handler thread
        t = threading.Thread(target=handle_request, args=(client_socket, directory))
        t.start()

if __name__ == "__main__":
    main()