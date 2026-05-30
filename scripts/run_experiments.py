"""Run the full TCP/UDP experiment suite and save CSV output."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.experiment_runner import (  # noqa: E402
    ExperimentConfig,
    ExperimentRunner,
    summarize_results,
    write_raw_results,
)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run TCP and UDP performance experiments.")
    parser.add_argument("--host", default="127.0.0.1", help="Host used for localhost servers")
    parser.add_argument(
        "--message-counts",
        nargs="+",
        type=int,
        default=[100, 1000, 10000],
        help="Message counts to test",
    )
    parser.add_argument("--payload-size", type=int, default=1024, help="Payload size in bytes")
    parser.add_argument("--trials", type=int, default=3, help="Trials per configuration")
    parser.add_argument("--timeout", type=float, default=0.02, help="ACK timeout in seconds")
    parser.add_argument(
        "--udp-loss-rates",
        nargs="+",
        type=float,
        default=[0.0, 0.02],
        help="Application-level simulated UDP loss rates",
    )
    parser.add_argument("--raw-output", default="results/raw_results.csv", help="Raw CSV path")
    parser.add_argument(
        "--summary-output",
        default="results/summary_results.csv",
        help="Summary CSV path",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    config = ExperimentConfig(
        host=args.host,
        message_counts=args.message_counts,
        payload_size=args.payload_size,
        trials=args.trials,
        timeout=args.timeout,
        udp_loss_rates=args.udp_loss_rates,
    )
    print(
        "Running experiments: "
        f"counts={config.message_counts}, trials={config.trials}, "
        f"payload={config.payload_size}, udp_loss_rates={config.udp_loss_rates}"
    )
    runner = ExperimentRunner(config)
    results = runner.run_all()
    raw_path = write_raw_results(results, PROJECT_ROOT / args.raw_output)
    summary_path = summarize_results(raw_path, PROJECT_ROOT / args.summary_output)
    print(f"Raw results saved to {raw_path}")
    print(f"Summary results saved to {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
