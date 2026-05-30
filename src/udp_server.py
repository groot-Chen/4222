"""UDP server implementation for the performance experiment."""

from __future__ import annotations

import argparse
from pathlib import Path
import random
import socket
import sys
import threading
import time

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.protocol import build_ack, parse_message


class UDPServer:
    """UDP server that ACKs datagrams and can simulate application-level loss."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5002,
        *,
        expected_messages: int | None = None,
        udp_loss_rate: float = 0.0,
        socket_timeout: float = 0.2,
        ready_event: threading.Event | None = None,
        random_seed: int | None = None,
    ) -> None:
        if not 0.0 <= udp_loss_rate <= 1.0:
            raise ValueError("udp_loss_rate must be between 0.0 and 1.0")
        self.host = host
        self.port = port
        self.expected_messages = expected_messages
        self.udp_loss_rate = udp_loss_rate
        self.socket_timeout = socket_timeout
        self.ready_event = ready_event or threading.Event()
        self.random = random.Random(random_seed)
        self.stop_event = threading.Event()
        self.actual_port = port
        self.received_datagrams = 0
        self.acknowledged_datagrams = 0

    def stop(self) -> None:
        """Request server shutdown and send one dummy datagram to unblock recv."""

        self.stop_event.set()
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.sendto(b"", (self.host, self.actual_port))
        except OSError:
            pass

    def serve(self) -> None:
        """Serve UDP datagrams until stopped or expected count is reached."""

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server_sock:
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_sock.bind((self.host, self.port))
            self.actual_port = int(server_sock.getsockname()[1])
            server_sock.settimeout(self.socket_timeout)
            self.ready_event.set()
            last_activity = time.perf_counter()

            while not self.stop_event.is_set():
                if (
                    self.expected_messages is not None
                    and self.received_datagrams >= self.expected_messages
                ):
                    break
                try:
                    data, client_address = server_sock.recvfrom(65_535)
                except socket.timeout:
                    if (
                        self.expected_messages is not None
                        and time.perf_counter() - last_activity > 2.0
                    ):
                        break
                    continue
                if not data:
                    continue
                last_activity = time.perf_counter()
                try:
                    message = parse_message(data)
                except ValueError:
                    continue
                self.received_datagrams += 1
                if self.random.random() < self.udp_loss_rate:
                    continue
                server_sock.sendto(build_ack(message.sequence_number), client_address)
                self.acknowledged_datagrams += 1


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the UDP experiment server.")
    parser.add_argument("--host", default="127.0.0.1", help="Host/IP to bind")
    parser.add_argument("--port", type=int, default=5002, help="UDP port to bind")
    parser.add_argument(
        "--udp-loss-rate",
        type=float,
        default=0.0,
        help="Application-level simulated ACK loss rate, e.g. 0.02",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    server = UDPServer(args.host, args.port, udp_loss_rate=args.udp_loss_rate)
    print(
        f"UDP server listening on {args.host}:{args.port} "
        f"(simulated loss {args.udp_loss_rate:.2%}). Press Ctrl+C to stop."
    )
    try:
        server.serve()
    except KeyboardInterrupt:
        server.stop()
        print("\nUDP server stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
