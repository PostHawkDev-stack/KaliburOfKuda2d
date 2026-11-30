# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Colours, letters, and the flat buttons the windows are built from: black background, white text.

The buttons and switches are drawn by the program itself from the plainest parts of tkinter (labels), so
they look the same on every computer and always follow the theme.
"""
import tkinter as tk
import tkinter.font as tkfont

BG = "#000000"
FG = "#FFFFFF"
SOFT = "#A6A6A6"            # quieter text
LINE = "#404040"            # edges, and buttons that cannot be pressed now
FIELD = "#161616"           # a button's face
HOVER = "#2A2A2A"
GOOD = "#7CE38B"
WARN = "#F2C14E"
BAD = "#FF6B6B"
FAMILIES = ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Noto Sans", "DejaVu Sans", "Arial", "Helvetica")


class Theme:
    """The four letter sizes everything shares. Needs the window to exist first."""

    def __init__(self, root, size=10):
        try:
            have = set(tkfont.families(root))
        except tk.TclError:
            have = set()
        family = next((f for f in FAMILIES if f in have), "Helvetica")
        self.font = tkfont.Font(root=root, family=family, size=size)
        self.bold = tkfont.Font(root=root, family=family, size=size, weight="bold")
        self.big = tkfont.Font(root=root, family=family, size=size + 6, weight="bold")
        self.small = tkfont.Font(root=root, family=family, size=max(size - 1, 7))

    def release(self):
        """Give the fonts back to the window toolkit now, on the window thread (the program calls this as it
        closes). Otherwise the toolkit's own clean-up runs whenever Python's garbage collector meets the fonts,
        which can be on another thread, such as the microphone's. A call into the toolkit from another thread
        waits for the window thread to answer, and after closing it never does: that thread would hang.
        (Found on a real PC 2026-11-24, in the checks, which open and close the program many times.)"""
        for f in (self.font, self.bold, self.big, self.small):
            if getattr(f, "delete_font", False):
                try:
                    f._call("font", "delete", f.name)
                except Exception:               # the toolkit may already be gone: nothing left to give back
                    pass
                f.delete_font = False

class FlatButton(tk.Label):
    """A flat button. chosen=True shows it white (the option in use)."""

    def __init__(self, parent, theme, text, command=None, chosen=False, small=False):
        super().__init__(parent, text=text, font=theme.small if small else theme.font, bg=FIELD, fg=FG,
                         padx=8 if small else 12, pady=2 if small else 5, cursor="hand2", highlightthickness=1,
                         highlightbackground=LINE, highlightcolor=FG, takefocus=1)
        self.command = command
        self.enabled = True
        self.chosen = bool(chosen)
        self._inside = False
        self.bind("<Button-1>", self._click)
        self.bind("<Return>", self._click)
        self.bind("<space>", self._click)
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self._paint()

    def _paint(self):
        if not self.enabled:
            bg, fg = BG, LINE
        elif self.chosen:
            bg, fg = FG, BG
        else:
            bg, fg = (HOVER if self._inside else FIELD), FG
        self.configure(bg=bg, fg=fg, cursor="hand2" if self.enabled else "")

    def _hover(self, inside):
        self._inside = inside
        if self.winfo_exists():
            self._paint()

    def _click(self, event=None):
        if self.enabled and self.command is not None:
            self.command()          # it may close the window: nothing here touches the button afterwards

    def set_enabled(self, on):
        if bool(on) != self.enabled:
            self.enabled = bool(on)
            self._paint()

    def set_chosen(self, on):
        if bool(on) != self.chosen:
            self.chosen = bool(on)
            self._paint()


class Switch(FlatButton):
    """On / Off. on_change(new_state) is called when it is pressed."""

    def __init__(self, parent, theme, on, on_change):
        self.on_change = on_change
        super().__init__(parent, theme, "On" if on else "Off", command=self._toggle, chosen=on, small=True)

    @property
    def on(self):
        return self.chosen

    def set(self, on):
        self.set_chosen(on)
        self.configure(text="On" if on else "Off")

    def _toggle(self):
        self.set(not self.chosen)
        self.on_change(self.chosen)


class Choice(tk.Frame):
    """A row of options, one chosen. on_pick(value) is called with the option pressed."""

    def __init__(self, parent, theme, options, value, on_pick):
        super().__init__(parent, bg=BG)
        self.on_pick = on_pick
        self.buttons = {}
        for label, option in options:
            b = FlatButton(self, theme, label, command=lambda o=option: self._pick(o), chosen=option == value, small=True)
            b.pack(side="left", padx=(0, 4))
            self.buttons[option] = b

    def set(self, value):
        for option, b in self.buttons.items():
            b.set_chosen(option == value)

    def _pick(self, option):
        self.set(option)
        self.on_pick(option)


class Slider(tk.Scale):
    """A number on a slide. on_move(value) is called when it changes (by hand or by set())."""

    def __init__(self, parent, theme, lowest, highest, step, value, on_move, length=240):
        self.on_move = on_move
        self._last = float(value)
        super().__init__(parent, from_=lowest, to=highest, resolution=step, orient="horizontal", length=length,
                         showvalue=1, bg=BG, fg=FG, troughcolor=FIELD, activebackground=HOVER, highlightthickness=0,
                         bd=0, sliderrelief="flat", font=theme.small, command=self._moved)
        self.set(value)

    def _moved(self, text):
        try:
            value = float(text)
        except (TypeError, ValueError):
            return
        if abs(value - self._last) > 1e-9:         # Tk also calls this after set(): only real changes count
            self._last = value
            self.on_move(value)


def section(parent, theme, title):
    tk.Label(parent, text=title, font=theme.bold, bg=BG, fg=FG, anchor="w").pack(fill="x", pady=(14, 4))


def row(parent):
    frame = tk.Frame(parent, bg=BG)
    frame.pack(fill="x", pady=2)
    return frame


def words(parent, theme, text="", colour=SOFT, small=True, wrap=440, pady=0):
    label = tk.Label(parent, text=text, font=theme.small if small else theme.font, bg=BG, fg=colour, anchor="w",
                     justify="left", wraplength=wrap)
    label.pack(fill="x", pady=pady)
    return label
