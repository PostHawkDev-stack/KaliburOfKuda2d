# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Starting and closing the program, with any start-up problem explained in plain words.

    python -m kalibur2d_app                  open it
    python -m kalibur2d_app --check          open hidden, open the rig (if one is set), draw a few pictures, close,
                                           and say how it went (the tests use it; so can you, on any computer)
    python -m kalibur2d_app --rig FOLDER     open this rig (with --check or --try: for this run only)
    python -m kalibur2d_app --try            a try-out: nothing is saved, so your settings and the rig you had open
                                           are as they were next time (KaliburForge's "Try her out" uses it)
    python -m kalibur2d_app --home FOLDER    keep data/ and logs/ in FOLDER instead (the tests use it)
    python -m kalibur2d_app --mics           list the microphones Windows has (needs only the soundcard package)

When it starts without a console window, a start-up problem is shown in a message box and written to
logs/startup_error.log as well. This file needs nothing but Python: it checks for numpy, OpenCV and tkinter
before anything uses them.
"""
import sys
import time
import traceback

from . import screen
from .paths import Places

MIN_PYTHON = (3, 11)
NEEDED = (("tkinter", "tkinter, Python's own window toolkit (\"tcl/tk\" in the Python installer)"),
          ("numpy", "numpy"),
          ("cv2", "OpenCV (the package opencv-python-headless)"))


def tell(places, title, text, quiet=False):
    """Report a start-up problem every way we can: console, log file and (unless quiet) a message box."""
    print(f"\n{title}\n{text}\n", file=sys.stderr)
    try:
        places.logs.mkdir(parents=True, exist_ok=True)
        with open(places.startup_errors, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S  ") + title + "\n" + text + "\n\n")
    except OSError:
        pass
    if quiet:
        return
    try:
        import tkinter
        from tkinter import messagebox
        box = tkinter.Tk()
        box.withdraw()
        messagebox.showerror(title, text, parent=box)
        box.destroy()
    except Exception:
        pass


def missing_parts():
    """[(module, words)] of what this Python lacks."""
    missing = []
    for module, words in NEEDED:
        try:
            __import__(module)
        except Exception:
            missing.append((module, words))
    return missing


def list_mics(loader=None, out=None):
    """Print the microphones (for --mics). 0 if they could be listed, 1 if not."""
    from .inputs.microphone import DEFAULT_WORDS, INSTALL, load_soundcard
    out = out or sys.stdout
    soundcard, why = (loader or load_soundcard)()
    if soundcard is None:
        print(f"The soundcard package cannot be loaded in this Python ({why}).\n"
              f"To add it:  {INSTALL.format(python=sys.executable)}", file=out)
        return 1
    try:
        mics = list(soundcard.all_microphones())
        default = soundcard.default_microphone()
    except Exception as e:
        print(f"The microphones could not be listed ({type(e).__name__}: {e}).", file=out)
        return 1
    if not mics:
        print("Windows has no microphones.", file=out)
        return 0
    default_name = str(default.name) if default is not None else ""
    print("The microphones Windows has (\"Next microphone\" in the control window goes through them):", file=out)
    for mic in mics:
        mark = f"   <- {DEFAULT_WORDS}" if str(mic.name) == default_name else ""
        print(f"  {mic.name}{mark}", file=out)
    return 0


def _option(argv, name):
    if name in argv and argv.index(name) + 1 < len(argv):
        return argv[argv.index(name) + 1]
    return None


def run(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    check = "--check" in argv
    places = Places(_option(argv, "--home"))
    rig = _option(argv, "--rig")
    if "--mics" in argv:
        return list_mics()
    if sys.version_info < MIN_PYTHON:
        tell(places, "KaliburOfKuda needs a newer Python",
             f"KaliburOfKuda needs Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer, but this is Python "
             f"{sys.version.split()[0]} ({sys.executable}).", quiet=check)
        return 1
    missing = missing_parts()
    if missing:
        lacking = "\n".join("  - " + words for _, words in missing)
        tell(places, "KaliburOfKuda cannot start yet",
             f"This Python ({sys.executable}) does not have:\n{lacking}\n\n"
             "Start KaliburOfKuda with \"Start KaliburOfKuda.bat\": it looks for a Python that has them. "
             "README.md says how to add them to one.", quiet=check)
        return 1
    screen.sharp_on_windows()
    screen.own_taskbar_button()
    screen.fine_timer(True)
    app = None
    try:
        from .app import App
        app = App(places, hidden=check, save=not (check or "--try" in argv), draw_hidden=check)
        app.start(rig=rig, connect="--connect" in argv)
        if check:
            app.check_and_close()
        app.run()
    except KeyboardInterrupt:
        pass
    except Exception:
        title = "KaliburOfKuda stopped unexpectedly" if app is not None else "KaliburOfKuda could not start"
        tell(places, title, traceback.format_exc(), quiet=check)
        return 1
    finally:
        if app is not None:
            app.close()
        screen.fine_timer(False)
    return app.exit_code if app is not None else 0
