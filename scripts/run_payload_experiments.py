"""Run TCP/UDP experiments across multiple payload sizes."""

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
from src.metrics import MetricsResult  # noqa: E402


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run payload-size comparison experiments.")
    parser.add_argument("--host", default="127.0.0.1", help="Host used for localhost servers")
    parser.add_argument(
        "--payload-sizes",
        nargs="+",
        type=int,
        default=[64, 512, 1024, 4096],
        help="Payload sizes in bytes to compare",
    )
    parser.add_argument(
        "--messages",
        type=int,
        default=1000,
        help="Fixed message count used for each payload size",
    )
    parser.add_argument("--trials", type=int, default=3, help="Trials per configuration")
    parser.add_argument("--timeout", type=float, default=0.02, help="ACK timeout in seconds")
    parser.add_argument(
        "--udp-loss-rates",
        nargs="+",
        type=float,
        default=[0.0, 0.02],
        help="Application-level simulated UDP loss rates",
    )
    parser.add_argument(
        "--raw-output",
        default="results/payload_raw_results.csv",
        help="Raw payload-comparison CSV path",
    )
    parser.add_argument(
        "--summary-output",
        default="results/payload_summary_results.csv",
        help="Summary payload-comparison CSV path",
    )
    return parser


def run_payload_experiments(args: argparse.Namespace) -> list[MetricsResult]:
    results: list[MetricsResult] = []
    for payload_size in args.payload_sizes:
        config = ExperimentConfig(
            host=args.host,
            message_counts=[args.messages],
            payload_size=payload_size,
            trials=args.trials,
            timeout=args.timeout,
            udp_loss_rates=args.udp_loss_rates,
        )
        print(
            "Running payload experiment: "
            f"payload={payload_size} bytes, messages={args.messages}, "
            f"trials={args.trials}, udp_loss_rates={args.udp_loss_rates}"
        )
        results.extend(ExperimentRunner(config).run_all())
    return results


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    results = run_payload_experiments(args)
    raw_path = write_raw_results(results, PROJECT_ROOT / args.raw_output)
    summary_path = summarize_results(raw_path, PROJECT_ROOT / args.summary_output)
    print(f"Payload raw results saved to {raw_path}")
    print(f"Payload summary results saved to {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
