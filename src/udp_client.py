"""UDP client implementation for the performance experiment."""

from __future__ import annotations

import argparse
from pathlib import Path
import socket
import sys
import time

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.metrics import MetricsCollector, MetricsResult
from src.protocol import build_message, parse_ack
from src.utils import format_metrics


class UDPClient:
    """UDP client that sends one datagram at a time and waits for ACKs."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5002,
        *,
        timeout: float = 0.02,
    ) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout

    def _wait_for_ack(self, sock: socket.socket, sequence_number: int, deadline: float) -> bool:
        """Wait until the current message is acknowledged or its deadline expires."""

        while True:
            remaining = deadline - time.perf_counter()
            if remaining <= 0:
                return False
            sock.settimeout(remaining)
            try:
                ack_data, _ = sock.recvfrom(1024)
            except socket.timeout:
                return False
            except OSError:
                return False
            try:
                ack_sequence = parse_ack(ack_data)
            except ValueError:
                continue
            if ack_sequence == sequence_number:
                return True

    def run(
        self,
        *,
        message_count: int,
        payload_size: int,
        trial: int = 1,
        udp_loss_rate: float = 0.0,
    ) -> MetricsResult:
        collector = MetricsCollector(
            protocol="UDP",
            message_count=message_count,
            payload_size_bytes=payload_size,
            trial=trial,
            udp_loss_rate=udp_loss_rate,
            notes="UDP loss rate is simulated at the application server when non-zero.",
        )
        server_address = (self.host, self.port)
        start = time.perf_counter()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(self.timeout)
            for sequence_number in range(message_count):
                payload = build_message(sequence_number, payload_size)
                collector.mark_sent()
                sent_at = time.perf_counter()
                try:
                    sock.sendto(payload, server_address)
                except OSError:
                    continue
                if self._wait_for_ack(sock, sequence_number, sent_at + self.timeout):
                    received_at = time.perf_counter()
                    collector.mark_acknowledged((received_at - sent_at) * 1000.0)
        elapsed = time.perf_counter() - start
        return collector.finish(elapsed)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a UDP client experiment.")
    parser.add_argument("--host", default="127.0.0.1", help="Server host/IP")
    parser.add_argument("--port", type=int, default=5002, help="Server UDP port")
    parser.add_argument("--messages", type=int, default=100, help="Number of messages")
    parser.add_argument("--payload-size", type=int, default=1024, help="Payload size in bytes")
    parser.add_argument("--timeout", type=float, default=0.02, help="ACK timeout in seconds")
    parser.add_argument(
        "--udp-loss-rate",
        type=float,
        default=0.0,
        help="Label the run with this server-side simulated loss rate",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    client = UDPClient(args.host, args.port, timeout=args.timeout)
    result = client.run(
        message_count=args.messages,
        payload_size=args.payload_size,
        udp_loss_rate=args.udp_loss_rate,
    )
    print(format_metrics(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
