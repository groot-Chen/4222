"""Generate Mermaid UML sources and PNG diagram images."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from textwrap import dedent

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.utils import ensure_directory  # noqa: E402


MERMAID_SOURCES = {
    "use_case.mmd": """
        flowchart LR
          User(["Student / Experimenter"])
          TCP["Run TCP experiment"]
          UDP["Run UDP experiment"]
          Metrics["Collect metrics"]
          Charts["Generate charts"]
          Report["Generate final report"]
          User --> TCP
          User --> UDP
          TCP --> Metrics
          UDP --> Metrics
          Metrics --> Charts
          Charts --> Report
          Metrics --> Report
    """,
    "module_class.mmd": """
        classDiagram
          class MetricsCollector {
            +mark_sent()
            +mark_acknowledged(delay_ms)
            +finish(seconds) MetricsResult
          }
          class MetricsResult {
            +protocol
            +message_count
            +throughput_mbps
            +packet_loss_percent
            +reliability_percent
          }
          class ExperimentRunner {
            +run_all()
            +run_tcp_trial()
            +run_udp_trial()
          }
          class TCPClient { +run() MetricsResult }
          class TCPServer { +serve() }
          class UDPClient { +run() MetricsResult }
          class UDPServer { +serve() }
          ExperimentRunner --> TCPClient
          ExperimentRunner --> TCPServer
          ExperimentRunner --> UDPClient
          ExperimentRunner --> UDPServer
          TCPClient --> MetricsCollector
          UDPClient --> MetricsCollector
          MetricsCollector --> MetricsResult
    """,
    "tcp_sequence.mmd": """
        sequenceDiagram
          participant Client as TCPClient
          participant Server as TCPServer
          Client->>Server: Connect
          loop For each message
            Client->>Server: Length-prefixed message(seq, timestamp, payload)
            Server->>Client: Length-prefixed ACK(seq)
          end
          Client->>Client: Calculate RTT, throughput, reliability
    """,
    "udp_sequence.mmd": """
        sequenceDiagram
          participant Client as UDPClient
          participant Server as UDPServer
          loop For each message
            Client->>Server: Datagram(seq, timestamp, payload)
            alt ACK sent
              Server->>Client: ACK(seq)
            else Simulated loss or timeout
              Client->>Client: Count message as unacknowledged
            end
          end
          Client->>Client: Calculate packet loss and reliability
    """,
}


def write_mermaid_sources(source_dir: Path) -> list[Path]:
    ensure_directory(source_dir)
    paths: list[Path] = []
    for filename, source in MERMAID_SOURCES.items():
        path = source_dir / filename
        path.write_text(dedent(source).strip() + "\n", encoding="utf-8")
        paths.append(path)
    return paths


def add_box(ax, xy: tuple[float, float], text: str, width: float = 2.2, height: float = 0.7) -> None:
    rect = Rectangle(xy, width, height, facecolor="#F2F4F7", edgecolor="#1F4D78", linewidth=1.4)
    ax.add_patch(rect)
    ax.text(xy[0] + width / 2, xy[1] + height / 2, text, ha="center", va="center", fontsize=9)


def add_arrow(ax, start: tuple[float, float], end: tuple[float, float], text: str = "") -> None:
    arrow = FancyArrowPatch(start, end, arrowstyle="->", mutation_scale=12, linewidth=1.2, color="#303030")
    ax.add_patch(arrow)
    if text:
        ax.text((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 0.12, text, ha="center", fontsize=8)


def save_use_case(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=160)
    ax.axis("off")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.add_patch(Ellipse((1.4, 3), 1.8, 0.75, facecolor="#E8EEF5", edgecolor="#1F4D78"))
    ax.text(1.4, 3, "User", ha="center", va="center", fontsize=10, fontweight="bold")
    use_cases = [
        ((4, 4.7), "TCP experiment"),
        ((4, 3.45), "UDP experiment"),
        ((6.6, 4.05), "Metrics collection"),
        ((8.3, 2.9), "Charts"),
        ((6.6, 1.65), "Report generation"),
    ]
    for center, label in use_cases:
        ax.add_patch(Ellipse(center, 2.2, 0.8, facecolor="#FFFFFF", edgecolor="#2E74B5", linewidth=1.4))
        ax.text(*center, label, ha="center", va="center", fontsize=9)
    add_arrow(ax, (2.3, 3.1), (3.0, 4.55))
    add_arrow(ax, (2.3, 2.9), (3.0, 3.45))
    add_arrow(ax, (5.1, 4.7), (5.6, 4.2))
    add_arrow(ax, (5.1, 3.45), (5.6, 3.9))
    add_arrow(ax, (7.45, 3.85), (7.55, 3.15))
    add_arrow(ax, (7.75, 2.75), (7.1, 1.9))
    ax.set_title("Use Case Diagram", fontsize=14)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def save_class_diagram(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 6), dpi=160)
    ax.axis("off")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7)
    boxes = {
        "ExperimentRunner": (4.0, 5.8),
        "TCPClient": (0.8, 4.1),
        "TCPServer": (3.4, 4.1),
        "UDPClient": (6.0, 4.1),
        "UDPServer": (8.0, 4.1),
        "MetricsCollector": (3.8, 2.25),
        "MetricsResult": (3.8, 0.75),
    }
    labels = {
        "ExperimentRunner": "ExperimentRunner\nrun_all()\nrun_tcp_trial()\nrun_udp_trial()",
        "TCPClient": "TCPClient\nrun()",
        "TCPServer": "TCPServer\nserve()",
        "UDPClient": "UDPClient\nrun()",
        "UDPServer": "UDPServer\nserve()",
        "MetricsCollector": "MetricsCollector\nmark_sent()\nmark_acknowledged()\nfinish()",
        "MetricsResult": "MetricsResult\nloss, delay,\nthroughput, reliability",
    }
    for name, xy in boxes.items():
        add_box(ax, xy, labels[name], width=1.9, height=1.05)
    add_arrow(ax, (4.95, 5.8), (1.75, 5.15))
    add_arrow(ax, (4.95, 5.8), (4.35, 5.15))
    add_arrow(ax, (5.2, 5.8), (6.95, 5.15))
    add_arrow(ax, (5.35, 5.8), (8.75, 5.15))
    add_arrow(ax, (1.75, 4.1), (4.15, 3.3))
    add_arrow(ax, (6.95, 4.1), (5.45, 3.3))
    add_arrow(ax, (4.75, 2.25), (4.75, 1.8))
    ax.set_title("Class / Module Diagram", fontsize=14)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def save_sequence(path: Path, title: str, udp: bool = False) -> None:
    fig, ax = plt.subplots(figsize=(9, 5.4), dpi=160)
    ax.axis("off")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 8)
    participants = [("Client", 2.0), ("Server", 7.5)]
    for name, x in participants:
        add_box(ax, (x - 0.9, 7.0), name, width=1.8, height=0.6)
        ax.plot([x, x], [1.0, 7.0], linestyle="--", color="#777777", linewidth=1.0)
    y = 6.2
    if udp:
        steps = [
            ("Datagram(seq, timestamp, payload)", 2.0, 7.5),
            ("ACK(seq) when received", 7.5, 2.0),
            ("Timeout if ACK is missing", 2.0, 2.0),
            ("Update packet loss and reliability", 2.0, 2.0),
        ]
    else:
        steps = [
            ("TCP connect", 2.0, 7.5),
            ("Length-prefixed message", 2.0, 7.5),
            ("Length-prefixed ACK", 7.5, 2.0),
            ("Update RTT and throughput", 2.0, 2.0),
        ]
    for label, x1, x2 in steps:
        if x1 == x2:
            ax.annotate(
                label,
                xy=(x1, y),
                xytext=(x1 + 1.2, y),
                arrowprops={"arrowstyle": "->", "connectionstyle": "arc3,rad=0.35"},
                fontsize=8,
            )
        else:
            add_arrow(ax, (x1, y), (x2, y), label)
        y -= 1.25
    ax.set_title(title, fontsize=14)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def generate_png_diagrams(output_dir: Path) -> list[Path]:
    ensure_directory(output_dir)
    paths = [
        output_dir / "use_case.png",
        output_dir / "module_class.png",
        output_dir / "tcp_sequence.png",
        output_dir / "udp_sequence.png",
    ]
    save_use_case(paths[0])
    save_class_diagram(paths[1])
    save_sequence(paths[2], "TCP Message Exchange Sequence", udp=False)
    save_sequence(paths[3], "UDP Message Exchange Sequence", udp=True)
    return paths


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate UML source files and PNG diagrams.")
    parser.add_argument("--source-dir", default="docs/uml", help="Directory for Mermaid files")
    parser.add_argument("--output-dir", default="docs/uml/images", help="Directory for PNG files")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    sources = write_mermaid_sources(PROJECT_ROOT / args.source_dir)
    images = generate_png_diagrams(PROJECT_ROOT / args.output_dir)
    for path in sources + images:
        print(f"Generated {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
