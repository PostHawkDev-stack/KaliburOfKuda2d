# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Small Windows things, through Windows' own functions (ctypes, part of Python). Needs nothing but Python;
on other systems each one quietly does nothing.

- sharp_on_windows: tell Windows the program draws at the screen's real pixels, so it does not stretch the
  windows (which would blur the avatar on screens set to 125 % or 150 %). Must happen before any window opens.
- own_taskbar_button: KaliburOfKuda gets its own taskbar button instead of being grouped with other Pythons.
- fine_timer: ask Windows for a 1-millisecond timer while the program runs (its usual one ticks about every
  15.6 ms, which makes a steady picture rate wobble), and give it back when it closes.
- desktop_area / keep_on_screen: put a window back where it was, but never where no screen is any more.
"""
import os

APP_ID = "KaliburOfKuda.KaliburOfKuda"


def _windows():
    if os.name != "nt":
        return None
    try:
        import ctypes
        return ctypes
    except ImportError:
        return None


def sharp_on_windows():
    ctypes = _windows()
    if ctypes is None:
        return False
    for attempt in (lambda: ctypes.windll.shcore.SetProcessDpiAwareness(2),      # each screen at its own scale
                    lambda: ctypes.windll.shcore.SetProcessDpiAwareness(1),      # the main screen's scale
                    lambda: ctypes.windll.user32.SetProcessDPIAware()):
        try:
            attempt()
            return True
        except Exception:
            continue
    return False


def own_taskbar_button():
    ctypes = _windows()
    if ctypes is None:
        return False
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        return True
    except Exception:
        return False


_FINE = [False]


def fine_timer(on):
    ctypes = _windows()
    if ctypes is None or bool(on) == _FINE[0]:
        return False
    try:
        (ctypes.windll.winmm.timeBeginPeriod if on else ctypes.windll.winmm.timeEndPeriod)(1)
        _FINE[0] = bool(on)
        return True
    except Exception:
        return False


def desktop_area():
    """(x, y, width, height) of all screens together, or None where this is not known."""
    ctypes = _windows()
    if ctypes is None:
        return None
    try:
        metric = ctypes.windll.user32.GetSystemMetrics
        x, y, w, h = metric(76), metric(77), metric(78), metric(79)    # the virtual screen: every monitor
        return (x, y, w, h) if w > 0 and h > 0 else None
    except Exception:
        return None


def keep_on_screen(x, y, w, h, area, margin=60):
    """A window's place (x, y) moved, if needed, so at least `margin` pixels of it and its title bar are on
    the screens in `area` (x, y, width, height). Unchanged when area is None."""
    if area is None:
        return int(x), int(y)
    ax, ay, aw, ah = area
    x = min(max(int(x), ax - int(w) + margin), ax + aw - margin)
    y = min(max(int(y), ay), ay + ah - margin)
    return x, y
