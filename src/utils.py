"""Utility helpers for local socket experiments and CLI output."""

from __future__ import annotations

from pathlib import Path
import socket
import threading
import time

from src.metrics import MetricsResult


def ensure_directory(path: str | Path) -> Path:
    """Create a directory if it does not already exist and return its path."""

    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def get_free_port(host: str = "127.0.0.1", udp: bool = False) -> int:
    """Ask the OS for a currently free localhost port."""

    sock_type = socket.SOCK_DGRAM if udp else socket.SOCK_STREAM
    with socket.socket(socket.AF_INET, sock_type) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


def wait_until_ready(event: threading.Event, timeout: float = 3.0) -> None:
    """Wait for a server readiness event or raise a timeout error."""

    if not event.wait(timeout):
        raise TimeoutError("server did not become ready in time")


def sleep_briefly(seconds: float = 0.05) -> None:
    """Small sleep used to let socket server threads settle."""

    time.sleep(seconds)


def format_metrics(result: MetricsResult) -> str:
    """Return a concise human-readable metrics block for terminal output."""

    label = result.protocol
    if result.protocol.upper() == "UDP":
        label += f" (simulated loss rate {result.udp_loss_rate:.2%})"
    return "\n".join(
        [
            f"Protocol: {label}",
            f"Messages sent: {result.sent_messages}",
            f"Messages acknowledged: {result.acknowledged_messages}",
            f"Transmission time: {result.transmission_time_seconds:.6f} s",
            f"Average RTT-based delay: {result.average_delay_ms:.6f} ms",
            f"Throughput: {result.throughput_mbps:.6f} Mbps",
            f"Packet loss: {result.packet_loss_percent:.2f}%",
            f"Reliability: {result.reliability_percent:.2f}%",
        ]
    )
