import customtkinter as ctk

BG = "#0f1115"
CARD = "#181b22"
CARD_BORDER = "#252a34"
FIELD = "#232833"
FIELD_HOVER = "#2c3240"
FIELD_ACTIVE = "#363d4d"
POPUP = "#1d2129"
TEXT = "#e8eaf0"
MUTED = "#8b93a5"
ACCENT = "#fc6719"
ACCENT_HOVER = "#e0560c"
DANGER_BG = "#3a2a2a"
DANGER_HOVER = "#4a3030"
GREEN = "#2ecc71"
AMBER = "#f5a524"
RED = "#e74c3c"
GREY = "#5b6272"

STATE_COLORS = {"connected": GREEN, "connecting": AMBER, "disconnected": GREY}

BUTTON_STYLES = {
    "plus": {"color": "#fc6719", "dim": "#2a1a10", "hover": "#e0560c"},
    "minus": {"color": "#1fb5d6", "dim": "#0f2429", "hover": "#1597b4"},
}


def font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=size, weight=weight)


def mono(size: int = 11) -> ctk.CTkFont:
    return ctk.CTkFont(family="Consolas", size=size)
