from dataclasses import dataclass

SERVICE_UUID = "00000001-19ca-4651-86e5-fa29dcdd09d1"
ASYNC_UUID = "00000002-19ca-4651-86e5-fa29dcdd09d1"
SYNC_RX_UUID = "00000003-19ca-4651-86e5-fa29dcdd09d1"
SYNC_TX_UUID = "00000004-19ca-4651-86e5-fa29dcdd09d1"
ZWIFT_MANUFACTURER_ID = 0x094A
RIDE_ON = b"RideOn"

TYPE_CLICK = 0x37
TYPE_BATTERY = 0x19
TYPE_IDLE = 0x15

PRESSED = 0
RELEASED = 1


@dataclass(frozen=True)
class ButtonState:
    plus: bool
    minus: bool


@dataclass(frozen=True)
class BatteryLevel:
    percent: int


@dataclass(frozen=True)
class KeepAlive:
    pass


@dataclass(frozen=True)
class UnknownMessage:
    type: int
    raw: bytes


class ProtobufReader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def varint(self) -> int:
        result = shift = 0
        while self.pos < len(self.data):
            byte = self.data[self.pos]
            self.pos += 1
            result |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return result
            shift += 7
        raise ValueError("truncated varint")

    def fields(self) -> dict:
        out = {}
        while self.pos < len(self.data):
            tag = self.varint()
            number, wire = tag >> 3, tag & 7
            if wire == 0:
                value = self.varint()
            elif wire == 1:
                value = int.from_bytes(self.data[self.pos:self.pos + 8], "little")
                self.pos += 8
            elif wire == 5:
                value = int.from_bytes(self.data[self.pos:self.pos + 4], "little")
                self.pos += 4
            elif wire == 2:
                length = self.varint()
                value = self.data[self.pos:self.pos + length]
                self.pos += length
            else:
                break
            out.setdefault(number, value)
        return out


def decode(data: bytes):
    if not data:
        return None
    kind, payload = data[0], data[1:]
    if kind == TYPE_CLICK:
        fields = ProtobufReader(payload).fields()
        return ButtonState(plus=fields.get(1, RELEASED) == PRESSED, minus=fields.get(2, RELEASED) == PRESSED)
    if kind == TYPE_BATTERY:
        fields = ProtobufReader(payload).fields()
        return BatteryLevel(int(fields.get(1, 0)))
    if kind == TYPE_IDLE:
        return KeepAlive()
    return UnknownMessage(kind, data)
