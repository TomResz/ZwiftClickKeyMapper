import threading

from .config import ButtonBinding
from .keyboard import Keyboard

MODE_TAP = "tap"
MODE_HOLD = "hold"
MODE_REPEAT = "repeat"
MODES = (MODE_TAP, MODE_HOLD, MODE_REPEAT)


class KeyMapper:
    REPEAT_DELAY = 0.4
    REPEAT_INTERVAL = 0.1

    def __init__(self, keyboard: Keyboard):
        self.keyboard = keyboard
        self._enabled = True
        self._held = {}
        self._repeaters = {}

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = value
        if not value:
            self.release_all()

    def handle(self, button: str, pressed: bool, binding: ButtonBinding) -> None:
        if not pressed:
            self._release(button)
            return
        if not self._enabled or binding.key not in self.keyboard:
            return
        if binding.mode == MODE_HOLD:
            self.keyboard.press(binding.key)
            self._held[button] = binding.key
        elif binding.mode == MODE_REPEAT:
            stop = threading.Event()
            self._repeaters[button] = stop
            threading.Thread(target=self._repeat, args=(binding.key, stop), daemon=True).start()
        else:
            threading.Thread(target=self.keyboard.tap, args=(binding.key,), daemon=True).start()

    def release_all(self) -> None:
        for button in set(self._held) | set(self._repeaters):
            self._release(button)

    def _release(self, button: str) -> None:
        key = self._held.pop(button, None)
        if key:
            self.keyboard.release(key)
        stop = self._repeaters.pop(button, None)
        if stop:
            stop.set()

    def _repeat(self, key: str, stop: threading.Event) -> None:
        self.keyboard.tap(key)
        if stop.wait(self.REPEAT_DELAY):
            return
        while not stop.is_set():
            self.keyboard.tap(key)
            stop.wait(self.REPEAT_INTERVAL)
