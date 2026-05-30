"""Run a quick TCP/UDP sanity check without generating experiment files."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.experiment_runner import ExperimentConfig, ExperimentRunner  # noqa: E402
from src.metrics import MetricsResult  # noqa: E402


def print_result(result: MetricsResult) -> None:
    """Print one compact smoke-test result line."""

    loss_label = (
        f", simulated_loss={result.udp_loss_rate:.0%}"
        if result.protocol.upper() == "UDP" and result.udp_loss_rate
        else ""
    )
    print(
        f"{result.protocol}{loss_label}: "
        f"{result.acknowledged_messages}/{result.sent_messages} acknowledged, "
        f"loss={result.packet_loss_percent:.2f}%, "
        f"throughput={result.throughput_mbps:.3f} Mbps"
    )


def main() -> int:
    config = ExperimentConfig(
        message_counts=[10],
        payload_size=128,
        trials=1,
        timeout=0.2,
        udp_loss_rates=[0.0, 0.2],
    )
    runner = ExperimentRunner(config)

    results = [
        runner.run_tcp_trial(message_count=10, trial=1),
        runner.run_udp_trial(message_count=10, trial=1, udp_loss_rate=0.0),
        runner.run_udp_trial(message_count=10, trial=1, udp_loss_rate=0.2),
    ]
    for result in results:
        print_result(result)

    tcp, udp_no_loss, udp_loss = results
    checks = [
        tcp.acknowledged_messages == tcp.sent_messages,
        udp_no_loss.acknowledged_messages == udp_no_loss.sent_messages,
        0 <= udp_loss.acknowledged_messages <= udp_loss.sent_messages,
    ]
    if not all(checks):
        print("Smoke test failed.")
        return 1

    print("Smoke test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
