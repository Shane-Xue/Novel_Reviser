import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from server.config import get_ipv4_fallback_host, get_port, get_server_host, prefer_dual_stack
from server.routes import handle_get, handle_post


class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        handle_get(self)

    def do_POST(self) -> None:
        handle_post(self)

    def log_message(self, fmt: str, *args) -> None:
        return


class DualStackServer(ThreadingHTTPServer):
    address_family = socket.AF_INET6

    def get_request(self):
        request_socket, client_address = super().get_request()
        print(f"Inbound connection established from {client_address[0]}:{client_address[1]}")
        return request_socket, client_address

    def server_bind(self) -> None:
        if prefer_dual_stack() and socket.has_dualstack_ipv6():
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


class LoggingThreadingHTTPServer(ThreadingHTTPServer):
    def get_request(self):
        request_socket, client_address = super().get_request()
        print(f"Inbound connection established from {client_address[0]}:{client_address[1]}")
        return request_socket, client_address


def main() -> None:
    port = get_port()
    host = get_server_host()

    try:
        if ":" in host:
            server = DualStackServer((host, port), RequestHandler)
            bind_mode = (
                "dual-stack IPv6/IPv4"
                if prefer_dual_stack() and socket.has_dualstack_ipv6()
                else "IPv6"
            )
        else:
            server = LoggingThreadingHTTPServer((host, port), RequestHandler)
            bind_mode = "IPv4"
    except OSError:
        host = get_ipv4_fallback_host()
        server = LoggingThreadingHTTPServer((host, port), RequestHandler)
        bind_mode = "IPv4 fallback"

    print(f"Novel Reviser running on http://{host}:{port} ({bind_mode})")
    server.serve_forever()
