import socket  # noqa: F401


class HTTPRequest:
    def __init__(self, data: bytes):
        self.data = data.decode()
        self.method, self.path, self.protocol = self.data.split('\r\n')[0].split()


class HTTPResponse:
    def __init__(self, status_code: int):
        self.status_code = status_code

    def __str__(self):
        STATUS_CODE_STRINGS = {
            200: "OK",
            404: "Not Found",
        }

        return f"HTTP/1.1 {self.status_code} {STATUS_CODE_STRINGS[self.status_code]}{'\r\n'}{'\r\n'}"


def main():
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!")

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    while True: 
        client_socket, client_address = server_socket.accept() 

        data = client_socket.recv(1024)
        if not data:
            client_socket.close()
            continue

        request = HTTPRequest(data)

        # --- ROUTING LOGIC ---

        # 1. Home Route
        if request.path == "/":
            response = b"HTTP/1.1 200 OK\r\n\r\n"

        # 2. Echo Route: reflect the path segment back
        elif request.path.startswith("/echo/"):
            content = request.path[len("/echo/"):] # Get text after /echo/
            content_bytes = content.encode()
            
            # Build the headers as a string, then encode, then add the body bytes
            headers = (
                f"HTTP/1.1 200 OK\r\n"
                f"Content-Type: text/plain\r\n"
                f"Content-Length: {len(content_bytes)}\r\n"
                f"\r\n"
            ).encode()
            
            response = headers + content_bytes

        # 3. 404 Route
        else:
            response = b"HTTP/1.1 404 Not Found\r\n\r\n"

        
        client_socket.sendall(response)
        client_socket.close()


if __name__ == "__main__":
    main()
