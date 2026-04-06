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

    # TODO: Uncomment the code below to pass the first stage
    #
    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    client_socket, client_address = server_socket.accept() # wait for client

    data = client_socket.recv(1024)
    request = HTTPRequest(data)

    # response = HTTPResponse(200) if request.path == "/" else HTTPResponse(404)
    if request.path == "/":
        response = b"HTTP/1.1 200 OK\r\n\r\n"

    # Route: /echo/{str} - reflect the path segment back as the response body
    elif request.path.startswith("/echo/"):
        body = request.path[len("/echo/") :]  # everything after "/echo/"
        body_bytes = body.encode()
        response = (
            f"HTTP/1.1 200 OK\r\n"
            f"Content-Type: text/plain\r\n"
            f"Content-Length: {len(body_bytes)}\r\n"
            f"\r\n"
        ).encode() + body_bytes

    else:
        response = b"HTTP/1.1 404 Not Found\r\n\r\n"

    # Send the response back to the client
    client_socket.sendall(response.__str__().encode())
    client_socket.close()


if __name__ == "__main__":
    main()
