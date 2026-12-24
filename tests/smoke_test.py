import argparse
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="zwiftclick-test-")

from PIL import ImageGrab

from zwiftclick import app as app_module
from zwiftclick import protocol
from zwiftclick.ble import FoundDevice
from zwiftclick.config import ConfigStore, Settings
from zwiftclick.i18n import t
from zwiftclick.keyboard import Keyboard
from zwiftclick.system import SingleInstance

DEVICE = "AA:BB:CC:DD:EE:FF"


class SmokeTest:
    def __init__(self, shots: str | None, language: str):
        self.shots = shots
        self.failures = []
        self.sent = []
        Keyboard._send = lambda _kb, name, down: self.sent.append((name, down))
        SingleInstance.PORT = 47990
        ConfigStore().save(Settings(language=language))
        instance = SingleInstance()
        if not instance.acquire():
            sys.exit("test port 47990 is busy")
        self.app = app_module.Application(instance)
        self.root = self.app.root
        self.root.attributes("-topmost", True)

    def check(self, name: str, condition: bool, detail="") -> None:
        print(f"{'OK  ' if condition else 'FAIL'} {name} {detail}")
        if not condition:
            self.failures.append(name)

    def grab(self, name: str) -> None:
        if not self.shots:
            return
        os.makedirs(self.shots, exist_ok=True)
        self.root.update()
        x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
        box = (x, y, x + self.root.winfo_width(), y + self.root.winfo_height())
        ImageGrab.grab(box, all_screens=True).save(os.path.join(self.shots, f"{name}.png"))

    def step_protocol(self) -> None:
        self.check("decode plus pressed", protocol.decode(bytes([0x37, 0x08, 0x00, 0x10, 0x01]))
                   == protocol.ButtonState(plus=True, minus=False))
        self.check("decode battery", protocol.decode(bytes([0x19, 0x08, 0x55])) == protocol.BatteryLevel(85))
        q = self.app.events
        q.put(("scan_result", [FoundDevice("11:22:33:44:55:66", "Zwift Click", -70),
                               FoundDevice(DEVICE, "Zwift Click", -58)]))
        q.put(("state", "connected"))
        q.put(("battery", 64))
        q.put(("log", "log_connected", {"address": DEVICE}))
        q.put(("button", "plus", True))

    def step_main(self) -> None:
        self.grab("main")
        self.check("tray shows battery", "64%" in self.app.tray.title, repr(self.app.tray.title))
        self.app.events.put(("button", "plus", False))
        window = self.app.window
        window._devices._select(DEVICE)
        window._cards["minus"]._key.open()

    def step_dropdown(self) -> None:
        self.grab("dropdown")
        self.app.window._cards["minus"]._key._select("F5")
        self.app.events.put(("button", "minus", True))
        self.app.events.put(("button", "minus", False))

    def step_keys(self) -> None:
        self.check("keys sent", self.sent == [("Up", True), ("Up", False), ("F5", True), ("F5", False)],
                   self.sent)
        self.check("binding saved", ConfigStore().load().minus.key == "F5")
        self.app.events.put(("tray", "toggle_mapping"))

    def step_mapping(self) -> None:
        self.check("mapping off from tray", self.app.mapper.enabled is False)
        self.app.window._language._select("de" if t.language != "de" else "pl")

    def step_language(self) -> None:
        self.grab("language")
        window = self.app.window
        self.check("language saved", ConfigStore().load().language == t.language, t.language)
        self.check("device kept after language change", window.selected_address() == DEVICE)
        self.check("log kept after language change", DEVICE in window.log_text())
        self.app.events.put(("tray", "quit"))

    def run(self) -> int:
        steps = [self.step_protocol, self.step_main, self.step_dropdown, self.step_keys,
                 self.step_mapping, self.step_language]
        for index, step in enumerate(steps):
            self.root.after(700 + index * 700, step)
        self.app.run()
        print("FAILED: " + ", ".join(self.failures) if self.failures else "ALL OK")
        return 1 if self.failures else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", help="folder for screenshots")
    parser.add_argument("--language", default="en", choices=["auto", "pl", "en", "de"])
    args = parser.parse_args()
    sys.exit(SmokeTest(args.shots, args.language).run())
