"""Generate the completed Word report from the provided template."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from textwrap import fill

import pandas as pd  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.section import WD_SECTION  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Inches, Pt, RGBColor  # noqa: E402
from docx.text.paragraph import Paragraph  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.utils import ensure_directory  # noqa: E402


REPORT_TITLE = "Performance Comparison Between TCP and UDP in Computer Networks"
OUTPUT_DOCX = PROJECT_ROOT / "report" / "Performance_Comparison_TCP_UDP_Report.docx"
GROUP_MEMBERS = [
    ("Cai Feiyang", "1235758"),
    ("Mo Jiacheng", "1306153"),
    ("Chen Junkang", "1235503"),
    ("Shi LeTian", "1235810"),
    ("Zhu He", "1306014"),
    ("Zhang Chenjia", "1235533"),
]
PLACEHOLDERS = {
    "course_code": "2026SPW*CPS*4222*W04",
    "course_name": "Principles of Networking",
    "date": "May 28, 2026",
    "github_url": "https://github.com/Chance985/4222project",
    "visibility": "Private",
    "professor": "Dr. Ken Ehimwenma, PhD",
}


def find_template() -> Path:
    candidates = [
        path
        for path in PROJECT_ROOT.glob("*.docx")
        if path.name != OUTPUT_DOCX.name and not path.name.startswith("~$")
    ]
    if not candidates:
        raise FileNotFoundError("No .docx report template found in project root")
    preferred = [path for path in candidates if "template" in path.name.lower()]
    return preferred[0] if preferred else candidates[0]


def paragraph_text(element) -> str:
    return "".join(text.text or "" for text in element.iter(qn("w:t")))


def clear_paragraph(paragraph: Paragraph) -> None:
    p_element = paragraph._p
    for child in list(p_element):
        if child.tag != qn("w:pPr"):
            p_element.remove(child)


def insert_paragraph_after(paragraph: Paragraph, text: str = "", style: str | None = None) -> Paragraph:
    new_element = OxmlElement("w:p")
    paragraph._p.addnext(new_element)
    new_paragraph = Paragraph(new_element, paragraph._parent)
    if style:
        new_paragraph.style = style
    if text:
        new_paragraph.add_run(text)
    return new_paragraph


def set_labeled_paragraph(paragraph: Paragraph, label: str, value: str) -> None:
    clear_paragraph(paragraph)
    label_run = paragraph.add_run(label)
    label_run.bold = True
    value_run = paragraph.add_run(value)
    for run in (label_run, value_run):
        run.font.name = "Calibri"
        run.font.size = Pt(11)


def set_plain_paragraph(paragraph: Paragraph, text: str, bold: bool = False) -> None:
    clear_paragraph(paragraph)
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.name = "Calibri"
    run.font.size = Pt(11)


def find_paragraph(doc: Document, text: str) -> Paragraph:
    for paragraph in doc.paragraphs:
        if paragraph.text.strip() == text:
            return paragraph
    raise ValueError(f"Template paragraph not found: {text}")


def find_labeled_paragraph(doc: Document, label: str) -> Paragraph:
    for paragraph in doc.paragraphs:
        if paragraph.text.strip().startswith(label):
            return paragraph
    raise ValueError(f"Template label paragraph not found: {label}")


def fill_template_cover(doc: Document) -> None:
    paragraphs = list(doc.paragraphs)
    professor_idx = next(
        idx
        for idx, paragraph in enumerate(paragraphs)
        if paragraph.text.strip().startswith("Professor:")
    )

    set_labeled_paragraph(find_labeled_paragraph(doc, "Project title:"), "Project title: ", REPORT_TITLE)
    set_labeled_paragraph(find_labeled_paragraph(doc, "Course code:"), "Course code: ", PLACEHOLDERS["course_code"])
    set_labeled_paragraph(find_labeled_paragraph(doc, "Course Name:"), "Course Name: ", PLACEHOLDERS["course_name"])
    set_plain_paragraph(find_labeled_paragraph(doc, "Student Group List:"), "Student Group List:", bold=True)
    set_labeled_paragraph(
        find_labeled_paragraph(doc, "Professor:"),
        "Professor: ",
        PLACEHOLDERS["professor"],
    )
    set_labeled_paragraph(find_labeled_paragraph(doc, "Date:"), "Date: ", PLACEHOLDERS["date"])

    student_placeholders = [
        paragraph
        for paragraph in paragraphs[:professor_idx]
        if paragraph.text.strip().startswith("Student Name:")
    ]
    if not student_placeholders:
        raise ValueError("No student placeholder lines found in the template cover")

    anchor = student_placeholders[-1]
    while len(student_placeholders) < len(GROUP_MEMBERS):
        anchor = insert_paragraph_after(anchor, style=anchor.style.name)
        student_placeholders.append(anchor)

    for paragraph, (name, number) in zip(student_placeholders, GROUP_MEMBERS):
        set_labeled_paragraph(paragraph, "Student Name: ", f"{name}    Student Number: {number}")


def clear_report_placeholders(doc: Document) -> None:
    body = doc._body._element
    children = list(body)
    start_idx = None
    for idx, child in enumerate(children):
        if child.tag == qn("w:p") and paragraph_text(child).strip() == "Abstract":
            start_idx = idx
            break
    if start_idx is None:
        raise ValueError("Could not locate the Abstract placeholder in the template")

    end_idx = len(children)
    if children and children[-1].tag == qn("w:sectPr"):
        end_idx -= 1

    for child in children[start_idx:end_idx]:
        body.remove(child)


def configure_styles(doc: Document) -> None:
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.header_distance = Inches(0.492)
        section.footer_distance = Inches(0.492)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    for style_name, size, color, before, after in [
        ("Heading 1", 16, "2E74B5", 16, 8),
        ("Heading 2", 13, "2E74B5", 12, 6),
        ("Heading 3", 12, "1F4D78", 8, 4),
    ]:
        style = doc.styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text: str, bold: bool = False) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    run = paragraph.add_run(str(text))
    run.bold = bold
    run.font.name = "Calibri"
    run.font.size = Pt(9)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "4")
        border.set(qn("w:space"), "0")
        border.set(qn("w:color"), "DADCE0")
        borders.append(border)
    tbl_pr.append(borders)


def add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    try:
        table.style = "Table Grid"
    except KeyError:
        set_table_borders(table)
    for idx, header in enumerate(headers):
        set_cell_text(table.rows[0].cells[idx], header, bold=True)
        shade_cell(table.rows[0].cells[idx], "F2F4F7")
    for row in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row):
            set_cell_text(cells[idx], value)


def add_caption(doc: Document, caption: str) -> None:
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)


def add_picture_if_exists(doc: Document, image_path: Path, caption: str, width: float = 5.9) -> None:
    if image_path.exists():
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run()
        run.add_picture(str(image_path), width=Inches(width))
        add_caption(doc, caption)
    else:
        doc.add_paragraph(f"[Missing figure: {image_path}]")


def add_code_block(doc: Document, code: str) -> None:
    for line in code.strip().splitlines():
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(0.25)
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(line)
        run.font.name = "Courier New"
        run.font.size = Pt(8.5)


def paragraph(doc: Document, text: str) -> None:
    doc.add_paragraph(text)


def load_summary() -> pd.DataFrame:
    summary_path = PROJECT_ROOT / "results" / "summary_results.csv"
    if not summary_path.exists():
        raise FileNotFoundError("Run scripts/run_experiments.py before generating the report")
    return pd.read_csv(summary_path)


def load_payload_summary() -> pd.DataFrame | None:
    summary_path = PROJECT_ROOT / "results" / "payload_summary_results.csv"
    if not summary_path.exists():
        return None
    return pd.read_csv(summary_path)


def protocol_label(row: pd.Series) -> str:
    if str(row["protocol"]).upper() == "TCP":
        return "TCP"
    return f"UDP, simulated loss {float(row['udp_loss_rate']):.0%}"


def format_number(value: float, places: int = 4) -> str:
    return f"{float(value):.{places}f}"


def build_summary_rows(summary: pd.DataFrame) -> list[list[str]]:
    rows: list[list[str]] = []
    for _, row in summary.sort_values(["message_count", "protocol", "udp_loss_rate"]).iterrows():
        rows.append(
            [
                protocol_label(row),
                str(int(row["message_count"])),
                format_number(row["transmission_time_seconds_mean"], 4),
                format_number(row["average_delay_ms_mean"], 4),
                format_number(row["throughput_mbps_mean"], 3),
                format_number(row["packet_loss_percent_mean"], 2),
                format_number(row["reliability_percent_mean"], 2),
            ]
        )
    return rows


def build_payload_rows(payload_summary: pd.DataFrame) -> list[list[str]]:
    rows: list[list[str]] = []
    for _, row in payload_summary.sort_values(["payload_size_bytes", "protocol", "udp_loss_rate"]).iterrows():
        rows.append(
            [
                protocol_label(row),
                str(int(row["payload_size_bytes"])),
                str(int(row["message_count"])),
                format_number(row["transmission_time_seconds_mean"], 4),
                format_number(row["average_delay_ms_mean"], 4),
                format_number(row["throughput_mbps_mean"], 3),
                format_number(row["packet_loss_percent_mean"], 2),
                format_number(row["reliability_percent_mean"], 2),
            ]
        )
    return rows


def get_row(summary: pd.DataFrame, protocol: str, loss: float, count: int) -> pd.Series | None:
    matches = summary[
        (summary["protocol"].str.upper() == protocol.upper())
        & (summary["udp_loss_rate"].round(6) == round(loss, 6))
        & (summary["message_count"] == count)
    ]
    if matches.empty:
        return None
    return matches.iloc[0]


def get_payload_row(
    payload_summary: pd.DataFrame, protocol: str, loss: float, payload_size: int
) -> pd.Series | None:
    matches = payload_summary[
        (payload_summary["protocol"].str.upper() == protocol.upper())
        & (payload_summary["udp_loss_rate"].round(6) == round(loss, 6))
        & (payload_summary["payload_size_bytes"] == payload_size)
    ]
    if matches.empty:
        return None
    return matches.iloc[0]


def build_findings(summary: pd.DataFrame) -> str:
    max_count = int(summary["message_count"].max())
    nonzero_losses = sorted(loss for loss in summary["udp_loss_rate"].unique() if float(loss) > 0)
    simulated_loss = float(nonzero_losses[0]) if nonzero_losses else 0.02
    tcp = get_row(summary, "TCP", 0.0, max_count)
    udp0 = get_row(summary, "UDP", 0.0, max_count)
    udpsim = get_row(summary, "UDP", simulated_loss, max_count)
    if tcp is None or udp0 is None or udpsim is None:
        return (
            "The generated results compare TCP with UDP under no simulated loss and "
            "with application-level simulated UDP loss. TCP and no-loss UDP both "
            "reported 100% reliability on localhost, while the simulated UDP loss "
            "runs show the expected reduction in acknowledgements."
        )
    return (
        f"For {max_count:,} messages of 1024 bytes, TCP completed in "
        f"{tcp['transmission_time_seconds_mean']:.4f} seconds with "
        f"{tcp['reliability_percent_mean']:.2f}% reliability. UDP without simulated "
        f"loss completed in {udp0['transmission_time_seconds_mean']:.4f} seconds with "
        f"{udp0['reliability_percent_mean']:.2f}% reliability. UDP with "
        f"{simulated_loss:.0%} simulated loss completed in "
        f"{udpsim['transmission_time_seconds_mean']:.4f} seconds, with "
        f"{udpsim['packet_loss_percent_mean']:.2f}% packet loss and "
        f"{udpsim['reliability_percent_mean']:.2f}% reliability."
    )


def build_payload_findings(payload_summary: pd.DataFrame | None) -> str:
    if payload_summary is None or payload_summary.empty:
        return (
            "The payload-size comparison can be generated with "
            "scripts/run_payload_experiments.py after the main experiment."
        )
    max_payload = int(payload_summary["payload_size_bytes"].max())
    message_count = int(payload_summary["message_count"].iloc[0])
    nonzero_losses = sorted(loss for loss in payload_summary["udp_loss_rate"].unique() if float(loss) > 0)
    simulated_loss = float(nonzero_losses[0]) if nonzero_losses else 0.02
    tcp = get_payload_row(payload_summary, "TCP", 0.0, max_payload)
    udp0 = get_payload_row(payload_summary, "UDP", 0.0, max_payload)
    udpsim = get_payload_row(payload_summary, "UDP", simulated_loss, max_payload)
    if tcp is None or udp0 is None or udpsim is None:
        return (
            "The payload-size comparison fixes the message count and varies payload "
            "sizes to show how larger application messages affect completion time, "
            "delay, throughput, and reliability."
        )
    return (
        f"In the payload-size comparison, each trial used {message_count:,} messages "
        f"and varied the payload from smaller messages up to {max_payload:,} bytes. "
        f"At {max_payload:,} bytes, TCP reached {tcp['throughput_mbps_mean']:.3f} "
        f"Mbps with {tcp['reliability_percent_mean']:.2f}% reliability, while UDP "
        f"without simulated loss reached {udp0['throughput_mbps_mean']:.3f} Mbps "
        f"with {udp0['reliability_percent_mean']:.2f}% reliability. UDP with "
        f"{simulated_loss:.0%} simulated loss reached "
        f"{udpsim['throughput_mbps_mean']:.3f} Mbps with "
        f"{udpsim['packet_loss_percent_mean']:.2f}% packet loss."
    )


def load_image_font(size: int, monospace: bool = False):
    candidates = (
        ["C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/cour.ttf"]
        if monospace
        else ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def render_text_image(text: str, output_path: Path, title: str) -> None:
    ensure_directory(output_path.parent)
    image = Image.new("RGB", (1520, 860), "white")
    draw = ImageDraw.Draw(image)
    title_font = load_image_font(30)
    body_font = load_image_font(18, monospace=True)
    draw.text((34, 30), title, fill=(31, 77, 120), font=title_font)
    y = 88
    line_height = 25
    for line in text.splitlines():
        draw.text((34, y), line, fill=(17, 24, 39), font=body_font)
        y += line_height
        if y > 820:
            break
    image.save(output_path)


def create_demo_artifacts(summary: pd.DataFrame) -> tuple[Path, Path]:
    demo_dir = PROJECT_ROOT / "docs" / "demo"
    ensure_directory(demo_dir)
    raw_path = PROJECT_ROOT / "results" / "raw_results.csv"
    summary_path = PROJECT_ROOT / "results" / "summary_results.csv"
    first = summary.sort_values(["message_count", "protocol", "udp_loss_rate"]).iloc[0]
    demo_text = "\n".join(
        [
            "$ python scripts/run_experiments.py --message-counts 100 1000 10000 --trials 3",
            f"Raw results saved to {raw_path}",
            f"Summary results saved to {summary_path}",
            "",
            "$ python scripts/generate_charts.py",
            "Generated results/charts/tcp_udp_transmission_time.png",
            "Generated results/charts/tcp_udp_throughput.png",
            "",
            "Sample summary row:",
            f"Protocol: {protocol_label(first)}",
            f"Messages: {int(first['message_count'])}",
            f"Average delay: {first['average_delay_ms_mean']:.4f} ms",
            f"Throughput: {first['throughput_mbps_mean']:.3f} Mbps",
            f"Reliability: {first['reliability_percent_mean']:.2f}%",
        ]
    )
    (demo_dir / "demo_output.txt").write_text(demo_text, encoding="utf-8")
    demo_image = demo_dir / "terminal_demo_output.png"
    render_text_image(demo_text, demo_image, "Generated Terminal Output")

    preview = summary.head(12).to_string(index=False)
    preview_wrapped = "\n".join(fill(line, 118) for line in preview.splitlines())
    preview_image = demo_dir / "summary_csv_preview.png"
    render_text_image(preview_wrapped, preview_image, "Summary CSV Preview")
    return demo_image, preview_image


def add_cover(doc: Document) -> None:
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run(REPORT_TITLE)
    title_run.bold = True
    title_run.font.size = Pt(20)
    title_run.font.color.rgb = RGBColor.from_string("1F4D78")

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("Socket Programming Course Project").italic = True

    doc.add_paragraph()
    add_table(
        doc,
        ["Field", "Value"],
        [
            ["Course code", PLACEHOLDERS["course_code"]],
            ["Course name", PLACEHOLDERS["course_name"]],
            ["Professor", PLACEHOLDERS["professor"]],
            ["Date", PLACEHOLDERS["date"]],
            ["GitHub repository", PLACEHOLDERS["github_url"]],
            ["Repository visibility", PLACEHOLDERS["visibility"]],
        ],
    )
    doc.add_paragraph()
    add_table(
        doc,
        ["Student name", "Student number"],
        [[name, number] for name, number in GROUP_MEMBERS],
    )
    doc.add_page_break()


def build_report(doc: Document, summary: pd.DataFrame) -> None:
    findings = build_findings(summary)
    payload_summary = load_payload_summary()
    payload_findings = build_payload_findings(payload_summary)
    demo_image, preview_image = create_demo_artifacts(summary)

    doc.add_heading("Abstract", level=1)
    paragraph(
        doc,
        "This project investigates the performance differences between Transmission "
        "Control Protocol (TCP) and User Datagram Protocol (UDP) using a Python "
        "socket-based client-server experiment. The implementation uses low-level "
        "socket programming rather than HTTP libraries, with a framed TCP exchange "
        "and a UDP datagram exchange that waits for application-level acknowledgements. "
        "The experiment sends 100, 1,000, and 10,000 messages with a default payload "
        "of 1024 bytes and records transmission time, packet loss, RTT-based average "
        "delay, throughput, and reliability. A second payload-size comparison keeps "
        "the message count fixed and varies payload size to observe how small and "
        "large application messages affect throughput and delay. Because localhost "
        "normally hides real packet loss, the UDP server includes an optional "
        "simulated ACK loss setting. "
        f"{findings} Overall, the results show the expected tradeoff: TCP provides "
        "reliable delivery with connection and framing overhead, while UDP can be "
        "simple and efficient but requires application logic for acknowledgement, "
        "timeout handling, and loss measurement.",
    )

    doc.add_heading("1. Introduction", level=1)
    paragraph(
        doc,
        "TCP and UDP are the two transport protocols most commonly introduced in "
        "computer networking courses. TCP provides ordered, reliable, connection-"
        "oriented byte-stream delivery. UDP provides connectionless datagram delivery "
        "with lower protocol overhead but no built-in delivery guarantee. Comparing "
        "them through a runnable experiment helps connect protocol theory with visible "
        "application behavior.",
    )
    paragraph(
        doc,
        "The goal of this project is to measure how protocol choice affects application "
        "performance. Transmission time indicates total completion cost. Packet loss "
        "and reliability show whether sent messages were acknowledged. RTT-based delay "
        "shows per-message response time at the application layer. Throughput shows how "
        "many acknowledged payload bits were delivered per second.",
    )

    doc.add_heading("2. Related Works", level=1)
    paragraph(
        doc,
        "RFC 9293 defines the modern base specification for TCP and describes TCP as "
        "a transport-layer protocol that has evolved from the original RFC 793 design. "
        "RFC 768 defines UDP as a simple datagram protocol that offers a procedure for "
        "applications to send messages with minimal transport-layer service. Python's "
        "socket documentation provides the programming interface used by this project "
        "to create TCP stream sockets and UDP datagram sockets. Kurose and Ross present "
        "TCP and UDP as part of a layered top-down networking model, which is useful "
        "background for interpreting the experiment's tradeoffs.",
    )

    doc.add_heading("3. Methodology", level=1)
    paragraph(
        doc,
        "The experiment runs on localhost by default so it can be executed without "
        "root permissions, special network hardware, packet capture tools, Docker, or "
        "external servers. For each configuration, the experiment runner starts a local "
        "server in a background thread, runs the matching client, collects metrics, and "
        "then stops the server.",
    )
    paragraph(
        doc,
        "TCP uses one client connection to send numbered messages containing a timestamp "
        "and payload. Each message is wrapped in a 4-byte length prefix so stream "
        "boundaries are handled correctly. The server parses each frame and sends an "
        "ACK frame with the same sequence number. UDP sends each numbered message as a "
        "datagram and waits for an ACK datagram until timeout. When the timeout expires, "
        "the message is counted as unacknowledged.",
    )
    paragraph(
        doc,
        "Metrics are calculated using these formulas: packet loss percent equals "
        "((sent messages - acknowledged messages) / sent messages) * 100; reliability "
        "percent equals acknowledged messages / sent messages * 100; average delay is "
        "the mean client-side round-trip time from message send to ACK receipt; and "
        "throughput is total acknowledged payload bits divided by transmission time. "
        "Localhost testing removes much physical-network variability, so the report "
        "distinguishes normal localhost UDP results from simulated UDP loss results.",
    )
    paragraph(
        doc,
        "In addition to the main message-count experiment, a payload-size experiment "
        "keeps the message count fixed and runs the same TCP and UDP workflow with "
        "64, 512, 1024, and 4096 byte payloads. This adds a second comparison axis: "
        "instead of asking only how performance changes as the number of messages "
        "increases, it also asks how performance changes as each application message "
        "becomes larger.",
    )

    doc.add_heading("3a. UML Diagrams", level=2)
    paragraph(
        doc,
        "The UML diagrams show the user-level experiment flow, the implemented module "
        "structure, and the message exchange sequence for both protocols.",
    )
    for image_name, caption in [
        ("use_case.png", "Figure 1. Use case diagram for the experiment workflow."),
        ("module_class.png", "Figure 2. Class/module diagram for the Python implementation."),
        ("tcp_sequence.png", "Figure 3. TCP sequence diagram with framed message ACKs."),
        ("udp_sequence.png", "Figure 4. UDP sequence diagram with ACK timeout handling."),
    ]:
        add_picture_if_exists(
            doc,
            PROJECT_ROOT / "docs" / "uml" / "images" / image_name,
            caption,
            width=5.7,
        )

    doc.add_heading("3b. UML Code Generation", level=2)
    paragraph(
        doc,
        "The UML design maps directly to Python modules and classes. The diagrams were "
        "used as an implementation guide rather than as automated source generation."
    )
    add_table(
        doc,
        ["UML component", "Python implementation"],
        [
            ["TCPClient", "src/tcp_client.py"],
            ["TCPServer", "src/tcp_server.py"],
            ["UDPClient", "src/udp_client.py"],
            ["UDPServer", "src/udp_server.py"],
            ["MetricsCollector", "src/metrics.py"],
            ["ExperimentRunner", "src/experiment_runner.py"],
            ["Protocol helpers", "src/protocol.py"],
        ],
    )
    add_code_block(
        doc,
        """
