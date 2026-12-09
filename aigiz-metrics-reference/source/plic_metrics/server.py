"""Authenticated HTTP exporter bound exclusively to IPv4 loopback."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import hmac
import threading

from .openmetrics import render_openmetrics


LOOPBACK_ADDRESS = "127.0.0.1"


class LoopbackMetricsServer:
    """Small synchronous server; no host parameter is exposed by design."""

    def __init__(self, aggregator, token: str, port: int = 0) -> None:
        if not isinstance(token, str) or len(token) < 32 or not token.isascii():
            raise ValueError("token must be at least 32 ASCII characters")
        if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
            raise ValueError("port must be between 0 and 65535")
        self._aggregator = aggregator
        self._token = token
        self._server = _create_server(aggregator, token, port)
        self._thread: threading.Thread | None = None

    @property
    def address(self) -> tuple[str, int]:
        host, port = self._server.server_address[:2]
        return str(host), int(port)

    @property
    def token(self) -> str:
        """The ephemeral token is exposed only to the local parent process."""
        return self._token

    def start(self) -> None:
        if self._thread is not None:
            raise RuntimeError("metrics server already started")
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        if self._thread is not None:
            self._server.shutdown()
            self._thread.join(timeout=2)
            self._thread = None
        self._server.server_close()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()


def _create_server(aggregator, token: str, port: int) -> HTTPServer:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def setup(self) -> None:
            super().setup()
            self.connection.settimeout(2)

        def do_GET(self) -> None:
            if self.path != "/metrics":
                self._respond(404, b"not found\n", "text/plain; charset=utf-8")
                return
            authorization = self.headers.get("Authorization", "")
            expected = f"Bearer {token}"
            if not hmac.compare_digest(authorization, expected):
                self._respond(401, b"unauthorized\n", "text/plain; charset=utf-8")
                return
            body = render_openmetrics(aggregator.snapshot()).encode("utf-8")
            self._respond(
                200,
                body,
                "application/openmetrics-text; version=1.0.0; charset=utf-8",
            )

        def do_POST(self) -> None:
            self._respond(405, b"method not allowed\n", "text/plain; charset=utf-8")

        def do_PUT(self) -> None:
            self._respond(405, b"method not allowed\n", "text/plain; charset=utf-8")

        def do_DELETE(self) -> None:
            self._respond(405, b"method not allowed\n", "text/plain; charset=utf-8")

        def _respond(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True

        def log_message(self, format_string: str, *args) -> None:
            return

    server = HTTPServer((LOOPBACK_ADDRESS, port), Handler)
    server.timeout = 1
    return server
