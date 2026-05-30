"""Generate comparison charts from summary experiment results."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.utils import ensure_directory  # noqa: E402


CHARTS = [
    (
        "transmission_time_seconds_mean",
        "Transmission Time by Message Count",
        "Transmission time (seconds)",
        "tcp_udp_transmission_time.png",
    ),
    (
        "throughput_mbps_mean",
        "Throughput by Message Count",
        "Throughput (Mbps)",
        "tcp_udp_throughput.png",
    ),
    (
        "average_delay_ms_mean",
        "Average RTT-Based Delay by Message Count",
        "Average delay (ms)",
        "tcp_udp_average_delay.png",
    ),
    (
        "packet_loss_percent_mean",
        "Packet Loss by Message Count",
        "Packet loss (%)",
        "tcp_udp_packet_loss.png",
    ),
    (
        "reliability_percent_mean",
        "Reliability by Message Count",
        "Reliability (%)",
        "tcp_udp_reliability.png",
    ),
]


def series_label(row: pd.Series) -> str:
    if str(row["protocol"]).upper() == "TCP":
        return "TCP"
    return f"UDP simulated loss={float(row['udp_loss_rate']):.0%}"


def generate_charts(summary_csv: Path, output_dir: Path) -> list[Path]:
    if not summary_csv.exists():
        raise FileNotFoundError(f"summary CSV not found: {summary_csv}")
    ensure_directory(output_dir)
    data = pd.read_csv(summary_csv)
    data["series"] = data.apply(series_label, axis=1)
    data = data.sort_values(["series", "message_count"])

    chart_paths: list[Path] = []
    for metric, title, ylabel, filename in CHARTS:
        fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=160)
        for label, group in data.groupby("series", sort=True):
            ax.plot(
                group["message_count"],
                group[metric],
                marker="o",
                linewidth=2,
                label=label,
            )
        ax.set_title(title, fontsize=14, pad=12)
        ax.set_xlabel("Message count")
        ax.set_ylabel(ylabel)
        ax.set_xscale("log")
        ax.set_xticks(sorted(data["message_count"].unique()))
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
    parser = argparse.ArgumentParser(description="Generate result charts.")
    parser.add_argument(
        "--summary-csv",
        default="results/summary_results.csv",
        help="Path to summary CSV",
    )
    parser.add_argument(
        "--output-dir",
        default="results/charts",
        help="Directory for generated charts",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    paths = generate_charts(PROJECT_ROOT / args.summary_csv, PROJECT_ROOT / args.output_dir)
    for path in paths:
        print(f"Generated {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
