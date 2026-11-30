# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Starts KaliburOfKuda, KaliburForge, their checks or their tools, with a Python that has what they need.

The .bat files run this file with whichever Python 3.11 or newer they find first. That one may not have numpy
or OpenCV, so this file (which needs nothing but Python) looks for one that has, in this order:
  1. the Python running this file;
  2. the one named in data/python.txt (one line: the full path of its python.exe);
  3. a Python inside this folder, python/python.exe (for a ready-to-run download, later);
  4. every Python the Windows "py" launcher knows about (py -0p).
The first with everything needed is used, and remembered in data/python.txt for next time.

    python start_kalibur.py                the program
    python start_kalibur.py --connect      the program, Spout2 and Other programs switched on (PostHawk uses this)
    python start_kalibur.py --check        open hidden, draw a little, close (add --rig FOLDER to use a rig)
    python start_kalibur.py --forge        KaliburForge, the maker
    python start_kalibur.py --tests        the automatic checks (run_tests.py)
    python start_kalibur.py --test-rig     write the made-up test critter to rigs/ (tools/make_test_rig.py)
    python start_kalibur.py --character    make a character from a finished drawing (tools/make_character.py ...)
    python start_kalibur.py --maker-setup  set up the maker's Python and its model libraries (tools/set_up_maker.py)
    python start_kalibur.py --maker-check  try each of the maker's models once (tools/check_maker.py)
    python start_kalibur.py --default      make one of your characters the default one (tools/make_default.py)
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MIN_PYTHON = (3, 11)
WORDS = {"numpy": "numpy", "cv2": "OpenCV", "tkinter": "tkinter (the window toolkit)", "soundcard": "soundcard",
         "SpoutGL": "SpoutGL"}
WANTED = ("soundcard", "SpoutGL")   # not needed to start, but a Python that has them too is chosen first
                                    # (the microphone; Spout2)
JOBS = {
    "app": (("numpy", "cv2", "tkinter"), ["-m", "kalibur2d_app"]),
    "check": (("numpy", "cv2", "tkinter"), ["-m", "kalibur2d_app", "--check"]),
    "forge": (("numpy", "cv2", "tkinter"), ["-m", "kaliburforge_app"]),
    "tests": (("numpy", "cv2"), ["run_tests.py"]),
    "test-rig": (("numpy", "cv2"), [str(Path("tools") / "make_test_rig.py")]),
    "character": (("numpy", "cv2"), [str(Path("tools") / "make_character.py")]),
    "maker-setup": ((), [str(Path("tools") / "set_up_maker.py")]),
    "maker-check": (("numpy", "cv2"), [str(Path("tools") / "check_maker.py")]),
    "default": (("numpy", "cv2"), [str(Path("tools") / "make_default.py")]),
}
FLAGS = {"--tests": "tests", "--test-rig": "test-rig", "--character": "character", "--maker-setup": "maker-setup",
         "--maker-check": "maker-check", "--forge": "forge", "--check": "check", "--default": "default"}
WINDOWED = ("app", "forge")         # these open windows of their own: started without a console, not waited for
PROBE = ("import sys\nmissing = []\nfor name in sys.argv[1:]:\n    try:\n        __import__(name)\n"
         "    except Exception:\n        missing.append(name)\n"
         "print('%d.%d|%s' % (sys.version_info[0], sys.version_info[1], ','.join(missing)))\n")
_PY_LIST = re.compile(r"([A-Za-z]:\\.*?pythonw?\.exe)\s*$", re.IGNORECASE)
NO_WINDOW = 0x08000000 if os.name == "nt" else 0                # CREATE_NO_WINDOW: no console flashing up


class Candidate:
    def __init__(self, path, where):
        self.path, self.where = str(path), where
        self.version = None                 # (major, minor) once looked at
        self.missing = None                 # [module names] once looked at; None: it would not run
        self.lacks = []                     # wanted modules it does not have (WANTED)

    def label(self):
        version = f"Python {self.version[0]}.{self.version[1]}" if self.version else "A Python"
        return f"{version} ({self.where}: {self.path})"


