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


def handle_request(client_socket):
    try:
        data = client_socket.recv(1024)
        if not data:
            return

        request = HTTPRequest(data)

        # --- ROUTING LOGIC ---
        if request.path == "/":
            response = b"HTTP/1.1 200 OK\r\n\r\n"
        
        elif request.path == "/user-agent":
            user_agent = request.headers.get("user-agent", "")
            body = user_agent.encode()
            response = (
                f"HTTP/1.1 200 OK\r\n"
                f"Content-Type: text/plain\r\n"
                f"Content-Length: {len(body)}\r\n"
                f"\r\n"
            ).encode() + body

        elif request.path.startswith("/echo/"):
            content = request.path[len("/echo/"):]
            body = content.encode()
            response = (
                f"HTTP/1.1 200 OK\r\n"
                f"Content-Type: text/plain\r\n"
                f"Content-Length: {len(body)}\r\n"
                f"\r\n"
            ).encode() + body

        else:
            response = b"HTTP/1.1 404 Not Found\r\n\r\n"

        client_socket.sendall(response)
    finally:
        # Always close the socket when the thread is done
        client_socket.close()


def main():
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!")

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    while True: 
        # The main thread stops here until a new person connects
        client_socket, client_address = server_socket.accept() 
        
        # Create a new thread for this specific client
        # Pass the 'client_socket' to the 'handle_request' function
        new_thread = threading.Thread(target=handle_request, args=(client_socket,))
        
        # Start the thread (it runs 'handle_request' in the background)
        new_thread.start()


if __name__ == "__main__":
    main()
