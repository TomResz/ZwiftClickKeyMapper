import os
import socket
import sys
import threading
import winreg

from . import APP_ID


def resource_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class Autostart:
    RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
    VALUE = APP_ID

    @staticmethod
    def command() -> str:
        if getattr(sys, "frozen", False):
            return f'"{sys.executable}" --minimized'
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        return f'"{pythonw}" "{os.path.abspath(sys.argv[0])}" --minimized'

    @classmethod
    def is_enabled(cls) -> bool:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, cls.RUN_KEY) as key:
                winreg.QueryValueEx(key, cls.VALUE)
            return True
        except OSError:
            return False

    @classmethod
    def set_enabled(cls, enabled: bool) -> None:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, cls.RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, cls.VALUE, 0, winreg.REG_SZ, cls.command())
            else:
                try:
                    winreg.DeleteValue(key, cls.VALUE)
                except FileNotFoundError:
                    pass


class SingleInstance:
    PORT = 47811
    SHOW_COMMAND = b"show"

    def __init__(self):
        self._socket = None

    def acquire(self) -> bool:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        option = getattr(socket, "SO_EXCLUSIVEADDRUSE", socket.SO_REUSEADDR)
        try:
            sock.setsockopt(socket.SOL_SOCKET, option, 1)
            sock.bind(("127.0.0.1", self.PORT))
            sock.listen(2)
        except OSError:
            sock.close()
            return False
        self._socket = sock
        return True

    def ask_running_instance_to_show(self) -> None:
        try:
            with socket.create_connection(("127.0.0.1", self.PORT), timeout=2) as conn:
                conn.sendall(self.SHOW_COMMAND)
        except OSError:
            pass

    def listen(self, on_show) -> None:
        threading.Thread(target=self._serve, args=(on_show,), daemon=True).start()

    def _serve(self, on_show) -> None:
        while True:
            try:
                conn, _ = self._socket.accept()
            except OSError:
                return
            with conn:
                conn.settimeout(2)
                try:
                    data = conn.recv(16)
                except OSError:
                    continue
                if data.startswith(self.SHOW_COMMAND):
                    on_show()