def probe(python, modules, run=subprocess.run):
    """((major, minor), [missing module names]) of another Python, or (None, None) if it would not run."""
    try:
        done = run([python, "-c", PROBE, *modules], capture_output=True, text=True, timeout=90,
                   creationflags=NO_WINDOW)
        version, _, missing = done.stdout.strip().splitlines()[-1].partition("|")
        major, minor = (int(v) for v in version.split("."))
        return (major, minor), [m for m in missing.split(",") if m]
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None, None


def parse_py_list(text):
    """The python.exe paths in what "py -0p" prints, for example
         -V:3.15 *        C:\\Users\\you\\AppData\\Local\\Programs\\Python\\Python315\\python.exe
         -3.12-64         C:\\Python312\\python.exe                          (older py launchers)"""
    return [m.group(1) for line in (text or "").splitlines() if (m := _PY_LIST.search(line.strip()))]


def py_launcher_list(run=subprocess.run, windows=os.name == "nt"):
    """The python.exe of every Python the Windows "py" launcher knows about (newest first)."""
    if not windows:
        return []
    try:
        done = run(["py", "-0p"], capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_py_list(done.stdout)


def remembered(root):
    """The python.exe named in data/python.txt, or ''."""
    try:
        for line in (Path(root) / "data" / "python.txt").read_text(encoding="utf-8-sig").splitlines():
            line = line.strip().strip('"').strip()
            if line:
                return line
    except OSError:
        pass
    return ""


def posthawk_python(root, windows=os.name == "nt"):
    """PostHawk's AI Python, if a PostHawk folder sits next to this one (it has numpy, OpenCV and soundcard).
    Only a place to look: KaliburOfKuda needs nothing of PostHawk."""
    venv = Path(root).resolve().parent / "PostHawk" / "ai_python"
    path = venv / ("Scripts/python.exe" if windows else "bin/python3")
    return str(path) if path.is_file() else ""


def candidates(root, current=sys.executable, run=subprocess.run, windows=os.name == "nt"):
    found, seen = [], set()

    def add(path, where):
        if not path:
            return
        key = os.path.normcase(os.path.abspath(path))
        if key not in seen:
            seen.add(key)
            found.append(Candidate(path, where))

    add(current, "the one starting KaliburOfKuda")
    add(remembered(root), "named in data\\python.txt")
    portable = Path(root) / "python" / ("python.exe" if windows else "bin/python3")
    if portable.is_file():
        add(str(portable), "inside the KaliburOfKuda folder")
    posthawk = posthawk_python(root, windows)
    if posthawk:
        add(posthawk, "PostHawk's AI Python, next to this folder")
    for path in py_launcher_list(run, windows):
        add(path, "found by the py launcher")
    return found


def find(root, modules, current=sys.executable, run=subprocess.run, here=None, windows=os.name == "nt", wanted=()):
    """(the first Candidate with Python 3.11+ and every module, [every Candidate looked at]).
    wanted: modules that are not needed but welcome: the first Candidate that has them as well is chosen; if
    none has them, the first one with every needed module."""
    looked, usable = [], None
    wanted = tuple(m for m in wanted if m not in modules)
    for c in candidates(root, current, run, windows):
        if c.path == current and here is not None:
            c.version, c.missing = here(tuple(modules) + wanted)
        elif not os.path.isfile(c.path):
            c.missing = None
        else:
            c.version, c.missing = probe(c.path, tuple(modules) + wanted, run)
        if c.missing is not None:
            c.lacks = [m for m in c.missing if m in wanted]
            c.missing = [m for m in c.missing if m not in wanted]
        looked.append(c)
        if c.version is not None and c.version >= MIN_PYTHON and c.missing == []:
            if not c.lacks or c.where == "named in data\\python.txt":     # the one you named is kept
                return c, looked
            usable = usable or c
    return usable, looked


def look_here(modules):
    """The same answer as probe(), for the Python running this file, without starting another."""
    missing = []
    for name in modules:
        try:
            __import__(name)
        except Exception:
            missing.append(name)
    return tuple(sys.version_info[:2]), missing


def remember(root, path):
    try:
        data = Path(root) / "data"
        data.mkdir(parents=True, exist_ok=True)
        (data / "python.txt").write_text(str(path) + "\n", encoding="utf-8")
    except OSError:
        pass


def explain(looked, modules):
    lines = []
    for c in looked:
        if c.missing is None:
            lines.append(f"  - {c.path} ({c.where}): it is not there, or would not start.")
        elif c.version is not None and c.version < MIN_PYTHON:
            lines.append(f"  - {c.label()}: too old (3.11 or newer is needed).")
        else:
            lines.append(f"  - {c.label()}: no " + ", no ".join(WORDS.get(m, m) for m in c.missing) + ".")
    need = ", ".join(WORDS.get(m, m) for m in modules)
    return (f"KaliburOfKuda needs Python 3.11 or newer with {need}. None of the Pythons looked at has all of them:\n"
            + "\n".join(lines) + "\n\nTo fix it, either:\n"
            "  1. add them to one Python, in a Command Prompt:  py -3 -m pip install numpy opencv-python-headless\n"
            "     (tkinter comes with Python: if it is missing, run the Python installer again, choose Modify and\n"
            "     tick \"tcl/tk and IDLE\");\n"
            "  2. or write the full path of a Python that already has them (its python.exe) on one line in\n"
            "     data\\python.txt in the KaliburOfKuda folder.\n"
            "Then start KaliburOfKuda again. README.md has more.")


def tell(root, title, text):
    print(f"\n{title}\n{text}\n", file=sys.stderr)
    try:
        logs = Path(root) / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        with open(logs / "startup_error.log", "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S  ") + title + "\n" + text + "\n\n")
    except OSError:
        pass
    if sys.stderr is None or "pythonw" in os.path.basename(sys.executable).lower():
        try:                                # no console to read it in: show it in a box
            import tkinter
            from tkinter import messagebox
            box = tkinter.Tk()
            box.withdraw()
            messagebox.showerror(title, text, parent=box)
            box.destroy()
        except Exception:
            pass


