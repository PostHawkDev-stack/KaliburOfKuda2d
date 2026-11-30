# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""What the tests share: where the KaliburOfKuda folder is, whether this Python can draw, and the Tk stand-in."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
TESTS = ROOT / "tests"
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))


def can_draw():
    try:
        import cv2      # noqa: F401
        import numpy    # noqa: F401
        return True
    except ImportError:
        return False


DRAWS = can_draw()
NEEDS_DRAWING = "numpy and OpenCV are not installed in this Python"


def window_toolkit():
    """The real tkinter when it works here (a screen is there), else the stand-in in tests/support/faketk.
    Must be called before anything imports tkinter. Gives (tkinter, True if real)."""
    if os.environ.get("KALIBUR_STAND_IN") != "1":
        try:
            import tkinter
            root = tkinter.Tk()
            root.withdraw()
            root.destroy()
            return tkinter, True
        except Exception:
            for name in [m for m in sys.modules if m == "tkinter" or m.startswith("tkinter.")]:
                del sys.modules[name]
    sys.path.insert(0, str(TESTS / "support" / "faketk"))
    import tkinter
    return tkinter, False
