"""TCP client implementation for the performance experiment."""

from __future__ import annotations

import argparse
from pathlib import Path
import socket
import sys
import time

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.metrics import MetricsCollector, MetricsResult
from src.protocol import build_message, parse_ack, recv_frame, send_frame
from src.utils import format_metrics


class TCPClient:
    """TCP client that sends numbered messages and measures ACK RTT."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5001,
        *,
        timeout: float = 1.0,
    ) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout

    def run(
        self,
        *,
        message_count: int,
        payload_size: int,
        trial: int = 1,
    ) -> MetricsResult:
        collector = MetricsCollector(
            protocol="TCP",
            message_count=message_count,
            payload_size_bytes=payload_size,
            trial=trial,
        )
        start = time.perf_counter()
        with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
            sock.settimeout(self.timeout)
            for sequence_number in range(message_count):
                payload = build_message(sequence_number, payload_size)
                collector.mark_sent()
                sent_at = time.perf_counter()
                try:
                    send_frame(sock, payload)
                    ack_frame = recv_frame(sock)
                    received_at = time.perf_counter()
                except (OSError, ValueError, socket.timeout):
                    continue
                if ack_frame is None:
                    break
                try:
                    ack_sequence = parse_ack(ack_frame)
                except ValueError:
                    continue
                if ack_sequence == sequence_number:
                    collector.mark_acknowledged((received_at - sent_at) * 1000.0)
        elapsed = time.perf_counter() - start
        return collector.finish(elapsed)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a TCP client experiment.")
    parser.add_argument("--host", default="127.0.0.1", help="Server host/IP")
    parser.add_argument("--port", type=int, default=5001, help="Server TCP port")
    parser.add_argument("--messages", type=int, default=100, help="Number of messages")
    parser.add_argument("--payload-size", type=int, default=1024, help="Payload size in bytes")
    parser.add_argument("--timeout", type=float, default=1.0, help="Socket timeout in seconds")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    client = TCPClient(args.host, args.port, timeout=args.timeout)
    result = client.run(message_count=args.messages, payload_size=args.payload_size)
    print(format_metrics(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
