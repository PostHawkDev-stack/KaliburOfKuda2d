# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The maker's tools (tools/set_up_maker.py, check_maker.py, make_character.py, make_test_rig.py). Nothing is
downloaded and no model is started: the set-up is run against a made-up computer. The checks that draw need
numpy and OpenCV."""
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

sys.path.insert(0, str(support.ROOT / "tools"))
import set_up_maker  # noqa: E402


class Computer:
    """A made-up computer: which Pythons it has, and everything that was run on it."""

    def __init__(self, pythons, fail=None):
        self.pythons = {str(k): v for k, v in pythons.items()}      # path -> "3.12"
        self.ran = []
        self.fail = fail                    # a word: commands holding it end badly

    def run(self, command, **kw):
        command = [str(c) for c in command]
        if command[:2] == ["py", "-0p"]:
            listing = "".join(f" -V:{v}          {p}\n" for p, v in self.pythons.items())
            return subprocess.CompletedProcess(command, 0, listing, "")
        if len(command) > 2 and command[1] == "-c" and "sys.argv[1:]" in command[2]:    # the launcher's question
            version = self.pythons.get(command[0])
            return subprocess.CompletedProcess(command, 0 if version else 1, f"{version}|\n" if version else "", "")
        self.ran.append(command)
        if self.fail and any(self.fail in part for part in command):
            return subprocess.CompletedProcess(command, 1, "", "")
        if command[1:3] == ["-m", "venv"]:
            python = Path(command[3]) / "Scripts" / "python.exe"
            python.parent.mkdir(parents=True, exist_ok=True)
            python.write_bytes(b"")
        return subprocess.CompletedProcess(command, 0, "", "")


class SettingUp(unittest.TestCase):
    def setUp(self):
        top = Path(tempfile.mkdtemp())
        self.home = top / "KaliburOfKuda2d"
        self.home.mkdir()
        self.said = []
        self.py312 = top / "PostHawk" / "ai_python" / "Scripts" / "python.exe"     # a Python beside the folder
        self.py312.parent.mkdir(parents=True)
        self.py312.write_bytes(b"")

    def set_up(self, pc, **more):
        more.setdefault("yes", True)
        return set_up_maker.SetUp(self.home, run=pc.run, out=self.said.append, current="C:\\Python315\\python.exe",
                                  version=(3, 15), windows=True, **more)

    def test_a_python_is_found_and_each_step_is_run_and_said(self):
        pc = Computer({self.py312: "3.12"})
        self.assertEqual(self.set_up(pc).go(), 0)
        maker = str(self.home / "python" / "maker" / "Scripts" / "python.exe")
        self.assertEqual(pc.ran[0], [str(self.py312), "-m", "venv", str(self.home / "python" / "maker")])
        torch = pc.ran[2]
        self.assertEqual(torch[:6], [maker, "-m", "pip", "install", "torch<2.15", "torchvision"])
        self.assertEqual(torch[-2:], ["--index-url", "https://download.pytorch.org/whl/cu126"])
        self.assertEqual(pc.ran[3][:4], [maker, "-m", "pip", "install"])
        self.assertLessEqual({"diffusers", "transformers", "accelerate", "safetensors"}, set(pc.ran[3]))
        brain, cutout = pc.ran[4], pc.ran[5]
        self.assertEqual(brain[3:5], ["cagliostrolab/animagine-xl-4.0", str(self.home / "models" / "brain" / "config")])
        self.assertNotIn("*.safetensors", brain, "only small settings files are fetched, never a model")
        self.assertEqual(cutout[3:5], ["facebook/sam2.1-hiera-large", str(self.home / "models" / "cutout")])
        said = "\n".join(self.said)
        self.assertIn(f"Building it from {self.py312}.", said)
        self.assertIn("The maker's Python is set up.", said)
        log = (self.home / "logs" / "setup_maker.log").read_text(encoding="utf-8")
        self.assertIn("pip install torch<2.15 torchvision", log)

    def test_nothing_is_downloaded_unless_it_is_agreed_to(self):
        pc = Computer({self.py312: "3.12"})
        asked = []
        result = self.set_up(pc, yes=False, ask=lambda question: asked.append(question) or "n").go()
        self.assertEqual(result, 1)
        self.assertEqual(len(pc.ran), 1, "only the empty Python of its own was made")
        self.assertIn("several GB", asked[0])
        self.assertIn("Nothing was downloaded.", self.said)

    def test_the_build_with_no_card_support_and_one_already_there(self):
        pc = Computer({self.py312: "3.12"})
        maker = self.home / "python" / "maker" / "Scripts" / "python.exe"
        maker.parent.mkdir(parents=True)
        maker.write_bytes(b"")
        self.assertEqual(self.set_up(pc, processor=True).go(), 0)
        self.assertNotIn("venv", [part for command in pc.ran for part in command], "it is not made twice")
        self.assertNotIn("--index-url", pc.ran[1])
        self.assertIn("python/maker is already there: only what is missing is added.", self.said)

    def test_no_python_to_build_from_or_a_failed_download_is_said_plainly(self):
        self.assertEqual(self.set_up(Computer({})).go(), 1)
        self.assertIn("No Python 3.10 to 3.14 was found", "\n".join(self.said))
        self.said.clear()
        pc = Computer({self.py312: "3.12"}, fail="torch<2.15")
        self.assertEqual(self.set_up(pc).go(), 1)
        self.assertIn("Installing PyTorch did not finish (exit code 1)", "\n".join(self.said))
        self.assertEqual(len(pc.ran), 3, "and it stopped there")

    def test_the_python_liked_best_is_chosen(self):
        other = self.home / "Python311" / "python.exe"
        other.parent.mkdir()
        other.write_bytes(b"")
        (self.home / "data").mkdir()
        (self.home / "data" / "python.txt").write_text(str(other) + "\n", encoding="utf-8")   # the one remembered
        pc = Computer({other: "3.11", self.py312: "3.12"})
        self.assertEqual(self.set_up(pc).base_python(), str(self.py312))
        here = set_up_maker.SetUp(self.home, run=pc.run, current=str(other), version=(3, 13), windows=True)
        self.assertEqual(here.base_python(), str(self.py312), "3.12 is liked better than the 3.13 running this")


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Tools(unittest.TestCase):
    def run_tool(self, tool, argv):
        out = io.StringIO()
        with redirect_stdout(out):
            result = tool.main(argv)
        return result, out.getvalue()

    def test_the_check_says_what_is_here_and_tries_what_it_can(self):
        import check_maker
        home = Path(tempfile.mkdtemp())
        result, said = self.run_tool(check_maker, ["--home", str(home), "--look"])
        self.assertEqual(result, 0)
        self.assertIn("WHAT IS HERE", said)
        self.assertNotIn("THE SECRETARY", said, "--look starts nothing")
        result, said = self.run_tool(check_maker, ["--home", str(home)])
        self.assertEqual(result, 1)
        report = (home / "logs" / "maker_check.txt").read_text(encoding="utf-8")
        self.assertIn("THE DRAWING MODEL\n  It did not work: There is no drawing model in models/brain.", report)
        self.assertIn("A RIG FROM THE TEST CRITTER (our own ways)", report)
        self.assertIn("6 steps did not work.", report)
        self.assertEqual(len(list((home / "logs" / "maker_check").glob("*/rig/rig.json"))), 1,
                         "the plain way still made a rig")

    def test_a_character_is_made_from_a_finished_drawing_by_one_command(self):
        import make_character
        import make_test_rig
        from kalibur2d import rig as rigs
        from kalibur2d.imaging import imwrite
        from support import critter
        home = Path(tempfile.mkdtemp())
        picture = home / "her.png"
        imwrite(picture, critter.picture())
        result, said = self.run_tool(make_character, [str(picture), "--name", "By command", "--made-with",
                                                      "Grok by xAI", "--plain", "--home", str(home)])
        self.assertEqual(result, 0, said)
        made = home / "rigs" / "By command"
        self.assertEqual(rigs.read(made).name, "By command")
        self.assertIn("AI-generated character art.\nConcept art made with Grok by xAI.",
                      (made / "CREDITS.txt").read_text(encoding="utf-8"))
        result, said = self.run_tool(make_character, [str(home / "nothing.png"), "--name", "X", "--home", str(home)])
        self.assertEqual(result, 1)
        self.assertEqual(self.run_tool(make_test_rig, ["--home", str(home)])[0], 0)
        self.assertEqual(self.run_tool(make_test_rig, ["--home", str(home)])[0], 0)
        # she is made the default character under another name; her own copy stays; her credit goes with her
        import make_default
        result, said = self.run_tool(make_default, ["By command", "--name", "Critter", "--home", str(home)])
        self.assertEqual(result, 0, said)
        shared = home / "default" / "Critter"
        self.assertEqual({p.name for p in shared.iterdir()}, {"rig.json", "sheet.png", "preview.png", "CREDITS.txt"})
        self.assertEqual(rigs.read(shared).name, "Critter")
        credits = (shared / "CREDITS.txt").read_text(encoding="utf-8")
        self.assertTrue(credits.startswith("Critter: a character for KaliburOfKuda 2D"))
        self.assertIn("AI-generated character art.\nConcept art made with Grok by xAI.", credits)
        self.assertNotIn(str(home), (shared / "rig.json").read_text(encoding="utf-8") + credits, "no private path")
        self.assertEqual(rigs.read(made).name, "By command", "her own copy is as it was")
        self.assertEqual((shared / "sheet.png").read_bytes(), (made / "sheet.png").read_bytes())
        from kaliburforge import jobs
        old = ("Made into a character by KaliburForge 0.1.0a9, using the secretary S; the drawing model " +
               jobs.NOT_NAMED + "; the cut-out model in models/cutout; repainting by a-model.")
        self.assertEqual(jobs.named_again(["AI-generated character art.", old]),
                         ["AI-generated character art.", old.replace(jobs.NOT_NAMED, "a-model")])
        self.assertEqual(jobs.named_again([old.replace("; repainting by a-model", "")]),
                         [old.replace("; repainting by a-model", "")], "nothing to go by: left as it was")
        named = [old.replace(jobs.NOT_NAMED, "a-model")]
        self.assertEqual(jobs.named_again(named), named, "already named: not touched")
        # chosen from the list instead, by number: the one before is moved to rigs, and there is still only one
        answers = iter(["1", "", "yes"])
        out = io.StringIO()
        with redirect_stdout(out):
            result = make_default.main(["--home", str(home)], ask=lambda words: next(answers))
        self.assertEqual(result, 0, out.getvalue())
        self.assertEqual([p.name for p in (home / "default").iterdir()], ["By command"])
        self.assertTrue(any(p.name.startswith("Critter (default before ") for p in (home / "rigs").iterdir()))
        # a character with no credits is not shared, and saying no changes nothing
        bare = home / "rigs" / "Bare"
        shutil.copytree(made, bare)
        rig = rigs.read(bare)
        rig.credits = []
        rigs.write(rig, bare)
        result, said = self.run_tool(make_default, ["Bare", "--home", str(home)])
        self.assertEqual(result, 1)
        self.assertIn("She has no credits", said)
        self.assertEqual([p.name for p in (home / "default").iterdir()], ["By command"])
        kept = sorted(p.name for p in (home / "rigs").iterdir() if p.name.startswith("test-critter"))
        self.assertEqual(len(kept), 2, "the one made before is set aside, not deleted")


if __name__ == "__main__":
    unittest.main(verbosity=2)
