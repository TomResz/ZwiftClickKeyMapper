import pystray

from . import APP_ID, APP_NAME
from .i18n import t
from .icon import draw_click_icon
from .ui.theme import RED, STATE_COLORS


class TrayIcon:
    def __init__(self, on_action):
        self._on_action = on_action
        self._state = "disconnected"
        self._enabled = True
        self._autostart = False
        self._battery = None
        self._icon = pystray.Icon(APP_ID, draw_click_icon(64, STATE_COLORS["disconnected"]), APP_NAME,
                                  self._build_menu())

    def _action(self, name: str):
        return lambda _icon, _item: self._on_action(name)

    def _build_menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem(lambda _i: t("tray_show"), self._action("show"), default=True),
            pystray.MenuItem(lambda _i: t("tray_status", state=t(f"state_{self._state}")), None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda _i: t("mapping_enabled"), self._action("toggle_mapping"),
                             checked=lambda _i: self._enabled),
            pystray.MenuItem(lambda _i: t("connect") if self._state == "disconnected" else t("disconnect"),
                             self._action("toggle_connection")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda _i: t("autostart"), self._action("toggle_autostart"),
                             checked=lambda _i: self._autostart),
            pystray.MenuItem(lambda _i: t("tray_quit"), self._action("quit")),
        )

    def start(self) -> None:
        self._icon.run_detached()

    def stop(self) -> None:
        try:
            self._icon.stop()
        except Exception:
            pass

    @property
    def visible(self) -> bool:
        return self._icon.visible

    @property
    def title(self) -> str:
        return self._icon.title

    def update(self, state: str, enabled: bool, autostart: bool, battery: int | None) -> None:
        self._state, self._enabled, self._autostart, self._battery = state, enabled, autostart, battery
        lines = [APP_NAME, t(f"state_{state}")]
        if battery is not None and state == "connected":
            lines.append(t("tray_battery", level=battery))
        if not enabled:
            lines.append(t("tray_mapping_off"))
        color = STATE_COLORS.get(state, STATE_COLORS["disconnected"]) if enabled else RED
        try:
            self._icon.icon = draw_click_icon(64, color)
            self._icon.title = "\n".join(lines)[:127]
            self._icon.update_menu()
        except Exception:
            pass

    def notify(self, text: str) -> None:
        try:
            self._icon.notify(text, APP_NAME)
        except Exception:
            pass
