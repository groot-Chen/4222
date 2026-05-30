"""Metrics data structures and calculations for socket experiments."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import statistics


@dataclass
class MetricsResult:
    """One completed experiment trial."""

    protocol: str
    message_count: int
    payload_size_bytes: int
    sent_messages: int
    acknowledged_messages: int
    transmission_time_seconds: float
    average_delay_ms: float
    throughput_mbps: float
    packet_loss_percent: float
    reliability_percent: float
    trial: int = 1
    udp_loss_rate: float = 0.0
    notes: str = ""

    def to_dict(self) -> dict[str, int | float | str]:
        """Convert the metric result into a CSV-friendly dictionary."""

        row = asdict(self)
        for key, value in row.items():
            if isinstance(value, float):
                row[key] = round(value, 6)
        return row


@dataclass
class MetricsCollector:
    """Collect sent/acknowledged counts and delay samples for a trial."""

    protocol: str
    message_count: int
    payload_size_bytes: int
    trial: int = 1
    udp_loss_rate: float = 0.0
    notes: str = ""
    sent_messages: int = 0
    acknowledged_messages: int = 0
    delay_samples_ms: list[float] = field(default_factory=list)

    def mark_sent(self) -> None:
        self.sent_messages += 1

    def mark_acknowledged(self, delay_ms: float) -> None:
        self.acknowledged_messages += 1
        self.delay_samples_ms.append(delay_ms)

    def finish(self, transmission_time_seconds: float) -> MetricsResult:
        return calculate_metrics(
            protocol=self.protocol,
            message_count=self.message_count,
            payload_size_bytes=self.payload_size_bytes,
            sent_messages=self.sent_messages,
            acknowledged_messages=self.acknowledged_messages,
            transmission_time_seconds=transmission_time_seconds,
            delay_samples_ms=self.delay_samples_ms,
            trial=self.trial,
            udp_loss_rate=self.udp_loss_rate,
            notes=self.notes,
        )


def calculate_metrics(
    *,
    protocol: str,
    message_count: int,
    payload_size_bytes: int,
    sent_messages: int,
    acknowledged_messages: int,
    transmission_time_seconds: float,
    delay_samples_ms: list[float],
    trial: int = 1,
    udp_loss_rate: float = 0.0,
    notes: str = "",
) -> MetricsResult:
    """Calculate packet loss, delay, throughput, and reliability."""

    if sent_messages < 0 or acknowledged_messages < 0:
        raise ValueError("message counts must be non-negative")
    if acknowledged_messages > sent_messages:
        raise ValueError("acknowledged_messages cannot exceed sent_messages")
    if payload_size_bytes < 0:
        raise ValueError("payload_size_bytes must be non-negative")

    elapsed = max(transmission_time_seconds, 0.0)
    packet_loss_percent = (
        ((sent_messages - acknowledged_messages) / sent_messages) * 100.0
        if sent_messages
        else 0.0
    )
    reliability_percent = (
        (acknowledged_messages / sent_messages) * 100.0 if sent_messages else 0.0
    )
    average_delay_ms = statistics.fmean(delay_samples_ms) if delay_samples_ms else 0.0
    throughput_mbps = (
        (acknowledged_messages * payload_size_bytes * 8) / elapsed / 1_000_000
        if elapsed > 0
        else 0.0
    )

    return MetricsResult(
        protocol=protocol,
        message_count=message_count,
        payload_size_bytes=payload_size_bytes,
        sent_messages=sent_messages,
        acknowledged_messages=acknowledged_messages,
        transmission_time_seconds=elapsed,
        average_delay_ms=average_delay_ms,
        throughput_mbps=throughput_mbps,
        packet_loss_percent=packet_loss_percent,
        reliability_percent=reliability_percent,
        trial=trial,
        udp_loss_rate=udp_loss_rate,
        notes=notes,
    )
