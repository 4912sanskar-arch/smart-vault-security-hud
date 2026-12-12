"""Serial protocol helpers for the Arduino vault controller."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FirmwareMessage:
    kind: str
    fields: tuple[str, ...]


def parse_message(line: str) -> FirmwareMessage | None:
    """Parse one bounded firmware line, returning None for malformed input."""
    if len(line) > 160:
        return None
    fields = tuple(part.strip() for part in line.strip().split(","))
    if not fields or not fields[0]:
        return None

    kind = fields[0]
    if kind in {"EVT", "LOG"}:
        if len(fields) != 4 or not fields[2].replace("_", "").isalnum():
            return None
        try:
            uptime, distance = int(fields[1]), int(fields[3])
        except ValueError:
            return None
        if uptime < 0 or not 0 <= distance <= 400:
            return None
    elif kind == "STAT":
        if len(fields) != 7 or fields[1] != "ARMED" or fields[3] != "ALARM" or fields[5] != "DIST":
            return None
        if fields[2] not in {"0", "1"} or fields[4] not in {"0", "1"}:
            return None
        try:
            distance = int(fields[6])
        except ValueError:
            return None
        if not 0 <= distance <= 400:
            return None
    elif kind == "LOG_BEGIN":
        if len(fields) != 2:
            return None
        try:
            count = int(fields[1])
        except ValueError:
            return None
        if not 0 <= count <= 32:
            return None
    elif kind == "READY":
        if len(fields) != 3 or fields[1] != "SMART_VAULT":
            return None
    elif kind in {"LOG_END"}:
        if len(fields) != 1:
            return None
    elif kind == "ERR":
        if len(fields) != 2:
            return None
    else:
        return None
    return FirmwareMessage(kind, fields[1:])


class SerialBridge:
    """Non-blocking serial connection; all I/O is polled by the HUD."""

    def __init__(self) -> None:
        self.connection = None
        self._receive_buffer = bytearray()
        self._discard_until_newline = False

    @property
    def connected(self) -> bool:
        return self.connection is not None and self.connection.is_open

    def connect(self, port: str) -> None:
        import serial

        self.disconnect()
        self._receive_buffer.clear()
        self._discard_until_newline = False
        self.connection = serial.Serial(port=port, baudrate=9600, timeout=0)

    def disconnect(self) -> None:
        if self.connection is not None:
            self.connection.close()
            self.connection = None
        self._receive_buffer.clear()
        self._discard_until_newline = False

    def send(self, command: str) -> None:
        if not self.connected:
            raise RuntimeError("Serial port is not connected")
        if command not in {"ARM", "DISARM", "ACK", "STATUS", "LOG"}:
            raise ValueError("Unsupported controller command")
        self.connection.write((command + "\n").encode("ascii"))

    def read_messages(self, limit: int = 100) -> list[FirmwareMessage]:
        if not self.connected or limit <= 0:
            return []
        messages = []
        try:
            incoming = self.connection.read(256)
            if self._discard_until_newline:
                newline = incoming.find(b"\n")
                if newline < 0:
                    return []
                incoming = incoming[newline + 1:]
                self._discard_until_newline = False
            self._receive_buffer.extend(incoming)

            while len(messages) < limit:
                newline = self._receive_buffer.find(b"\n")
                if newline < 0:
                    break
                raw_line = bytes(self._receive_buffer[:newline]).rstrip(b"\r")
                del self._receive_buffer[:newline + 1]
                if len(raw_line) > 160:
                    continue
                try:
                    line = raw_line.decode("ascii", errors="strict")
                except UnicodeDecodeError:
                    continue
                message = parse_message(line)
                if message is not None:
                    messages.append(message)
            if b"\n" not in self._receive_buffer and len(self._receive_buffer) > 160:
                self._receive_buffer.clear()
                self._discard_until_newline = True
        except OSError:
            self.disconnect()
            raise
        return messages
