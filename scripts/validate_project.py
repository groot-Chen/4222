"""Validate that the generated project deliverables are present."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "README.md",
    "requirements.txt",
    "src/tcp_client.py",
    "src/tcp_server.py",
    "src/udp_client.py",
    "src/udp_server.py",
    "src/protocol.py",
    "src/metrics.py",
    "src/experiment_runner.py",
    "scripts/run_experiments.py",
    "scripts/run_payload_experiments.py",
    "scripts/generate_charts.py",
    "scripts/generate_payload_charts.py",
    "scripts/generate_uml.py",
    "scripts/generate_report.py",
    "results/raw_results.csv",
    "results/summary_results.csv",
    "results/charts/tcp_udp_transmission_time.png",
    "results/charts/tcp_udp_throughput.png",
    "results/charts/tcp_udp_average_delay.png",
    "results/charts/tcp_udp_packet_loss.png",
    "results/charts/tcp_udp_reliability.png",
    "docs/uml/use_case.mmd",
    "docs/uml/module_class.mmd",
    "docs/uml/tcp_sequence.mmd",
    "docs/uml/udp_sequence.mmd",
    "docs/uml/images/use_case.png",
    "docs/uml/images/module_class.png",
    "docs/uml/images/tcp_sequence.png",
    "docs/uml/images/udp_sequence.png",
    "report/Performance_Comparison_TCP_UDP_Report.docx",
]


def check_required_files() -> list[str]:
    missing: list[str] = []
    for relative_path in REQUIRED_FILES:
        path = PROJECT_ROOT / relative_path
        if path.exists():
            print(f"OK      {relative_path}", flush=True)
        else:
            print(f"MISSING {relative_path}", flush=True)
            missing.append(relative_path)
    return missing


def run_smoke_test() -> int:
    print("\nRunning quick socket smoke test...", flush=True)
    completed = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "smoke_test.py")],
        cwd=PROJECT_ROOT,
        check=False,
        text=True,
    )
    return completed.returncode


def main() -> int:
    print("Checking required project files...\n", flush=True)
    missing = check_required_files()
    if missing:
        print(f"\nProject validation failed: {len(missing)} required file(s) missing.")
        return 1

    smoke_status = run_smoke_test()
    if smoke_status != 0:
        print("\nProject validation failed: smoke test did not pass.")
        return smoke_status

    print("\nProject validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
