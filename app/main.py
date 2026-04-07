import socket  # noqa: F401
import threading


class HTTPRequest:
    def __init__(self, data: bytes):
        self.raw_string = data.decode()
        lines = self.raw_string.split('\r\n')
        
        # 1. Parse Request Line (Method, Path, Protocol)
        self.method, self.path, self.protocol = lines[0].split()
        
        # 2. Parse Headers into a dictionary
        self.headers = {}
        for line in lines[1:]:
            if line == "":  # Blank line signals end of headers
                break
            if ":" in line:
                key, value = line.split(":", 1)
                # Store keys as lowercase for case-insensitive lookup
                self.headers[key.strip().lower()] = value.strip()

class HTTPResponse:
    def __init__(self, status_code: int):
        self.status_code = status_code

    def __str__(self):
        STATUS_CODE_STRINGS = {
            200: "OK",
            404: "Not Found",
        }

        return f"HTTP/1.1 {self.status_code} {STATUS_CODE_STRINGS[self.status_code]}{'\r\n'}{'\r\n'}"


def handle_request(connection, address):
    request = connection.recv(1024)
    request_line = request.split(b"\r\n")[0]
    target = request_line.split(b" ")[1]
    headers = request.split(b"\r\n")[1:-1]

    if target == b"/":
        response = ok()
    elif target.startswith(b"/user-agent"):
        response = user_agent(headers)
    elif target.startswith(b"/echo"):
        response = echo(target)
    else:
        response = not_found()

    connection.sendall(response)
    connection.close()


def main():
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!")

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    while True: 
        client_socket, client_address = server_socket.accept() 
        threading.Thread(target=handle_request, args=(client_socket, client_address)).start()

        data = client_socket.recv(1024)
        if not data:
            client_socket.close()
            continue

        request = HTTPRequest(data)

        # --- ROUTING LOGIC ---

        # 1. Home Route
        if request.path == "/":
            response = b"HTTP/1.1 200 OK\r\n\r\n"

        elif request.path == "/user-agent":
        # Get the value from our header dictionary
            user_agent_value = request.headers.get("user-agent", "")
            body_bytes = user_agent_value.encode()
            
            headers = (
                f"HTTP/1.1 200 OK\r\n"
                f"Content-Type: text/plain\r\n"
                f"Content-Length: {len(body_bytes)}\r\n"
                f"\r\n"
            ).encode()
            response = headers + body_bytes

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
