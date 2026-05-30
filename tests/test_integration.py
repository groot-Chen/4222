import threading
import time

from src.protocol import build_ack, parse_message
from src.tcp_client import TCPClient
from src.tcp_server import TCPServer
from src.udp_client import UDPClient
from src.udp_server import UDPServer
from src.utils import get_free_port, wait_until_ready


def test_tcp_localhost_round_trip() -> None:
    ready = threading.Event()
    port = get_free_port()
    server = TCPServer("127.0.0.1", port, max_clients=1, ready_event=ready)
    thread = threading.Thread(target=server.serve, daemon=True)
    thread.start()
    wait_until_ready(ready)

    try:
        result = TCPClient("127.0.0.1", server.actual_port, timeout=1.0).run(
            message_count=5,
            payload_size=32,
        )
    finally:
        server.stop()
        thread.join(timeout=2.0)

    assert result.sent_messages == 5
    assert result.acknowledged_messages == 5
    assert result.packet_loss_percent == 0.0


def test_udp_client_ignores_stale_ack() -> None:
    ready = threading.Event()
    port = get_free_port(udp=True)

    def serve_delayed_stale_ack() -> None:
        import socket

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("127.0.0.1", port))
            sock.settimeout(1.0)
            ready.set()

            first_data, client_address = sock.recvfrom(4096)
            first_message = parse_message(first_data)
            time.sleep(0.25)
            sock.sendto(build_ack(first_message.sequence_number), client_address)

            second_data, client_address = sock.recvfrom(4096)
            second_message = parse_message(second_data)
            sock.sendto(build_ack(second_message.sequence_number), client_address)

    thread = threading.Thread(target=serve_delayed_stale_ack, daemon=True)
    thread.start()
    wait_until_ready(ready)

    result = UDPClient("127.0.0.1", port, timeout=0.2).run(
        message_count=2,
        payload_size=32,
    )
    thread.join(timeout=2.0)

    assert result.sent_messages == 2
    assert result.acknowledged_messages == 1


def test_udp_localhost_round_trip() -> None:
    ready = threading.Event()
    port = get_free_port(udp=True)
    server = UDPServer(
        "127.0.0.1",
        port,
        expected_messages=5,
        udp_loss_rate=0.0,
        ready_event=ready,
    )
    thread = threading.Thread(target=server.serve, daemon=True)
    thread.start()
    wait_until_ready(ready)

    try:
        result = UDPClient("127.0.0.1", server.actual_port, timeout=1.0).run(
            message_count=5,
            payload_size=32,
        )
    finally:
        server.stop()
        thread.join(timeout=2.0)

    assert result.sent_messages == 5
    assert result.acknowledged_messages == 5
    assert result.packet_loss_percent == 0.0
