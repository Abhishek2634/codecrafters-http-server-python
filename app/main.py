import socket
import threading
import sys
import os
import gzip
import argparse
from pathlib import Path
from typing import Any

class HTTPRequest:
    def __init__(self, data: bytes):
        # Split data into "Headers part" and "Body part"
        parts = data.split(b"\r\n\r\n", 1)
        header_section = parts[0].decode()
        self.body = parts[1] if len(parts) > 1 else b""

        lines = header_section.split('\r\n')
        self.method, self.path, self.protocol = lines[0].split()
        
        # Parse Headers (stored as lowercase for easy lookup)
        self.headers = {}
        for line in lines[1:]:
            if ":" in line:
                key, value = line.split(":", 1)
                self.headers[key.strip().lower()] = value.strip()

def make_response(
    status_code: int,
    body: bytes = b"",
    data: bytes = b"",
    request_headers: dict[str, str] = {},
) -> bytes:
    # 1. Determine Status Text
    status_map = {200: "OK", 201: "Created", 404: "Not Found"}
    status_text = status_map.get(status_code, "OK")

    headers = []
    
    # 2. Handle Compression (Gzip)
    # Check "accept-encoding" from the request
    encoding = request_headers.get("accept-encoding", "")
    if "gzip" in [e.strip() for e in encoding.split(",")]:
        headers.append("Content-Encoding: gzip")
        if body: body = gzip.compress(body)
        if data: data = gzip.compress(data)

    # 3. Set Content Type and Length
    if body:
        headers.append("Content-Type: text/plain")
        headers.append(f"Content-Length: {len(body)}")
    elif data:
        headers.append("Content-Type: application/octet-stream")
        headers.append(f"Content-Length: {len(data)}")
    else:
        # If no body, we still need content-length: 0 for some clients
        headers.append("Content-Length: 0")

    # 4. Handle Persistent Connection
    if request_headers.get("connection") == "close":
        headers.append("Connection: close")

    # 5. Build Final Byte String
    headers_string = "\r\n".join(headers)
    if headers_string:
        headers_string = "\r\n" + headers_string

    return (
        f"HTTP/1.1 {status_code} {status_text}{headers_string}\r\n\r\n".encode()
        + body
        + data
    )

def handle_request(client_socket, directory):
    try:
        while True:
            data = client_socket.recv(4096)
            if not data:
                break
            
            request = HTTPRequest(data)
            response = b""

            # --- ROUTING LOGIC ---
            
            # 1. Home
            if request.path == "/":
                response = make_response(200, request_headers=request.headers)

            # 2. Echo
            elif request.path.startswith("/echo/"):
                payload = request.path[len("/echo/"):]
                response = make_response(200, body=payload.encode(), request_headers=request.headers)

            # 3. User-Agent
            elif request.path == "/user-agent":
                ua = request.headers.get("user-agent", "")
                response = make_response(200, body=ua.encode(), request_headers=request.headers)

            # 4. Files
            elif request.path.startswith("/files/"):
                filename = request.path[len("/files/"):]
                full_path = Path(directory) / filename

                if request.method == "GET":
                    if full_path.exists():
                        file_data = full_path.read_bytes()
                        response = make_response(200, data=file_data, request_headers=request.headers)
                    else:
                        response = make_response(404)
                
                elif request.method == "POST":
                    full_path.write_bytes(request.body)
                    response = make_response(201, request_headers=request.headers)

            # 5. Default 404
            else:
                response = make_response(404)

            client_socket.sendall(response)

            # Break loop if connection should close
            if request.headers.get("connection") == "close":
                break
    finally:
        client_socket.close()

def main():
    # --- ARGUMENT PARSING ---
    parser = argparse.ArgumentParser(description="My Python HTTP Server")
    parser.add_argument("-d", "--directory", default=".", help="Directory to serve files from")
    args = parser.parse_args()

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    print(f"Serving files from {args.directory} on port 4221...")

    while True: 
        client_socket, client_address = server_socket.accept() 
        threading.Thread(target=handle_request, args=(client_socket, args.directory)).start()

if __name__ == "__main__":
    main()