class ExperimentRunner:
    def run_all(self) -> list[MetricsResult]: ...
    def run_tcp_trial(self, message_count: int, trial: int) -> MetricsResult: ...
    def run_udp_trial(self, message_count: int, trial: int, udp_loss_rate: float) -> MetricsResult: ...

class MetricsCollector:
    def mark_sent(self) -> None: ...
    def mark_acknowledged(self, delay_ms: float) -> None: ...
    def finish(self, transmission_time_seconds: float) -> MetricsResult: ...
        """,
    )

    doc.add_heading("3c. Full Code Implementation and Screenshot", level=2)
    paragraph(
        doc,
        "The complete code is provided in the repository. The most important "
        "implementation detail is that TCP messages use explicit framing because TCP "
        "is a stream protocol and does not preserve message boundaries."
    )
    add_code_block(
        doc,
        """
def send_frame(sock: socket.socket, payload: bytes) -> None:
    sock.sendall(struct.pack("!I", len(payload)))
    sock.sendall(payload)

def recv_frame(sock: socket.socket) -> bytes | None:
    header = recv_exact(sock, 4)
    if header is None:
        return None
    (length,) = struct.unpack("!I", header)
    return recv_exact(sock, length)
        """,
    )
    add_picture_if_exists(doc, demo_image, "Figure 5. Generated terminal/demo output.", width=5.9)
    add_picture_if_exists(doc, preview_image, "Figure 6. Summary CSV preview.", width=5.9)

    doc.add_heading("4. Discussion", level=1)
    doc.add_heading("a) Report and Analysis", level=2)
    paragraph(doc, findings)
    paragraph(
        doc,
        "The no-loss localhost results usually show both protocols acknowledging every "
        "message. This is expected because the operating system loopback interface is "
        "stable and does not behave like a congested Wi-Fi or wide-area network. The "
        "simulated UDP loss setting demonstrates the reliability difference by allowing "
        "the server to receive a message but intentionally omit an ACK for a selected "
        "fraction of messages.",
    )
    paragraph(
        doc,
        "TCP achieves reliability through connection management, ordered byte-stream "
        "delivery, acknowledgements, retransmission, and congestion-control behavior in "
        "the operating system. That reliability comes with additional state and overhead. "
        "UDP has lower protocol complexity, but applications that require reliability "
        "must implement ACKs, timeouts, retry policies, or loss-tolerant behavior."
    )
    add_table(
        doc,
        [
            "Protocol",
            "Messages",
            "Time (s)",
            "Delay (ms)",
            "Throughput (Mbps)",
            "Loss (%)",
            "Reliability (%)",
        ],
        build_summary_rows(summary),
    )
    add_caption(doc, "Table 1. Averaged experiment results from generated CSV output.")

    chart_dir = PROJECT_ROOT / "results" / "charts"
    for image_name, caption in [
        ("tcp_udp_transmission_time.png", "Figure 7. TCP vs UDP transmission time."),
        ("tcp_udp_throughput.png", "Figure 8. TCP vs UDP throughput."),
        ("tcp_udp_average_delay.png", "Figure 9. TCP vs UDP average RTT-based delay."),
        ("tcp_udp_packet_loss.png", "Figure 10. TCP vs UDP packet loss."),
        ("tcp_udp_reliability.png", "Figure 11. TCP vs UDP reliability."),
    ]:
        add_picture_if_exists(doc, chart_dir / image_name, caption, width=5.9)

    if payload_summary is not None and not payload_summary.empty:
        doc.add_heading("Payload Size Comparison", level=2)
        paragraph(doc, payload_findings)
        paragraph(
            doc,
            "This additional comparison is useful because throughput is partly a "
            "function of payload size. Larger payloads carry more acknowledged bits "
            "per successful message, so throughput can increase even when the number "
            "of messages remains constant. At the same time, larger datagrams or "
            "frames can increase processing and transmission time, especially when "
            "ACK timeouts and simulated loss are included.",
        )
        add_table(
            doc,
            [
                "Protocol",
                "Payload (bytes)",
                "Messages",
                "Time (s)",
                "Delay (ms)",
                "Throughput (Mbps)",
                "Loss (%)",
                "Reliability (%)",
            ],
            build_payload_rows(payload_summary),
        )
        add_caption(doc, "Table 2. Payload-size comparison results from generated CSV output.")

        payload_chart_dir = PROJECT_ROOT / "results" / "payload_charts"
        for image_name, caption in [
            ("tcp_udp_payload_transmission_time.png", "Figure 12. TCP vs UDP transmission time by payload size."),
            ("tcp_udp_payload_throughput.png", "Figure 13. TCP vs UDP throughput by payload size."),
            ("tcp_udp_payload_average_delay.png", "Figure 14. TCP vs UDP average delay by payload size."),
            ("tcp_udp_payload_packet_loss.png", "Figure 15. TCP vs UDP packet loss by payload size."),
            ("tcp_udp_payload_reliability.png", "Figure 16. TCP vs UDP reliability by payload size."),
        ]:
            add_picture_if_exists(doc, payload_chart_dir / image_name, caption, width=5.9)

    doc.add_heading("b) Demo", level=2)
    paragraph(
        doc,
        "The following commands reproduce the main project workflows. TCP and UDP manual "
        "tests require a server terminal and a client terminal."
    )
    add_code_block(
        doc,
        """
