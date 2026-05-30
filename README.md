# Performance Comparison Between TCP and UDP in Computer Networks

Python socket programming project for comparing TCP and UDP performance with a localhost client-server experiment.

## Project Overview

This project implements separate TCP and UDP clients and servers using Python's low-level `socket` module. It measures transmission time, packet loss, average RTT-based delay, throughput, and reliability for 100, 1,000, and 10,000 messages. UDP can also be run with application-level simulated ACK loss so packet-loss behavior is visible even on localhost.

Course code: `2026SPW*CPS*4222*W04`<br>
Course name: `Principles of Networking`<br>
GitHub repository URL: `https://github.com/Chance985/4222project`<br>
Repository visibility: `Private`

## Objectives

- Implement TCP client-server communication with robust length-prefixed framing.
- Implement UDP client-server communication with ACK and timeout handling.
- Compare TCP and UDP using the same metrics and payload size.
- Generate repeatable CSV results, charts, UML diagrams, and a completed Word report.

## TCP vs UDP Comparison

TCP is connection-oriented and reliable. In this project the TCP client sends a framed message and waits for a framed ACK from the server. UDP is connectionless and faster to send, but reliability is not guaranteed by the protocol. In this project the UDP client sends one datagram and waits for an ACK until timeout. If no ACK arrives, the message is counted as unacknowledged.

## Folder Structure

```text
src/
  tcp_server.py
  tcp_client.py
  udp_server.py
  udp_client.py
  metrics.py
  protocol.py
  experiment_runner.py
  utils.py
scripts/
  run_experiments.py
  run_payload_experiments.py
  generate_charts.py
  generate_payload_charts.py
  generate_uml.py
  generate_report.py
  smoke_test.py
  validate_project.py
tests/
results/
  raw_results.csv
  summary_results.csv
  payload_raw_results.csv
  payload_summary_results.csv
  charts/
  payload_charts/
docs/
  uml/
  demo/
report/
  Performance_Comparison_TCP_UDP_Report.docx
```

## Installation

Use Python 3.10 or later.

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

On macOS/Linux, activate with `source .venv/bin/activate`.

## Run TCP Manually

Terminal 1:

```bash
python -m src.tcp_server --host 127.0.0.1 --port 5001
```

Terminal 2:

```bash
python -m src.tcp_client --host 127.0.0.1 --port 5001 --messages 100 --payload-size 1024 --timeout 1.0
```

## Run UDP Manually

Terminal 1:

```bash
python -m src.udp_server --host 127.0.0.1 --port 5002 --udp-loss-rate 0.02
```

Terminal 2:

```bash
python -m src.udp_client --host 127.0.0.1 --port 5002 --messages 100 --payload-size 1024 --timeout 0.02 --udp-loss-rate 0.02
```

## Run the Full Experiment

```bash
python scripts/run_experiments.py --message-counts 100 1000 10000 --trials 3 --payload-size 1024 --timeout 0.02 --udp-loss-rates 0.0 0.02
```

Outputs:

- `results/raw_results.csv`
- `results/summary_results.csv`

This is the main message-count comparison experiment. It keeps payload size fixed at 1024 bytes and compares TCP and UDP as the number of messages increases.

## Regenerate Charts

```bash
python scripts/generate_charts.py
```

Charts are saved in `results/charts/`.

## Run Payload Size Comparison

Run an additional experiment that keeps the message count fixed and compares different payload sizes:

```bash
python scripts/run_payload_experiments.py --payload-sizes 64 512 1024 4096 --messages 1000 --trials 3 --timeout 0.02 --udp-loss-rates 0.0 0.02
```

Outputs:

- `results/payload_raw_results.csv`
- `results/payload_summary_results.csv`

This experiment helps show whether TCP and UDP behave differently for small and large application messages.

## Generate Payload Size Charts

```bash
python scripts/generate_payload_charts.py
```

Payload-size charts are saved in `results/payload_charts/`.

## Recommended Workflow

For a complete regenerated submission, run:

```bash
python scripts/run_experiments.py --message-counts 100 1000 10000 --trials 3 --payload-size 1024 --timeout 0.02 --udp-loss-rates 0.0 0.02
python scripts/generate_charts.py
python scripts/run_payload_experiments.py --payload-sizes 64 512 1024 4096 --messages 1000 --trials 3 --timeout 0.02 --udp-loss-rates 0.0 0.02
python scripts/generate_payload_charts.py
python scripts/generate_uml.py
python scripts/generate_report.py
python scripts/validate_project.py
```

## Regenerate UML Diagrams

```bash
python scripts/generate_uml.py
```

Mermaid source files and PNG renderings are saved in `docs/uml/`.

## Regenerate the Report

```bash
python scripts/generate_report.py
```

The completed report is saved as:

```text
report/Performance_Comparison_TCP_UDP_Report.docx
```

## Quick Smoke Test

Run a small TCP/UDP sanity check before a demo or before running the full experiment:

```bash
python scripts/smoke_test.py
```

This script sends only 10 messages for TCP, UDP without simulated loss, and UDP with simulated loss. It does not overwrite the official CSV, chart, UML, or report outputs.

## Validate Project Deliverables

Run a submission-readiness check after generating the experiment results, charts, UML diagrams, and report:

```bash
python scripts/validate_project.py
```

This script checks that required source files and generated deliverables exist, including:

- `results/raw_results.csv`
- `results/summary_results.csv`
- charts in `results/charts/`
- payload comparison scripts and optional payload outputs in `results/payload_charts/`
- Mermaid UML files and PNG diagrams in `docs/uml/`
- `report/Performance_Comparison_TCP_UDP_Report.docx`

It also runs `scripts/smoke_test.py` to confirm that the core TCP/UDP socket workflow still works.

## Metrics

- `transmission_time_seconds`: total time from first message send to final ACK received or timeout completion.
- `packet_loss_percent`: `((sent_messages - acknowledged_messages) / sent_messages) * 100`.
- `average_delay_ms`: average application-level round-trip time from client send to ACK receipt.
- `throughput_mbps`: acknowledged payload bits divided by transmission time, in Mbps.
- `reliability_percent`: `(acknowledged_messages / sent_messages) * 100`.

## Sample Output

```text
Protocol: TCP
Messages sent: 100
Messages acknowledged: 100
Transmission time: 0.013245 s
Average RTT-based delay: 0.123456 ms
Throughput: 61.842205 Mbps
Packet loss: 0.00%
Reliability: 100.00%
```

## Testing

```bash
python -m pytest -q
```

The tests cover metric formulas and basic localhost TCP/UDP communication.

## GitHub Submission Note

The completed project is uploaded to:

```text
https://github.com/Chance985/4222project
```

The active branch for submission is `main`. The final Word report is located at `report/Performance_Comparison_TCP_UDP_Report.docx`.
