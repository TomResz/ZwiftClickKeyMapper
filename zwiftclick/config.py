import json
import os
from dataclasses import asdict, dataclass, field, fields

from . import APP_ID


@dataclass
class ButtonBinding:
    key: str = ""
    mode: str = "tap"


@dataclass
class Settings:
    plus: ButtonBinding = field(default_factory=lambda: ButtonBinding("Up"))
    minus: ButtonBinding = field(default_factory=lambda: ButtonBinding("Down"))
    device_address: str = ""
    auto_connect: bool = True
    tray_hint_shown: bool = False
    language: str = "auto"

    def binding(self, button: str) -> ButtonBinding:
        return getattr(self, button)


class ConfigStore:
    def __init__(self, path: str | None = None):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        self.path = path or os.path.join(base, APP_ID, "config.json")

    def load(self) -> Settings:
        settings = Settings()
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            return settings
        known = {f.name for f in fields(Settings)}
        for name, value in data.items():
            if name not in known:
                continue
            if name in ("plus", "minus") and isinstance(value, dict):
                current = settings.binding(name)
                key = value.get("key", current.key)
                mode = value.get("mode", current.mode)
                if isinstance(key, str) and isinstance(mode, str):
                    setattr(settings, name, ButtonBinding(key, mode))
            elif isinstance(value, type(getattr(settings, name))):
                setattr(settings, name, value)
        return settings

    def save(self, settings: Settings) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(asdict(settings), fh, indent=2, ensure_ascii=False)
