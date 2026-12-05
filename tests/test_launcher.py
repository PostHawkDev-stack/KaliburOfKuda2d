# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Finding a Python that has what KaliburOfKuda needs (start_kalibur.py), with pretend Pythons.
Needs nothing but Python."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402
import start_kalibur as L  # noqa: E402


class Done:
    def __init__(self, stdout="", returncode=0):
        self.stdout, self.returncode = stdout, returncode


class PretendComputer:
    """Pretend Pythons: path -> (version, modules it lacks). Records what was run and started."""

    def __init__(self, pythons, py_list=()):
        self.pythons = pythons
        self.py_list = py_list
        self.ran = []
        self.spawned = []

    def listed(self, run=None, windows=True):
        """What "py -0p" would list (its reading is checked on its own, with Windows paths)."""
        return [path for _, path in self.py_list] if windows else []

    def run(self, cmd, **kw):
        if len(cmd) > 2 and cmd[1] == "-c":
            if cmd[0] not in self.pythons:
                raise FileNotFoundError(cmd[0])
            version, lacks = self.pythons[cmd[0]]
            missing = [m for m in cmd[3:] if m in lacks]
            return Done(f"{version}|{','.join(missing)}\n")
        self.ran.append((cmd, kw.get("cwd")))
        return Done(returncode=0)

    def spawn(self, cmd, **kw):
        self.spawned.append((cmd, kw.get("cwd")))