def windowless(python):
    """pythonw.exe beside python.exe on Windows (the program then opens without a console window)."""
    if os.name != "nt":
        return python
    path = Path(python)
    other = path.with_name("pythonw.exe")
    return str(other) if path.name.lower() == "python.exe" and other.is_file() else python


def main(argv=None, root=ROOT, current=sys.executable, run=subprocess.run, spawn=subprocess.Popen, here=look_here,
         windows=os.name == "nt", say=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    say = say or tell
    job = next((FLAGS[a] for a in argv if a in FLAGS), "app")
    rest = [a for a in argv if a not in FLAGS]
    modules, command = JOBS[job]
    chosen, looked = find(root, modules, current, run, here, windows, wanted=WANTED if job == "app" else ())
    if chosen is None:
        if job == "tests":
            print("No Python with numpy and OpenCV was found, so the checks that draw will be skipped.\n"
                  "(Start KaliburOfKuda.bat explains how to add them.)\n")
            return run([current, *command, *rest], cwd=str(root)).returncode
        say(root, "KaliburOfKuda cannot start yet", explain(looked, modules))
        return 1
    if chosen.path != current and chosen.where != "named in data\\python.txt":
        remember(root, chosen.path)
    if job in WINDOWED:
        spawn([windowless(chosen.path), *command, *rest], cwd=str(root), creationflags=NO_WINDOW)
        return 0
    return run([chosen.path, *command, *rest], cwd=str(root)).returncode


if __name__ == "__main__":
    sys.exit(main())
