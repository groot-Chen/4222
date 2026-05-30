"""TCP server implementation for the performance experiment."""

from __future__ import annotations

import argparse
from pathlib import Path
import socket
import sys
import threading

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.protocol import build_ack, parse_message, recv_frame, send_frame


class TCPServer:
    """Length-prefixed TCP server that ACKs each received message."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5001,
        *,
        max_clients: int | None = None,
        socket_timeout: float = 0.5,
        ready_event: threading.Event | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.max_clients = max_clients
        self.socket_timeout = socket_timeout
        self.ready_event = ready_event or threading.Event()
        self.stop_event = threading.Event()
        self.actual_port = port
        self.received_messages = 0

    def stop(self) -> None:
        """Request server shutdown and unblock ``accept`` if necessary."""

        self.stop_event.set()
        try:
            with socket.create_connection((self.host, self.actual_port), timeout=0.2):
                pass
        except OSError:
            pass

    def serve(self) -> None:
        """Serve TCP clients until stopped or ``max_clients`` is reached."""

        served_clients = 0
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_sock:
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_sock.bind((self.host, self.port))
            self.actual_port = int(server_sock.getsockname()[1])
            server_sock.listen()
            server_sock.settimeout(self.socket_timeout)
            self.ready_event.set()

            while not self.stop_event.is_set():
                if self.max_clients is not None and served_clients >= self.max_clients:
                    break
                try:
                    conn, address = server_sock.accept()
                except socket.timeout:
                    continue
                with conn:
                    conn.settimeout(self.socket_timeout)
                    self._handle_client(conn, address)
                served_clients += 1

    def _handle_client(
        self, conn: socket.socket, address: tuple[str, int]
    ) -> None:
        """Read frames from one TCP client and ACK valid messages."""

        del address
        while not self.stop_event.is_set():
            try:
                frame = recv_frame(conn)
            except socket.timeout:
                continue
            except (OSError, ValueError):
                break
            if frame is None:
                break
            try:
                message = parse_message(frame)
            except ValueError:
                continue
            self.received_messages += 1
            send_frame(conn, build_ack(message.sequence_number))


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the TCP experiment server.")
    parser.add_argument("--host", default="127.0.0.1", help="Host/IP to bind")
    parser.add_argument("--port", type=int, default=5001, help="TCP port to bind")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    server = TCPServer(args.host, args.port)
    print(f"TCP server listening on {args.host}:{args.port}. Press Ctrl+C to stop.")
    try:
        server.serve()
    except KeyboardInterrupt:
        server.stop()
        print("\nTCP server stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
