# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Starting and closing KaliburForge, with any start-up problem explained in plain words.

    python -m kaliburforge_app                 open it
    python -m kaliburforge_app --home FOLDER   keep data/, jobs/, rigs/ and logs/ in FOLDER instead
    python -m kaliburforge_app --check         open hidden, build the window, say what is set up, close
"""
import sys
import traceback

from kalibur2d_app import screen
from kalibur2d_app.main import MIN_PYTHON, missing_parts, tell
from kalibur2d_app.paths import Places


def _option(argv, name):
    if name in argv:
        at = argv.index(name)
        if at + 1 < len(argv):
            return argv[at + 1]
    return None


def run(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    check = "--check" in argv
    places = Places(_option(argv, "--home"))
    if sys.version_info < MIN_PYTHON:
        tell(places, "KaliburForge needs a newer Python",
             f"KaliburForge needs Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer, but this is Python "
             f"{sys.version.split()[0]} ({sys.executable}).", quiet=check)
        return 1
    missing = missing_parts()
    if missing:
        lacking = "\n".join("  - " + words for _, words in missing)
        tell(places, "KaliburForge cannot start yet",
             f"This Python ({sys.executable}) does not have:\n{lacking}\n\n"
             "Start it with \"Start KaliburForge.bat\": it looks for a Python that has them. README.md says how to "
             "add them to one.", quiet=check)
        return 1
    try:
        from kaliburforge import secretary
        secretary.check_seal()
    except Exception as e:
        tell(places, "KaliburForge will not start", str(e), quiet=check)
        return 1
    screen.sharp_on_windows()
    app = None
    try:
        from .window import ForgeWindow
        app = ForgeWindow(places, hidden=check)
        if check:
            for ok, words in app.forge.report()[0]:
                print(("  ok   " if ok else "  --   " if ok is False else "       ") + words)
            print("KaliburForge's window was built and closed: all well.")
            return 0
        app.run()
    except KeyboardInterrupt:
        pass
    except Exception:
        tell(places, "KaliburForge stopped unexpectedly" if app is not None else "KaliburForge could not start",
             traceback.format_exc(), quiet=check)
        return 1
    finally:
        if app is not None:
            app.close()
    return 0
