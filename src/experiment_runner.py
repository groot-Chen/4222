"""Automated experiment orchestration for TCP and UDP comparisons."""

from __future__ import annotations

from dataclasses import dataclass, field
import csv
from pathlib import Path
import statistics
import threading

from src.metrics import MetricsResult
from src.tcp_client import TCPClient
from src.tcp_server import TCPServer
from src.udp_client import UDPClient
from src.udp_server import UDPServer
from src.utils import ensure_directory, get_free_port, wait_until_ready


METRIC_COLUMNS = [
    "protocol",
    "udp_loss_rate",
    "message_count",
    "payload_size_bytes",
    "trial",
    "sent_messages",
    "acknowledged_messages",
    "transmission_time_seconds",
    "average_delay_ms",
    "throughput_mbps",
    "packet_loss_percent",
    "reliability_percent",
    "notes",
]


@dataclass
class ExperimentConfig:
    """Configuration for the automated experiment suite."""

    host: str = "127.0.0.1"
    message_counts: list[int] = field(default_factory=lambda: [100, 1000, 10000])
    payload_size: int = 1024
    trials: int = 3
    timeout: float = 0.02
    udp_loss_rates: list[float] = field(default_factory=lambda: [0.0, 0.02])


class ExperimentRunner:
    """Start local servers, run clients, and collect comparable metrics."""

    def __init__(self, config: ExperimentConfig) -> None:
        self.config = config

    def run_all(self) -> list[MetricsResult]:
        results: list[MetricsResult] = []
        for message_count in self.config.message_counts:
            for trial in range(1, self.config.trials + 1):
                results.append(self.run_tcp_trial(message_count, trial))
            for udp_loss_rate in self.config.udp_loss_rates:
                for trial in range(1, self.config.trials + 1):
                    results.append(self.run_udp_trial(message_count, trial, udp_loss_rate))
        return results

    def run_tcp_trial(self, message_count: int, trial: int) -> MetricsResult:
        port = get_free_port(self.config.host)
        ready = threading.Event()
        server = TCPServer(
            self.config.host,
            port,
            max_clients=1,
            socket_timeout=max(self.config.timeout, 0.1),
            ready_event=ready,
        )
        thread = threading.Thread(target=server.serve, daemon=True)
        thread.start()
        wait_until_ready(ready)
        client = TCPClient(self.config.host, server.actual_port, timeout=max(self.config.timeout, 0.1))
        try:
            return client.run(
                message_count=message_count,
                payload_size=self.config.payload_size,
                trial=trial,
            )
        finally:
            server.stop()
            thread.join(timeout=2.0)

    def run_udp_trial(
        self, message_count: int, trial: int, udp_loss_rate: float
    ) -> MetricsResult:
        port = get_free_port(self.config.host, udp=True)
        ready = threading.Event()
        seed = int(message_count * 1000 + trial * 100 + udp_loss_rate * 10_000)
        server = UDPServer(
            self.config.host,
            port,
            expected_messages=message_count,
            udp_loss_rate=udp_loss_rate,
            socket_timeout=max(self.config.timeout, 0.01),
            ready_event=ready,
            random_seed=seed,
        )
        thread = threading.Thread(target=server.serve, daemon=True)
        thread.start()
        wait_until_ready(ready)
        client = UDPClient(self.config.host, server.actual_port, timeout=self.config.timeout)
        try:
            return client.run(
                message_count=message_count,
                payload_size=self.config.payload_size,
                trial=trial,
                udp_loss_rate=udp_loss_rate,
            )
        finally:
            server.stop()
            thread.join(timeout=2.0)


def write_raw_results(results: list[MetricsResult], output_path: str | Path) -> Path:
    """Write trial-level metrics to CSV."""

    path = Path(output_path)
    ensure_directory(path.parent)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=METRIC_COLUMNS)
        writer.writeheader()
        for result in results:
            writer.writerow(result.to_dict())
    return path


def summarize_results(raw_path: str | Path, summary_path: str | Path) -> Path:
    """Create grouped average metrics from raw trial results."""

    raw_path = Path(raw_path)
    summary_path = Path(summary_path)
    ensure_directory(summary_path.parent)
    with raw_path.open("r", newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))

    groups: dict[tuple[str, float, int, int], list[dict[str, str]]] = {}
    for row in rows:
        key = (
            row["protocol"],
            float(row["udp_loss_rate"]),
            int(row["message_count"]),
            int(row["payload_size_bytes"]),
        )
        groups.setdefault(key, []).append(row)

    summary_columns = [
        "protocol",
        "udp_loss_rate",
        "message_count",
        "payload_size_bytes",
        "trial_count",
        "sent_messages_mean",
        "sent_messages_std",
        "acknowledged_messages_mean",
        "acknowledged_messages_std",
        "transmission_time_seconds_mean",
        "transmission_time_seconds_std",
        "average_delay_ms_mean",
        "average_delay_ms_std",
        "throughput_mbps_mean",
        "throughput_mbps_std",
        "packet_loss_percent_mean",
        "packet_loss_percent_std",
        "reliability_percent_mean",
        "reliability_percent_std",
    ]
    metric_fields = [
        "sent_messages",
        "acknowledged_messages",
        "transmission_time_seconds",
        "average_delay_ms",
        "throughput_mbps",
        "packet_loss_percent",
        "reliability_percent",
    ]

    with summary_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=summary_columns)
        writer.writeheader()
        for (protocol, udp_loss_rate, message_count, payload_size), group_rows in sorted(
            groups.items(), key=lambda item: (item[0][2], item[0][0], item[0][1])
        ):
            out: dict[str, int | float | str] = {
                "protocol": protocol,
                "udp_loss_rate": udp_loss_rate,
                "message_count": message_count,
                "payload_size_bytes": payload_size,
                "trial_count": len(group_rows),
            }
            for field_name in metric_fields:
                values = [float(row[field_name]) for row in group_rows]
                out[f"{field_name}_mean"] = round(statistics.fmean(values), 6)
                out[f"{field_name}_std"] = round(statistics.stdev(values), 6) if len(values) > 1 else 0.0
            writer.writerow(out)
    return summary_path
