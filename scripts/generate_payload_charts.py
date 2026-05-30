"""Generate charts for payload-size comparison results."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.utils import ensure_directory  # noqa: E402


CHARTS = [
    (
        "transmission_time_seconds_mean",
        "Transmission Time by Payload Size",
        "Transmission time (seconds)",
        "tcp_udp_payload_transmission_time.png",
    ),
    (
        "throughput_mbps_mean",
        "Throughput by Payload Size",
        "Throughput (Mbps)",
        "tcp_udp_payload_throughput.png",
    ),
    (
        "average_delay_ms_mean",
        "Average RTT-Based Delay by Payload Size",
        "Average delay (ms)",
        "tcp_udp_payload_average_delay.png",
    ),
    (
        "packet_loss_percent_mean",
        "Packet Loss by Payload Size",
        "Packet loss (%)",
        "tcp_udp_payload_packet_loss.png",
    ),
    (
        "reliability_percent_mean",
        "Reliability by Payload Size",
        "Reliability (%)",
        "tcp_udp_payload_reliability.png",
    ),
]


def series_label(row: dict[str, str]) -> str:
    if row["protocol"].upper() == "TCP":
        return "TCP"
    return f"UDP simulated loss={float(row['udp_loss_rate']):.0%}"


def read_summary(summary_csv: Path) -> list[dict[str, str]]:
    if not summary_csv.exists():
        raise FileNotFoundError(f"payload summary CSV not found: {summary_csv}")
    with summary_csv.open("r", newline="", encoding="utf-8") as csv_file:
        return list(csv.DictReader(csv_file))


def generate_payload_charts(summary_csv: Path, output_dir: Path) -> list[Path]:
    rows = read_summary(summary_csv)
    if not rows:
        raise ValueError(f"payload summary CSV is empty: {summary_csv}")

    ensure_directory(output_dir)
    chart_paths: list[Path] = []
    series_names = sorted({series_label(row) for row in rows})
    payload_sizes = sorted({int(row["payload_size_bytes"]) for row in rows})

    for metric, title, ylabel, filename in CHARTS:
        fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=160)
        for label in series_names:
            group = sorted(
                (row for row in rows if series_label(row) == label),
                key=lambda row: int(row["payload_size_bytes"]),
            )
            ax.plot(
                [int(row["payload_size_bytes"]) for row in group],
                [float(row[metric]) for row in group],
                marker="o",
                linewidth=2,
                label=label,
            )
        ax.set_title(title, fontsize=14, pad=12)
        ax.set_xlabel("Payload size (bytes)")
        ax.set_ylabel(ylabel)
        ax.set_xscale("log", base=2)
        ax.set_xticks(payload_sizes)
        ax.get_xaxis().set_major_formatter(plt.ScalarFormatter())
        ax.grid(True, which="both", linestyle=":", linewidth=0.7, alpha=0.65)
        ax.legend()
        fig.tight_layout()
        path = output_dir / filename
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)
        chart_paths.append(path)
    return chart_paths


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate payload-size comparison charts.")
    parser.add_argument(
        "--summary-csv",
        default="results/payload_summary_results.csv",
        help="Path to payload summary CSV",
    )
    parser.add_argument(
        "--output-dir",
        default="results/payload_charts",
        help="Directory for generated payload charts",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    paths = generate_payload_charts(PROJECT_ROOT / args.summary_csv, PROJECT_ROOT / args.output_dir)
    for path in paths:
        print(f"Generated {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
