from src.metrics import calculate_metrics


def test_calculate_metrics_for_full_reliability() -> None:
    result = calculate_metrics(
        protocol="TCP",
        message_count=10,
        payload_size_bytes=100,
        sent_messages=10,
        acknowledged_messages=10,
        transmission_time_seconds=0.5,
        delay_samples_ms=[1.0, 2.0, 3.0],
    )

    assert result.packet_loss_percent == 0.0
    assert result.reliability_percent == 100.0
    assert result.average_delay_ms == 2.0
    assert result.throughput_mbps == 0.016


def test_calculate_metrics_for_loss() -> None:
    result = calculate_metrics(
        protocol="UDP",
        message_count=10,
        payload_size_bytes=100,
        sent_messages=10,
        acknowledged_messages=8,
        transmission_time_seconds=1.0,
        delay_samples_ms=[0.5, 0.7],
        udp_loss_rate=0.2,
    )

    assert result.packet_loss_percent == 20.0
    assert result.reliability_percent == 80.0
    assert result.throughput_mbps == 0.0064


def test_acknowledged_messages_cannot_exceed_sent_messages() -> None:
    try:
        calculate_metrics(
            protocol="UDP",
            message_count=1,
            payload_size_bytes=1,
            sent_messages=1,
            acknowledged_messages=2,
            transmission_time_seconds=1.0,
            delay_samples_ms=[],
        )
    except ValueError as exc:
        assert "cannot exceed" in str(exc)
    else:
        raise AssertionError("expected ValueError")