class Launcher(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.bin = Path(tempfile.mkdtemp())

    def computer(self, pythons, py_list=()):
        pc = PretendComputer(pythons, py_list)
        patcher = mock.patch.object(L, "py_launcher_list", pc.listed)
        patcher.start()
        self.addCleanup(patcher.stop)
        return pc

    def python(self, name):
        path = self.bin / name
        path.write_text("pretend")
        return str(path)

    def test_the_py_launcher_list_is_read_old_and_new(self):
        text = (" -V:3.15 *        C:\\Users\\you\\AppData\\Local\\Programs\\Python\\Python315\\python.exe\n"
                " -V:3.12          C:\\Program Files\\Python312\\python.exe\n"
                " -3.11-64         C:\\Python311\\python.exe\n"
                "Installed Pythons found by py Launcher for Windows\n")
        self.assertEqual(L.parse_py_list(text), ["C:\\Users\\you\\AppData\\Local\\Programs\\Python\\Python315\\python.exe",
                                                 "C:\\Program Files\\Python312\\python.exe", "C:\\Python311\\python.exe"])

    def test_the_first_python_with_everything_is_chosen_and_remembered(self):
        new, old, good = self.python("py315"), self.python("py310"), self.python("py312")
        pc = self.computer({new: ("3.15", {"numpy", "cv2"}), old: ("3.10", set()), good: ("3.12", set())},
                             py_list=[(15, new), (10, old), (12, good)])
        here = lambda modules: ((3, 15), ["numpy", "cv2"])                  # noqa: E731
        code = L.main([], root=self.root, current=new, run=pc.run, spawn=pc.spawn, here=here, windows=True)
        self.assertEqual(code, 0)
        self.assertEqual(pc.spawned, [([good, "-m", "kalibur2d_app"], str(self.root))])
        self.assertEqual(L.remembered(self.root), good, "kept in data/python.txt for next time")

    def test_the_one_in_python_txt_is_used_first_and_quotes_or_a_bom_do_not_matter(self):
        named, other = self.python("named"), self.python("other")
        (self.root / "data").mkdir()
        (self.root / "data" / "python.txt").write_bytes(b"\xef\xbb\xbf\"" + named.encode() + b"\"\r\n")
        pc = self.computer({named: ("3.12", set()), other: ("3.13", set())}, py_list=[(13, other)])
        chosen, _ = L.find(self.root, ("numpy",), current="nothing-here", run=pc.run, windows=True)
        self.assertEqual(chosen.path, named)

    def test_a_python_that_also_has_soundcard_is_chosen_first_but_it_is_not_needed(self):
        plain, full = self.python("plain"), self.python("full")
        pc = self.computer({plain: ("3.13", {"soundcard"}), full: ("3.12", set())}, py_list=[(13, plain), (12, full)])
        chosen, _ = L.find(self.root, ("numpy",), current="nothing-here", run=pc.run, windows=True,
                           wanted=L.WANTED)
        self.assertEqual(chosen.path, full, "the one with the microphone package")
        pc = self.computer({plain: ("3.13", {"soundcard"})}, py_list=[(13, plain)])
        chosen, _ = L.find(self.root, ("numpy",), current="nothing-here", run=pc.run, windows=True,
                           wanted=L.WANTED)
        self.assertEqual((chosen.path, chosen.lacks), (plain, ["soundcard"]), "without it, it still starts")
        (self.root / "data").mkdir()
        (self.root / "data" / "python.txt").write_text(plain)
        pc = self.computer({plain: ("3.13", {"soundcard"}), full: ("3.12", set())}, py_list=[(12, full)])
        chosen, _ = L.find(self.root, ("numpy",), current="nothing-here", run=pc.run, windows=True,
                           wanted=L.WANTED)
        self.assertEqual(chosen.path, plain, "the one you named in data\\python.txt is kept")

    def test_posthawks_ai_python_next_to_the_folder_is_found(self):
        desktop = Path(tempfile.mkdtemp())                  # a desktop with both folders on it
        root = desktop / "KaliburOfKudAv3"
        root.mkdir()
        ai = desktop / "PostHawk" / "ai_python" / "Scripts" / "python.exe"
        ai.parent.mkdir(parents=True)
        ai.write_text("")
        old = self.python("py315")
        pc = self.computer({str(ai): ("3.12", set()), old: ("3.15", {"numpy", "cv2"})}, py_list=[(15, old)])
        chosen, _ = L.find(root, ("numpy", "cv2"), current="nothing-here", run=pc.run, windows=True,
                           wanted=L.WANTED)
        self.assertEqual(chosen.path, str(ai))
        self.assertIn("PostHawk's AI Python", chosen.where)

    def test_checks_and_tools_run_and_wait_with_the_python_found_and_the_forge_opens_like_the_program(self):
        good = self.python("good")
        pc = self.computer({good: ("3.12", set())}, py_list=[(12, good)])
        none = lambda modules: ((3, 15), list(modules))                     # noqa: E731
        L.main(["--tests"], root=self.root, current="x", run=pc.run, spawn=pc.spawn, here=none, windows=True)
        L.main(["--check", "--rig", "R"], root=self.root, current="x", run=pc.run, spawn=pc.spawn, here=none,
               windows=True)
        L.main(["--test-rig"], root=self.root, current="x", run=pc.run, spawn=pc.spawn, here=none, windows=True)
        L.main(["--character", "P.png", "--name", "N"], root=self.root, current="x", run=pc.run, spawn=pc.spawn,
               here=none, windows=True)
        L.main(["--maker-check"], root=self.root, current="x", run=pc.run, spawn=pc.spawn, here=none, windows=True)
        self.assertEqual([c[0][1:] for c in pc.ran],
                         [["run_tests.py"], ["-m", "kalibur2d_app", "--check", "--rig", "R"],
                          [str(Path("tools") / "make_test_rig.py")],
                          [str(Path("tools") / "make_character.py"), "P.png", "--name", "N"],
                          [str(Path("tools") / "check_maker.py")]])
        self.assertEqual(pc.spawned, [])
        L.main(["--forge"], root=self.root, current="x", run=pc.run, spawn=pc.spawn, here=none, windows=True)
        self.assertEqual([c[0][1:] for c in pc.spawned], [["-m", "kaliburforge_app"]])

    def test_when_no_python_has_everything_it_says_what_each_one_lacks(self):
        new, old = self.python("py315"), self.python("py310")
        pc = self.computer({new: ("3.15", {"numpy", "cv2"}), old: ("3.10", set())},
                             py_list=[(15, new), (10, old)])
        told = []
        code = L.main([], root=self.root, current=new, run=pc.run, spawn=pc.spawn, windows=True,
                      here=lambda modules: ((3, 15), [m for m in modules if m != "tkinter"]),
                      say=lambda root, title, text: told.append((title, text)))
        self.assertEqual(code, 1)
        title, text = told[0]
        self.assertIn("cannot start yet", title)
        self.assertIn("no numpy, no OpenCV", text)
        self.assertIn("too old", text)
        self.assertIn("pip install numpy opencv-python-headless", text)
        self.assertIn("data\\python.txt", text)
        self.assertEqual(pc.spawned, [])

    def test_tests_still_run_without_numpy_and_say_what_will_be_skipped(self):
        pc = self.computer({})
        code = L.main(["--tests"], root=self.root, current="this", run=pc.run, spawn=pc.spawn, windows=False,
                      here=lambda modules: ((3, 12), list(modules)))
        self.assertEqual(code, 0)
        self.assertEqual(pc.ran[0][0], ["this", "run_tests.py"])

    def test_every_group_that_draws_is_skipped_whole_on_a_python_that_cannot_draw(self):
        """2026-12-03: on a Python with no numpy one group failed where it should have said it was skipped (a
        set of checks in tests/test_forge.py drew its test picture before asking). Each group that draws is run
        here with numpy and OpenCV hidden from it: it must end well, having said what it skipped. Ending
        well is judged as run_tests.py judges it (see the check on that below)."""
        hidden = ("import sys, runpy\nfor name in ('numpy', 'cv2', 'PIL'):\n    sys.modules[name] = None\n"
                  "sys.argv = [sys.argv[1]]\nsys.path.insert(0, sys.argv[0].rpartition('tests')[0] + 'tests')\nrunpy.run_path(sys.argv[0], run_name='__main__')\n")
        import run_tests
        groups = [p for p in sorted((support.ROOT / "tests").glob("test_*.py"))
                  if p.name != Path(__file__).name and "skipUnless(support.DRAWS" in p.read_text(encoding="utf-8")]
        self.assertGreaterEqual(len(groups), 3)
        for group in groups:
            done = subprocess.run([sys.executable, "-c", hidden, str(group)], capture_output=True, text=True,
                                  timeout=180, env=dict(os.environ, KALIBUR_STAND_IN="1"))
            said = done.stdout + done.stderr
            self.assertTrue(run_tests.went_well(done.returncode, said),
                            f"{group.name} without numpy ended with code {done.returncode}:\n{said[-1500:]}")
            self.assertIn("skipped", said, group.name)

    def test_a_real_look_at_this_python(self):
        version, missing = L.probe(sys.executable, ("json", "surely_no_such_module_here"))
        self.assertEqual(version, tuple(sys.version_info[:2]))
        self.assertEqual(missing, ["surely_no_such_module_here"])
        self.assertEqual(L.probe(os.path.join(tempfile.mkdtemp(), "nothing.exe"), ("json",)), (None, None))
        self.assertEqual(L.look_here(("json", "surely_no_such_module_here"))[1], ["surely_no_such_module_here"])

    def test_the_launcher_itself_needs_nothing_but_python(self):
        code = ("import sys; sys.modules['numpy'] = None; sys.modules['cv2'] = None; sys.modules['tkinter'] = None\n"
                f"sys.path.insert(0, {str(support.ROOT)!r})\nimport start_kalibur\nprint('ok')")
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.stdout.strip(), "ok", done.stderr)