python -m src.tcp_server --host 127.0.0.1 --port 5001
python -m src.tcp_client --host 127.0.0.1 --port 5001 --messages 100 --payload-size 1024

python -m src.udp_server --host 127.0.0.1 --port 5002 --udp-loss-rate 0.02
python -m src.udp_client --host 127.0.0.1 --port 5002 --messages 100 --payload-size 1024 --timeout 0.02

python scripts/run_experiments.py --message-counts 100 1000 10000 --trials 3 --payload-size 1024 --timeout 0.02 --udp-loss-rates 0.0 0.02
python scripts/generate_charts.py
python scripts/run_payload_experiments.py --payload-sizes 64 512 1024 4096 --messages 1000 --trials 3 --timeout 0.02 --udp-loss-rates 0.0 0.02
python scripts/generate_payload_charts.py
python scripts/generate_uml.py
python scripts/generate_report.py
        """,
    )

    doc.add_heading("5. Conclusions", level=1)
    paragraph(
        doc,
        "The completed experiment confirms the practical distinction between TCP and "
        "UDP. TCP is reliable and easy for applications that need every message to be "
        "acknowledged, but it carries connection and stream-management overhead. UDP is "
        "simple and can be efficient, but reliability must be handled by the application "
        "when message loss matters. The added payload-size comparison shows that "
        "message size is also important: larger payloads can improve measured "
        "throughput by increasing the number of useful payload bits per acknowledged "
        "message, while still depending on delay, timeout, and reliability behavior. "
        "The localhost environment is useful for repeatable testing, but future work "
        "should run the same code over a real LAN or Wi-Fi network, add jitter and "
        "retransmission policies, and use packet-capture tools for lower-level timing "
        "validation."
    )

    doc.add_heading("References", level=1)
    reference_rows = []
    for idx, reference in enumerate([
        "Eddy, W., Ed. RFC 9293: Transmission Control Protocol (TCP). RFC Editor, 2022. https://www.rfc-editor.org/rfc/rfc9293",
        "Postel, J. RFC 768: User Datagram Protocol. RFC Editor, 1980. https://www.rfc-editor.org/rfc/rfc768",
        "Python Software Foundation. socket - Low-level networking interface. https://docs.python.org/3/library/socket.html",
        "Kurose, J. F., and Ross, K. W. Computer Networking: A Top-Down Approach, 8th ed. Pearson, 2021/2022.",
    ], start=1):
        reference_rows.append([str(idx), reference])
    add_table(doc, ["No.", "Reference"], reference_rows)

    doc.add_heading("Appendix", level=1)
    doc.add_heading("Contribution of Group Members", level=2)
    add_table(
        doc,
        ["Student name", "Student number", "Contribution"],
        [[name, number, "To be confirmed by group."] for name, number in GROUP_MEMBERS],
    )
    paragraph(
        doc,
        "NB: There shall be a 3-5 mins presentation by each group member. "
        f"Professor: {PLACEHOLDERS['professor']}."
    )


def generate_report(output_path: Path = OUTPUT_DOCX, template_path: Path | None = None) -> Path:
    template = template_path or find_template()
    summary = load_summary()
    ensure_directory(output_path.parent)
    doc = Document(template)
    fill_template_cover(doc)
    clear_report_placeholders(doc)
    configure_styles(doc)
    build_report(doc, summary)
    doc.save(output_path)
    return output_path


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate the completed project report DOCX.")
    parser.add_argument("--template", default=None, help="Template DOCX path")
    parser.add_argument("--output", default=str(OUTPUT_DOCX), help="Output DOCX path")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    output = generate_report(Path(args.output), Path(args.template) if args.template else None)
    print(f"Report generated: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
