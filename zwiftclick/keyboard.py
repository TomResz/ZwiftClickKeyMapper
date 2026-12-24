import ctypes
import time
from ctypes import wintypes

INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", INPUTUNION)]


def _build_key_table() -> dict:
    keys = {
        "Up": (0x48, True), "Down": (0x50, True), "Left": (0x4B, True), "Right": (0x4D, True),
        "Page Up": (0x49, True), "Page Down": (0x51, True), "Home": (0x47, True), "End": (0x4F, True),
        "Insert": (0x52, True), "Delete": (0x53, True),
        "Space": (0x39, False), "Enter": (0x1C, False), "Escape": (0x01, False), "Tab": (0x0F, False),
        "Backspace": (0x0E, False),
        "Left Shift": (0x2A, False), "Right Shift": (0x36, False),
        "Left Ctrl": (0x1D, False), "Right Ctrl": (0x1D, True),
        "Left Alt": (0x38, False), "Right Alt": (0x38, True),
        "Num +": (0x4E, False), "Num -": (0x4A, False), "Num *": (0x37, False), "Num /": (0x35, True),
        "Num Enter": (0x1C, True),
        "-": (0x0C, False), "=": (0x0D, False), "[": (0x1A, False), "]": (0x1B, False),
        ";": (0x27, False), "'": (0x28, False), ",": (0x33, False), ".": (0x34, False),
        "/": (0x35, False), "\\": (0x2B, False), "`": (0x29, False),
        "Media Play/Pause": (0x22, True), "Media Next": (0x19, True), "Media Prev": (0x10, True),
        "Volume Up": (0x30, True), "Volume Down": (0x2E, True), "Mute": (0x20, True),
    }
    function_codes = [0x3B, 0x3C, 0x3D, 0x3E, 0x3F, 0x40, 0x41, 0x42, 0x43, 0x44, 0x57, 0x58]
    for number, code in enumerate(function_codes, start=1):
        keys[f"F{number}"] = (code, False)
    for char, code in zip("1234567890", range(0x02, 0x0C)):
        keys[char] = (code, False)
    for row, start in (("QWERTYUIOP", 0x10), ("ASDFGHJKL", 0x1E), ("ZXCVBNM", 0x2C)):
        for offset, char in enumerate(row):
            keys[char] = (start + offset, False)
    numpad_codes = [0x52, 0x4F, 0x50, 0x51, 0x4B, 0x4C, 0x4D, 0x47, 0x48, 0x49]
    for digit, code in enumerate(numpad_codes):
        keys[f"Num {digit}"] = (code, False)
    return keys


class Keyboard:
    KEYS = _build_key_table()
    TAP_DURATION = 0.03

    def __init__(self):
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
        self._user32.SendInput.restype = wintypes.UINT

    def __contains__(self, name: str) -> bool:
        return name in self.KEYS

    def names(self) -> list:
        return list(self.KEYS)

    def press(self, name: str) -> None:
        self._send(name, down=True)

    def release(self, name: str) -> None:
        self._send(name, down=False)

    def tap(self, name: str) -> None:
        self.press(name)
        time.sleep(self.TAP_DURATION)
        self.release(name)

    def _send(self, name: str, down: bool) -> None:
        if name not in self.KEYS:
            return
        code, extended = self.KEYS[name]
        flags = KEYEVENTF_SCANCODE
        if extended:
            flags |= KEYEVENTF_EXTENDEDKEY
        if not down:
            flags |= KEYEVENTF_KEYUP
        event = INPUT(type=INPUT_KEYBOARD)
        event.u.ki = KEYBDINPUT(0, code, flags, 0, 0)
        self._user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(INPUT))
