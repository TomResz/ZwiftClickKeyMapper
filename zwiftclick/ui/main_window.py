import time

import customtkinter as ctk

from .. import APP_NAME
from ..config import ButtonBinding, Settings
from ..i18n import AUTO, LANGUAGE_NAMES, t
from ..system import resource_path
from .theme import (ACCENT, ACCENT_HOVER, AMBER, BG, CARD, CARD_BORDER, DANGER_BG, DANGER_HOVER, FIELD,
                    FIELD_HOVER, GREEN, GREY, MUTED, RED, STATE_COLORS, TEXT, font, mono)
from .widgets import ButtonCard, Card, Dropdown, SectionLabel, StatusDot

BUTTONS = ("plus", "minus")
LOG_LIMIT = 500


class MainWindow:
    def __init__(self, root: ctk.CTk, settings: Settings, key_names: list, controller):
        self.root = root
        self._controller = controller
        self._key_names = key_names
        self._log_visible = False
        self._language_value = settings.language if settings.language in LANGUAGE_NAMES else AUTO

        root.title(APP_NAME)
        root.geometry("800x640")
        root.minsize(740, 600)
        root.configure(fg_color=BG)
        try:
            root.iconbitmap(resource_path("icon.ico"))
        except Exception:
            pass
        root.protocol("WM_DELETE_WINDOW", controller.on_window_close)
        root.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_device_card(settings)
        self._build_button_cards(settings)
        self._build_footer()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self.root, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 12))

        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.pack(side="left")
        ctk.CTkLabel(titles, text=APP_NAME, font=font(24, "bold"), text_color=TEXT).pack(anchor="w")
        ctk.CTkLabel(titles, text=t("app_subtitle"), font=font(12), text_color=MUTED).pack(anchor="w")

        badges = ctk.CTkFrame(header, fg_color="transparent")
        badges.pack(side="right")
        languages = [(AUTO, t("language_auto"))] + list(LANGUAGE_NAMES.items())
        self._language = Dropdown(badges, languages, value=self._language_value, width=150, height=38,
                                  on_select=self._controller.on_language_changed)
        self._language.pack(side="left", padx=(0, 8))
        status = self._badge(badges)
        status.pack(side="left", padx=(0, 8))
        self._status_dot = StatusDot(status, GREY)
        self._status_dot.pack(side="left", padx=(14, 8), pady=10)
        self._status_text = ctk.CTkLabel(status, text=t("state_disconnected"), font=font(12, "bold"), text_color=TEXT)
        self._status_text.pack(side="left", padx=(0, 14))

        battery = self._badge(badges)
        battery.pack(side="left")
        self._battery_bar = ctk.CTkProgressBar(battery, width=46, height=10, corner_radius=4,
                                               fg_color=FIELD_HOVER, progress_color=FIELD_HOVER)
        self._battery_bar.set(0)
        self._battery_bar.pack(side="left", padx=(12, 6), pady=10)
        self._battery_text = ctk.CTkLabel(battery, text="-", font=font(12, "bold"), text_color=TEXT, width=36)
        self._battery_text.pack(side="left", padx=(0, 12))

    @staticmethod
    def _badge(master) -> ctk.CTkFrame:
        return ctk.CTkFrame(master, fg_color=CARD, corner_radius=14, border_width=1, border_color=CARD_BORDER)

    def _build_device_card(self, settings: Settings) -> None:
        card = Card(self.root)
        card.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 14))
        card.grid_columnconfigure(0, weight=1)
        SectionLabel(card, t("section_device")).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 4))

        self._devices = Dropdown(card, [], height=38)
        self._devices.grid(row=1, column=0, sticky="ew", padx=(18, 8), pady=(0, 10))
        if settings.device_address:
            self._devices.set_items([(settings.device_address, t("device_last", address=settings.device_address))],
                                    settings.device_address)
        else:
            self._devices.set_placeholder(t("device_hint"))

        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.grid(row=1, column=1, sticky="e", padx=(0, 18), pady=(0, 10))
        self._scan_button = ctk.CTkButton(actions, text=t("scan"), width=92, height=38, corner_radius=10,
                                          font=font(13), fg_color=FIELD_HOVER, hover_color="#363d4d",
                                          text_color=TEXT, command=self._controller.on_scan)
        self._scan_button.pack(side="left", padx=(0, 6))
        self._connect_button = ctk.CTkButton(actions, text=t("connect"), width=110, height=38, corner_radius=10,
                                             font=font(13, "bold"), fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                             command=self._controller.on_connect_clicked)
        self._connect_button.pack(side="left")

        options = ctk.CTkFrame(card, fg_color="transparent")
        options.grid(row=2, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 14))
        self._auto_connect = ctk.BooleanVar(value=settings.auto_connect)
        self._switch(options, t("auto_connect"), self._auto_connect,
                     lambda: self._controller.on_auto_connect_changed(self._auto_connect.get())
                     ).pack(side="left", padx=(0, 24))
        self._autostart = ctk.BooleanVar(value=False)
        self._switch(options, t("autostart"), self._autostart,
                     lambda: self._controller.on_autostart_changed(self._autostart.get())).pack(side="left")

    @staticmethod
    def _switch(master, text: str, variable, command) -> ctk.CTkSwitch:
        return ctk.CTkSwitch(master, text=text, variable=variable, command=command, font=font(12),
                             text_color=MUTED, progress_color=ACCENT)

    def _build_button_cards(self, settings: Settings) -> None:
        grid = ctk.CTkFrame(self.root, fg_color="transparent")
        grid.grid(row=2, column=0, sticky="ew", padx=24)
        grid.grid_columnconfigure((0, 1), weight=1, uniform="buttons")
        self._cards = {}
        for column, button in enumerate(BUTTONS):
            card = ButtonCard(grid, button, settings.binding(button), self._key_names,
                              self._controller.on_bindings_changed)
            card.grid(row=0, column=column, sticky="nsew", padx=(0, 7) if column == 0 else (7, 0))
            self._cards[button] = card

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self.root, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=24, pady=(14, 10))
        self._mapping = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(footer, text=t("mapping_enabled"), variable=self._mapping, font=font(13, "bold"),
                      text_color=TEXT, progress_color=GREEN,
                      command=lambda: self._controller.on_mapping_changed(self._mapping.get())).pack(side="left")
        self._log_button = ctk.CTkButton(footer, text=t("log_show"), width=110, height=30, corner_radius=8,
                                         font=font(12), fg_color="transparent", border_width=1,
                                         border_color=CARD_BORDER, hover_color=FIELD, text_color=MUTED,
                                         command=self.toggle_log)
        self._log_button.pack(side="right")
        self._log = ctk.CTkTextbox(self.root, height=140, corner_radius=12, fg_color=CARD, border_width=1,
                                   border_color=CARD_BORDER, text_color=MUTED, font=mono(), state="disabled")

    def bindings(self) -> dict:
        return {button: card.binding for button, card in self._cards.items()}

    def binding(self, button: str) -> ButtonBinding:
        return self._cards[button].binding

    def selected_address(self) -> str | None:
        return self._devices.value

    def set_connection_state(self, state: str) -> None:
        self._status_dot.set_color(STATE_COLORS.get(state, GREY))
        self._status_text.configure(text=t(f"state_{state}"))
        if state == "disconnected":
            self._connect_button.configure(text=t("connect"), fg_color=ACCENT, hover_color=ACCENT_HOVER)
        else:
            self._connect_button.configure(text=t("disconnect"), fg_color=DANGER_BG, hover_color=DANGER_HOVER)

    def set_battery(self, level: int) -> None:
        level = max(0, min(100, int(level)))
        color = GREEN if level > 40 else AMBER if level > 15 else RED
        self._battery_bar.set(level / 100)
        self._battery_bar.configure(progress_color=color)
        self._battery_text.configure(text=f"{level}%")

    def set_scanning(self, scanning: bool) -> None:
        self._scan_button.configure(text=t("scanning") if scanning else t("scan"),
                                    state="disabled" if scanning else "normal")

    def set_devices(self, devices: list, selected: str | None = None) -> None:
        if devices:
            addresses = [d.address for d in devices]
            current = selected if selected in addresses else addresses[0]
            self._devices.set_items([(d.address, d.label) for d in devices], current)
        else:
            self._devices.set_items([])
            self._devices.set_placeholder(t("device_not_found"))

    def show_button(self, button: str, pressed: bool) -> None:
        self._cards[button].set_pressed(pressed)

    def set_mapping_enabled(self, enabled: bool) -> None:
        self._mapping.set(enabled)

    def set_autostart(self, enabled: bool) -> None:
        self._autostart.set(enabled)

    def log_text(self) -> str:
        return self._log.get("1.0", "end-1c")

    def restore_log(self, text: str) -> None:
        if not text:
            return
        self._log.configure(state="normal")
        self._log.insert("1.0", text + "\n")
        self._log.see("end")
        self._log.configure(state="disabled")

    def destroy(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()
        for row in range(5):
            self.root.grid_rowconfigure(row, weight=0)

    def append_log(self, text: str) -> None:
        self._log.configure(state="normal")
        self._log.insert("end", f"{time.strftime('%H:%M:%S')}  {text}\n")
        lines = int(self._log.index("end-1c").split(".")[0])
        if lines > LOG_LIMIT:
            self._log.delete("1.0", f"{lines - LOG_LIMIT}.0")
        self._log.see("end")
        self._log.configure(state="disabled")

    def toggle_log(self) -> None:
        self._log_visible = not self._log_visible
        if self._log_visible:
            self._log.grid(row=4, column=0, sticky="nsew", padx=24, pady=(0, 18))
            self.root.grid_rowconfigure(4, weight=1)
            self.root.geometry(f"{self.root.winfo_width()}x{max(self.root.winfo_height(), 800)}")
            self._log_button.configure(text=t("log_hide"))
        else:
            self._log.grid_forget()
            self.root.grid_rowconfigure(4, weight=0)
            self._log_button.configure(text=t("log_show"))

    def show(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", False))
        self.root.focus_force()

    def hide(self) -> None:
        self.root.withdraw()
