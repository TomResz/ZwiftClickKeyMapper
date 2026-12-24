import tkinter as tk

import customtkinter as ctk

from ..config import ButtonBinding
from ..i18n import t
from ..mapper import MODES
from .theme import ACCENT, BUTTON_STYLES, CARD, CARD_BORDER, FIELD, FIELD_HOVER, MUTED, POPUP, TEXT, font


def _scaling(widget) -> float:
    return ctk.ScalingTracker.get_widget_scaling(widget)


def _pointer_inside(widget) -> bool:
    x, y = widget.winfo_pointerxy()
    return (widget.winfo_rootx() <= x < widget.winfo_rootx() + widget.winfo_width()
            and widget.winfo_rooty() <= y < widget.winfo_rooty() + widget.winfo_height())


class Card(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=CARD, corner_radius=16, border_width=1, border_color=CARD_BORDER, **kwargs)


class SectionLabel(ctk.CTkLabel):
    def __init__(self, master, text: str):
        super().__init__(master, text=text, font=font(11, "bold"), text_color=MUTED)


class StatusDot(ctk.CTkFrame):
    def __init__(self, master, color: str, size: int = 10):
        super().__init__(master, width=size, height=size, corner_radius=size // 2, fg_color=color)

    def set_color(self, color: str) -> None:
        self.configure(fg_color=color)


class Chevron(tk.Canvas):
    def __init__(self, master, color: str, bg: str):
        scale = _scaling(master)
        width, height = round(12 * scale), round(8 * scale)
        super().__init__(master, width=width, height=height, bg=bg, highlightthickness=0, bd=0)
        pad = 1.5 * scale
        self.create_line(pad, pad, width / 2, height - pad, width - pad, pad,
                         fill=color, width=max(1.5, 1.8 * scale), capstyle="round", joinstyle="round")

    def set_background(self, color: str) -> None:
        self.configure(bg=color)


class Dropdown(ctk.CTkFrame):
    POPUP_HEIGHT = 340
    ITEM_HEIGHT = 30
    SCROLL_STEP = 4

    def __init__(self, master, items: list, value=None, on_select=None, accent: str = ACCENT, height: int = 36,
                 width: int = 200):
        super().__init__(master, width=width, height=height, corner_radius=10, fg_color=FIELD,
                         border_width=1, border_color=FIELD_HOVER)
        self._items = list(items)
        self._value = value
        self._on_select = on_select
        self._accent = accent
        self._popup = None
        self._list = None
        self._buttons = {}

        self._label = ctk.CTkLabel(self, text="", font=font(13), text_color=TEXT, anchor="w", fg_color="transparent")
        self._label.place(x=12, rely=0.5, anchor="w")
        self._chevron = Chevron(self, color=MUTED, bg=FIELD)
        self._chevron.place(relx=1.0, x=-14, rely=0.5, anchor="e")
        for widget in (self, self._label, self._chevron):
            widget.bind("<Button-1>", lambda _e: self.toggle(), add="+")
            widget.bind("<Enter>", lambda _e: self._set_hover(True), add="+")
            widget.bind("<Leave>", lambda _e: self._set_hover(_pointer_inside(self)), add="+")
        self._refresh_label()

    @property
    def value(self):
        return self._value

    def set_value(self, value) -> None:
        self._value = value
        self._refresh_label()

    def set_items(self, items: list, value=None) -> None:
        self._items = list(items)
        self._value = value
        if self._popup is not None:
            self._popup.destroy()
            self._popup = None
        self._refresh_label()

    def set_placeholder(self, text: str) -> None:
        self._value = None
        self._label.configure(text=text, text_color=MUTED)

    def _label_for(self, value) -> str:
        return next((label for item_value, label in self._items if item_value == value), "")

    def _refresh_label(self) -> None:
        self._label.configure(text=self._label_for(self._value), text_color=TEXT)

    def _set_hover(self, hover: bool) -> None:
        color = FIELD_HOVER if hover else FIELD
        self.configure(fg_color=color)
        self._chevron.set_background(color)

    def toggle(self) -> None:
        if self._popup is not None and self._popup.winfo_viewable():
            self.close()
        elif self._items:
            self.open()

    def open(self) -> None:
        if self._popup is None:
            self._build_popup()
        for value, button in self._buttons.items():
            selected = value == self._value
            button.configure(fg_color=self._accent if selected else "transparent",
                             text_color="#ffffff" if selected else TEXT)
        self.update_idletasks()
        height = min(self.POPUP_HEIGHT, len(self._items) * self.ITEM_HEIGHT + 16)
        pixel_height = round(height * _scaling(self))
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height() + 4
        if y + pixel_height > self.winfo_screenheight() - 40:
            y = self.winfo_rooty() - pixel_height - 4
        window_scale = ctk.ScalingTracker.get_window_scaling(self._popup)
        self._popup.geometry(f"{int(self.winfo_width() / window_scale)}x{height}+{x}+{y}")
        self._popup.deiconify()
        self._popup.lift()
        self._popup.focus_force()
        self._popup.grab_set()
        values = [value for value, _ in self._items]
        if self._value in values:
            position = max(0.0, (values.index(self._value) - 3) / len(values))
            self.after(10, lambda: self._list._parent_canvas.yview_moveto(position))

    def close(self) -> None:
        if self._popup is None:
            return
        try:
            self._popup.grab_release()
        except tk.TclError:
            pass
        self._popup.withdraw()

    def _build_popup(self) -> None:
        popup = ctk.CTkToplevel(self)
        popup.withdraw()
        popup.overrideredirect(True)
        popup.configure(fg_color=CARD_BORDER)
        popup.attributes("-topmost", True)
        listing = ctk.CTkScrollableFrame(popup, fg_color=POPUP, corner_radius=10,
                                         scrollbar_button_color="#3a4150", scrollbar_button_hover_color="#4a5263")
        listing.pack(fill="both", expand=True, padx=1, pady=1)
        listing._parent_canvas.configure(yscrollincrement=self.SCROLL_STEP)
        self._buttons = {}
        for value, label in self._items:
            button = ctk.CTkButton(listing, text=label, anchor="w", height=self.ITEM_HEIGHT, corner_radius=6,
                                   font=font(12), fg_color="transparent", hover_color=FIELD_HOVER, text_color=TEXT,
                                   command=lambda v=value: self._select(v))
            button.pack(fill="x", padx=2)
            self._buttons[value] = button
        popup.bind("<Escape>", lambda _e: self.close())
        popup.bind("<Button-1>", self._on_popup_click, add="+")
        popup.bind("<FocusOut>", lambda _e: self.after(80, self._close_if_unfocused), add="+")
        self._popup = popup
        self._list = listing

    def _on_popup_click(self, event) -> None:
        popup = self._popup
        inside = (popup.winfo_rootx() <= event.x_root < popup.winfo_rootx() + popup.winfo_width()
                  and popup.winfo_rooty() <= event.y_root < popup.winfo_rooty() + popup.winfo_height())
        if not inside:
            self.close()

    def _close_if_unfocused(self) -> None:
        if self._popup is not None and self._popup.winfo_viewable() and self.focus_get() is None:
            self.close()

    def _select(self, value) -> None:
        self.close()
        self.set_value(value)
        if self._on_select:
            self._on_select(value)


class ButtonTile(ctk.CTkFrame):
    BAR_LENGTH = 46
    BAR_THICKNESS = 10

    def __init__(self, master, button: str):
        self._style = BUTTON_STYLES[button]
        super().__init__(master, height=110, corner_radius=55, fg_color=self._style["dim"],
                         border_width=2, border_color=self._style["color"])
        self.pack_propagate(False)
        self._bars = [self._bar(self.BAR_LENGTH, self.BAR_THICKNESS)]
        if button == "plus":
            self._bars.append(self._bar(self.BAR_THICKNESS, self.BAR_LENGTH))
        for bar in self._bars:
            bar.place(relx=0.5, rely=0.5, anchor="center")

    def _bar(self, width: int, height: int) -> ctk.CTkFrame:
        return ctk.CTkFrame(self, width=width, height=height, corner_radius=3,
                            fg_color=self._style["color"], bg_color=self._style["dim"])

    def set_pressed(self, pressed: bool) -> None:
        background = self._style["color"] if pressed else self._style["dim"]
        foreground = "#ffffff" if pressed else self._style["color"]
        self.configure(fg_color=background)
        for bar in self._bars:
            bar.configure(fg_color=foreground, bg_color=background)


class ButtonCard(Card):
    def __init__(self, master, button: str, binding: ButtonBinding, key_names: list, on_change):
        super().__init__(master)
        style = BUTTON_STYLES[button]
        self._count = 0

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(16, 8))
        ctk.CTkLabel(header, text=t(f"button_{button}"), font=font(15, "bold"), text_color=TEXT).pack(side="left")
        self._count_label = ctk.CTkLabel(header, text="0x", font=font(12), text_color=MUTED)
        self._count_label.pack(side="right")

        self._tile = ButtonTile(self, button)
        self._tile.pack(fill="x", padx=18, pady=(0, 14))

        SectionLabel(self, t("key_label")).pack(anchor="w", padx=18)
        key_items = [("", t("key_none"))] + [(name, name) for name in key_names]
        self._key = Dropdown(self, key_items, value=binding.key if binding.key in key_names else "",
                             accent=style["color"], on_select=lambda _v: on_change())
        self._key.pack(fill="x", padx=18, pady=(4, 12))

        SectionLabel(self, t("mode_label")).pack(anchor="w", padx=18)
        self._mode_labels = {mode: t(f"mode_{mode}") for mode in MODES}
        self._mode = ctk.StringVar(value=self._mode_labels.get(binding.mode, self._mode_labels["tap"]))
        ctk.CTkSegmentedButton(self, variable=self._mode, values=list(self._mode_labels.values()),
                               command=lambda _v: on_change(), height=34, corner_radius=10, font=font(12),
                               fg_color=FIELD, unselected_color=FIELD, unselected_hover_color=FIELD_HOVER,
                               selected_color=style["color"], selected_hover_color=style["hover"],
                               text_color=TEXT).pack(fill="x", padx=18, pady=(4, 18))

    @property
    def binding(self) -> ButtonBinding:
        mode = next((m for m, label in self._mode_labels.items() if label == self._mode.get()), "tap")
        return ButtonBinding(self._key.value or "", mode)

    def set_pressed(self, pressed: bool) -> None:
        if pressed:
            self._count += 1
            self._count_label.configure(text=f"{self._count}x")
        self._tile.set_pressed(pressed)

