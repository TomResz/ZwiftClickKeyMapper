import asyncio
import queue
import threading
from dataclasses import dataclass

from bleak import BleakClient, BleakScanner

from . import protocol

BUTTONS = ("plus", "minus")


@dataclass(frozen=True)
class FoundDevice:
    address: str
    name: str
    rssi: int

    @property
    def label(self) -> str:
        return f"{self.name} ({self.address}, {self.rssi} dBm)"


class ClickConnection:
    SCAN_TIME = 6.0
    CONNECT_TIMEOUT = 15.0
    RETRY_DELAY = 3.0

    def __init__(self, events: queue.Queue):
        self._events = events
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._client = None
        self._session = 0
        self._pressed = dict.fromkeys(BUTTONS, False)

    def start(self) -> None:
        self._thread.start()

    def scan(self):
        return self._submit(self._scan())

    def connect(self, address: str):
        return self._submit(self._keep_connected(address))

    def disconnect(self):
        return self._submit(self._disconnect())

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _submit(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self._loop)

    def _emit(self, *event) -> None:
        self._events.put(event)

    def _log(self, key: str, **params) -> None:
        self._emit("log", key, params)

    async def _scan(self) -> None:
        self._log("log_scan_started")
        found = {}

        def on_advertisement(device, adv):
            name = device.name or adv.local_name or ""
            makers = adv.manufacturer_data or {}
            lowered = name.lower()
            if protocol.ZWIFT_MANUFACTURER_ID in makers or "zwift" in lowered or "click" in lowered:
                found[device.address] = FoundDevice(device.address, name or "Zwift", adv.rssi)

        try:
            async with BleakScanner(detection_callback=on_advertisement):
                await asyncio.sleep(self.SCAN_TIME)
        except Exception as error:
            self._log("log_scan_error", error=error)
        self._log("log_scan_done", count=len(found))
        self._emit("scan_result", list(found.values()))

    async def _keep_connected(self, address: str) -> None:
        await self._disconnect()
        session = self._session
        while self._session == session:
            try:
                await self._connect_once(address, session)
            except Exception as error:
                self._log("log_connect_failed", error=error)
            self._release_buttons()
            if self._session != session:
                break
            self._emit("state", "connecting")
            self._log("log_retry", seconds=int(self.RETRY_DELAY))
            await asyncio.sleep(self.RETRY_DELAY)

    async def _connect_once(self, address: str, session: int) -> None:
        self._emit("state", "connecting")
        self._log("log_connecting", address=address)
        lost = asyncio.Event()
        client = BleakClient(address, disconnected_callback=lambda _c: self._loop.call_soon_threadsafe(lost.set))
        await client.connect(timeout=self.CONNECT_TIMEOUT)
        self._client = client
        try:
            await client.start_notify(protocol.ASYNC_UUID, self._on_async)
            try:
                await client.start_notify(protocol.SYNC_TX_UUID, self._on_sync)
            except Exception as error:
                self._log("log_sync_notify_failed", error=error)
            await client.write_gatt_char(protocol.SYNC_RX_UUID, protocol.RIDE_ON, response=True)
            self._emit("state", "connected")
            self._log("log_connected", address=address)
            while self._session == session and not lost.is_set():
                await asyncio.sleep(0.5)
        finally:
            if self._client is client:
                self._client = None
            try:
                if client.is_connected:
                    await client.disconnect()
            except Exception:
                pass

    async def _disconnect(self) -> None:
        self._session += 1
        client = self._client
        if client is not None:
            try:
                await client.disconnect()
            except Exception:
                pass
        self._release_buttons()
        self._emit("state", "disconnected")

    def _on_sync(self, _char, data: bytearray) -> None:
        self._log("log_sync", data=bytes(data).hex(" "))

    def _on_async(self, _char, data: bytearray) -> None:
        raw = bytes(data)
        try:
            message = protocol.decode(raw)
        except ValueError as error:
            self._log("log_parse_error", data=raw.hex(" "), error=error)
            return
        if isinstance(message, protocol.ButtonState):
            self._set_pressed("plus", message.plus)
            self._set_pressed("minus", message.minus)
        elif isinstance(message, protocol.BatteryLevel):
            self._emit("battery", message.percent)
        elif isinstance(message, protocol.UnknownMessage):
            self._log("log_unknown_frame", type=f"{message.type:02X}", data=raw.hex(" "))

    def _set_pressed(self, button: str, pressed: bool) -> None:
        if self._pressed[button] != pressed:
            self._pressed[button] = pressed
            self._emit("button", button, pressed)

    def _release_buttons(self) -> None:
        for button in BUTTONS:
            self._set_pressed(button, False)