class Counting(unittest.TestCase):
    def test_checks_are_counted_the_same_whether_or_not_python_counts_the_skipped_ones(self):
        """2026-12-03, the owner's computer: 202 checks were there and the summary said 199 ran and 2 were
        skipped. Its Python (3.12.1) leaves skipped checks out of "Ran N tests"; others count them in."""
        import run_tests
        listed = ("test_a (x.A.test_a) ... ok\n"
                  "test_b (x.A.test_b)\nWhat it is about, on a line of its own. ... ok\n"
                  "test_c (x.A.test_c) ... skipped 'this is about other systems'\n"
                  "\n" + "-" * 70 + "\n")
        left_out = listed + "Ran 2 tests in 0.1s\n\nOK (skipped=1)\n"
        counted_in = listed + "Ran 3 tests in 0.1s\n\nOK (skipped=1)\n"
        for said in (left_out, counted_in):
            self.assertEqual(run_tests.count_checks(said), (3, ["this is about other systems"]))
        self.assertEqual(run_tests.count_checks("test_a (x.A.test_a) ... ok\nRan 1 test in 0.1s\n\nOK\n"), (1, []))
        self.assertEqual(run_tests.count_checks("Stopped after 10 minutes without finishing."), (0, []))
        cut = "test_a (x.A.test_a) ... Exception in thread T:\nok\nRan 4 tests in 0.1s\n"
        self.assertEqual(run_tests.count_checks(cut), (4, []), "a broken-up list never lowers Python's own count")

    def test_a_group_skipped_whole_is_not_called_a_failure(self):
        """2026-12-04, the owner's computer: with numpy hidden, a group whose every check was skipped ended
        with code 5 and "NO TESTS RAN (skipped=7)" under Python 3.12.1, and would have been called FAILED."""
        import run_tests
        whole = ("test_a (x.A.test_a) ... skipped 'numpy and OpenCV are not installed in this Python'\n\n"
                 + "-" * 70 + "\nRan 0 tests in 0.000s\n\nNO TESTS RAN (skipped=1)\n")
        self.assertTrue(run_tests.went_well(0, "Ran 3 tests in 0.1s\n\nOK\n"))
        self.assertTrue(run_tests.went_well(5, whole))
        self.assertEqual(run_tests.count_checks(whole)[0], 1)
        self.assertFalse(run_tests.went_well(5, "Ran 0 tests in 0.000s\n\nNO TESTS RAN\n"), "an empty group")
        self.assertFalse(run_tests.went_well(5, "Ran 0 tests in 0.000s\n\nNO TESTS RAN (skipped=0)\n"))
        self.assertFalse(run_tests.went_well(1, whole), "any other code is a failure")
        self.assertFalse(run_tests.went_well(1, "Ran 3 tests in 0.1s\n\nFAILED (failures=1)\n"))
        self.assertFalse(run_tests.went_well(-1, "Stopped after 10 minutes without finishing."))


if __name__ == "__main__":
    unittest.main()
