# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Runs all of KaliburOfKuda's automatic checks and says in plain words whether it works on this computer.

On Windows, double-click "Run the tests.bat". Anywhere else:  python3 run_tests.py
A full report is saved to logs/test_report.txt (send that file if something fails).
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

ABOUT = {
    "test_dials": "dials: what drives the avatar, and who wins when several things set the same one",
    "test_springs": "springs and the step-by-step motion",
    "test_speech": "from loudness to speaking",
    "test_rig": "Rig2D: rig.json read, checked and written, and problems said in plain words",
    "test_moves": "how places move: a part's mesh, the head's turn with its outline kept, the bones and their shares",
    "test_engine": "the engine: the test critter opened, drawn as she was drawn, blinking, looking, talking, turning, "
                   "swaying and settling, the graphics card's picture and the processor's the same",
    "test_forge": "KaliburForge's own ways: the critter cut out, her eyes, face and mouth found, split into parts "
                  "that lay back together as her drawing, her open mouths, her rig packed and written",
    "test_models": "KaliburForge's models, with stand-ins: the job sheet and its rules, the secretary's server started "
                   "and asked, the painting helper asked, cards chosen, a whole job through both gates",
    "test_forge_window": "KaliburForge's window: a character taken from a picture to a rig with its buttons, sent "
                         "back at gate 2 with her eyes pointed out by hand and with less sway",
    "test_maker_tools": "the maker's tools: its own Python set up step by step on a made-up computer, each model "
                        "tried and reported, a character made by one command",
    "test_frames": "pictures over a colour, and making them for the window",
    "test_settings": "settings: defaults, ranges, a broken file kept aside, safe saving",
    "test_frameloop": "a steady picture rate",
    "test_loader": "opening rigs on their own thread",
    "test_inputs": "the mouse and the pretend voice",
    "test_outputs": "the see-through window and Spout2: pictures, edges, one thread, plain words",
    "test_vowels": "vowels: hearing them in the voice, and the mouth taking their shape",
    "test_moods": "moods: offsets that fade in and out, reactions now and then",
    "test_hotkeys": "hotkeys: reading them, one per action, keys other programs have",
    "test_remote": "other programs: one command per line, this computer only, plain words",
    "test_microphone": "your microphone: how loud, which one, sensitivity, unplugged and back",
    "test_windows": "the control window, the output window and the whole program running",
    "test_launcher": "finding a Python that has what KaliburOfKuda needs",
    "test_clean_room": "the clean-room rules: only our own code, no other avatar engine's files or words",
}


RESULT = re.compile(r"\.\.\. (?:ok|FAIL|ERROR|skipped '[^']*'|expected failure|unexpected success)\s*$", re.MULTILINE)


def count_checks(out):
    """(how many checks a group holds, why each skipped one was skipped), from what the group printed.
    Python's own "Ran N tests" line counts the skipped checks in most versions and leaves them out in a few
    (seen with 3.12.1 on the owner's computer, 2026-12-03: 11 checks listed, one of them skipped, "Ran 10
    tests"). So the checks listed one by one are counted too: when they come to N plus the skipped ones, N
    left them out and they are added back. Every group is then counted the same way under every Python."""
    found = re.findall(r"Ran (\d+) tests?", out)
    ran = int(found[-1]) if found else 0
    skips = re.findall(r"\.\.\. skipped '([^']*)'", out)
    if skips and len(RESULT.findall(out)) == ran + len(skips):
        ran += len(skips)
    return ran, skips


def went_well(code, out):
    """True when a group ended well. Python says so with exit code 0. A few versions (seen with 3.12.1 on the
    owner's computer, 2026-12-04) end with code 5 and "NO TESTS RAN (skipped=N)" when every check in a group
    was skipped, because they leave skipped checks out of the count and then find none: that is a group that
    was skipped whole, not one that failed. Code 5 with nothing skipped (a group with no checks in it) and
    every other code are failures."""
    if code == 0:
        return True
    return code == 5 and re.search(r"NO TESTS RAN \(skipped=[1-9]\d*\)\s*$", out.strip()) is not None \
        and "FAILED" not in out


def main():
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    print(f"KaliburOfKuda self-check, using Python {sys.version.split()[0]} ({sys.executable})")
    print(f"{len(tests)} groups of checks. This takes a few minutes.\n")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    report = [f"KaliburOfKuda test report  {time.strftime('%Y-%m-%d %H:%M:%S')}",
              f"Python {sys.version}", f"Platform {sys.platform}", ""]
    failed = []
    total = 0
    skipped = {}                                    # why a check was skipped -> how many
    stand_in = False
    for path in tests:
        name = path.stem
        started = time.time()
        try:
            r = subprocess.run([sys.executable, str(path), "-v"], cwd=str(ROOT), env=env, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=600)
            out, code = (r.stdout or "") + (r.stderr or ""), r.returncode
        except subprocess.TimeoutExpired:
            out, code = "Stopped after 10 minutes without finishing.", -1
        count, skips = count_checks(out)
        total += count
        for why in skips:
            skipped[why] = skipped.get(why, 0) + 1
        ok = went_well(code, out)
        if not ok:
            failed.append(name)
        note = ""
        if name == "test_windows":
            stand_in = "real window toolkit" not in out
            note = "  (stand-in, no screen)" if stand_in else "  (real window toolkit)"
        print(f"  {'OK    ' if ok else 'FAILED'}  {ABOUT.get(name, name)}: {count} checks"
              + (f" ({len(skips)} skipped)" if skips else "") + f", {time.time() - started:.1f}s{note}")
        report += [f"===== {name}: {'OK' if ok else 'FAILED'} ({count} checks) =====", out.strip(), ""]
    try:
        (ROOT / "logs").mkdir(exist_ok=True)
        (ROOT / "logs" / "test_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
        saved = "The full report is in logs/test_report.txt."
    except OSError as e:
        saved = f"(Could not save the report: {e})"
    print()
    if failed:
        print(f"Something is not right: {len(failed)} group(s) failed ({', '.join(failed)}).")
        print(saved + " Send that file to whoever is helping you.")
        return 1
    done = total - sum(skipped.values())
    if skipped:
        print(f"Everything passed: {done} checks ran, and {sum(skipped.values())} were skipped because this computer "
              "cannot run them:")
        for why, n in sorted(skipped.items(), key=lambda item: -item[1]):
            print(f"  {n} x {why}")
        print("Skipped checks are not failures: they need something only some computers have.")
    else:
        print(f"Everything passed ({total} checks). KaliburOfKuda works on this computer.")
    if stand_in:
        print("Note: this computer has no screen or no window toolkit, so the windows were checked with a stand-in.")
    print(saved)
    return 0


if __name__ == "__main__":
    sys.exit(main())
