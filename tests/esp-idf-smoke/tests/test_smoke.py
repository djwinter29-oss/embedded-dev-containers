import serial


def test_pyserial_loopback_url():
    with serial.serial_for_url("loop://", timeout=1) as port:
        port.write(b"ping")
        assert port.read(4) == b"ping"
