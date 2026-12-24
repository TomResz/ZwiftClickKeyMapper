import queue
import sys

import customtkinter as ctk

from .ble import ClickConnection
from .config import ConfigStore
from .i18n import t
from .keyboard import Keyboard
from .mapper import KeyMapper
from .system import Autostart, SingleInstance
from .tray import TrayIcon
from .ui.main_window import MainWindow

POLL_INTERVAL_MS = 15


class Application:
    def __init__(self, instance: SingleInstance, start_hidden: bool = False):
        self.store = ConfigStore()
        self.settings = self.store.load()
        t.set_language(self.settings.language)

        self.events = queue.Queue()
        self._closing = False
        self.state = "disconnected"
        self.battery = None
        self.devices = []
        self.keyboard = Keyboard()
        self.mapper = KeyMapper(self.keyboard)
        self.connection = ClickConnection(self.events)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        self.root = ctk.CTk()
        self.window = MainWindow(self.root, self.settings, self.keyboard.names(), self)
        self.window.set_autostart(Autostart.is_enabled())
        self.tray = TrayIcon(lambda action: self.events.put(("tray", action)))

        instance.listen(lambda: self.events.put(("tray", "show")))
        self.connection.start()
        self.tray.start()
        self._refresh_tray()
        if start_hidden:
            self.window.hide()
        if self.settings.auto_connect and self.settings.device_address:
            self.root.after(300, lambda: self.connect(self.settings.device_address))
        self.root.after(50, self._poll)

    def run(self) -> None:
        self.root.mainloop()

    def connect(self, address: str) -> None:
        self.settings.device_address = address
        self.save()
        self.connection.connect(address)

    def save(self) -> None:
        for button, binding in self.window.bindings().items():
            setattr(self.settings, button, binding)
        try:
            self.store.save(self.settings)
        except OSError as error:
            self.window.append_log(t("log_config_save_failed", error=error))

    def on_scan(self) -> None:
        self.window.set_scanning(True)
        self.connection.scan()

    def on_connect_clicked(self) -> None:
        if self.state != "disconnected":
            self.connection.disconnect()
            return
        address = self.window.selected_address()
        if not address:
            self.window.append_log(t("log_select_device"))
            self.on_scan()
            return
        self.connect(address)

    def on_bindings_changed(self) -> None:
        self.mapper.release_all()
        self.save()

    def on_auto_connect_changed(self, enabled: bool) -> None:
        self.settings.auto_connect = enabled
        self.save()

    def on_autostart_changed(self, enabled: bool) -> None:
        try:
            Autostart.set_enabled(enabled)
            self.window.append_log(t("log_autostart_on" if enabled else "log_autostart_off"))
        except OSError as error:
            self.window.append_log(t("log_autostart_failed", error=error))
        self.window.set_autostart(Autostart.is_enabled())
        self._refresh_tray()

    def on_language_changed(self, language: str) -> None:
        self.settings.language = language
        self.save()
        t.set_language(language)
        self.root.after(10, self._rebuild_window)

    def _rebuild_window(self) -> None:
        log = self.window.log_text()
        address = self.window.selected_address()
        self.window.destroy()
        self.window = MainWindow(self.root, self.settings, self.keyboard.names(), self)
        self.window.restore_log(log)
        self.window.set_autostart(Autostart.is_enabled())
        self.window.set_mapping_enabled(self.mapper.enabled)
        self.window.set_connection_state(self.state)
        if self.battery is not None:
            self.window.set_battery(self.battery)
        if self.devices:
            self.window.set_devices(self.devices, address)
        self._refresh_tray()

    def on_mapping_changed(self, enabled: bool) -> None:
        self.mapper.enabled = enabled
        self._refresh_tray()

    def on_window_close(self) -> None:
        self.save()
        self.window.hide()
        if not self.settings.tray_hint_shown:
            self.settings.tray_hint_shown = True
            self.save()
            self.tray.notify(t("tray_hint"))

    def quit(self) -> None:
        self._closing = True
        self.save()
        self.mapper.release_all()
        self.tray.stop()
        try:
            self.connection.disconnect().result(timeout=3)
        except Exception:
            pass
        self.root.destroy()

    def _refresh_tray(self) -> None:
        self.tray.update(self.state, self.mapper.enabled, Autostart.is_enabled(), self.battery)

    def _poll(self) -> None:
        try:
            while not self._closing:
                kind, *payload = self.events.get_nowait()
                handler = getattr(self, f"_on_{kind}", None)
                if handler:
                    handler(*payload)
        except queue.Empty:
            pass
        if not self._closing:
            self.root.after(POLL_INTERVAL_MS, self._poll)

    def _on_log(self, key: str, params: dict) -> None:
        self.window.append_log(t(key, **params))

    def _on_state(self, state: str) -> None:
        self.state = state
        self.window.set_connection_state(state)
        self._refresh_tray()

    def _on_battery(self, level: int) -> None:
        self.battery = level
        self.window.set_battery(level)
        self._refresh_tray()

    def _on_button(self, button: str, pressed: bool) -> None:
        self.window.show_button(button, pressed)
        self.mapper.handle(button, pressed, self.window.binding(button))

    def _on_scan_result(self, devices: list) -> None:
        self.devices = devices
        self.window.set_scanning(False)
        self.window.set_devices(devices)
        if not devices:
            self.window.append_log(t("log_scan_empty"))

    def _on_tray(self, action: str) -> None:
        if action == "show":
            self.window.show()
        elif action == "toggle_mapping":
            enabled = not self.mapper.enabled
            self.window.set_mapping_enabled(enabled)
            self.on_mapping_changed(enabled)
        elif action == "toggle_connection":
            self.on_connect_clicked()
        elif action == "toggle_autostart":
            self.on_autostart_changed(not Autostart.is_enabled())
        elif action == "quit":
            self.quit()


def main() -> None:
    instance = SingleInstance()
    if not instance.acquire():
        instance.ask_running_instance_to_show()
        return
    Application(instance, start_hidden="--minimized" in sys.argv).run()
