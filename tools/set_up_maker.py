# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Sets up the maker's Python: a Python of its own inside this folder (python/maker) with what the drawing
model and the cut-out model need, and the two models' small settings files. Needs nothing but Python.

    python tools/set_up_maker.py [--yes] [--processor] [--home FOLDER] [--brain-repo NAME]

What it does, asking before each download unless --yes is given:
1. finds a Python 3.10 to 3.14 to build from (3.12 is liked best; PyTorch has no builds for the newest ones);
2. makes python/maker from it (a "virtual environment": nothing else on the computer is changed);
3. installs PyTorch into it, from PyTorch's own site, in the build for NVIDIA cards that still runs on the
   GTX 10 and Quadro P lines (called "cu126"; --processor installs the build with no card support instead);
4. installs the model libraries from the Python Package Index: diffusers, transformers, accelerate,
   safetensors, huggingface_hub, Pillow, numpy;
5. fetches the drawing model's small settings files (a few MB of .json and .txt, no model) from its page on
   Hugging Face into models/brain/config, and the cut-out model's into models/cutout.

Several GB are downloaded in all (PyTorch is the most of it), and take about 6 GB on the disk. Everything it
runs is printed and written to logs/setup_maker.log.
THIRD_PARTY.md says whose each of these is and under what licence.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PYTHONS = ((3, 12), (3, 13), (3, 11), (3, 14), (3, 10))     # in the order they are liked
TORCH = ["torch<2.15", "torchvision"]
TORCH_SITE = "https://download.pytorch.org/whl/cu126"
LIBRARIES = ["diffusers", "transformers", "accelerate", "safetensors", "huggingface_hub", "pillow", "numpy"]
BRAIN_REPO = "cagliostrolab/animagine-xl-4.0"
CUTOUT_REPO = "facebook/sam2.1-hiera-large"
FETCH = ("import sys\nfrom huggingface_hub import snapshot_download\n"
         "snapshot_download(repo_id=sys.argv[1], local_dir=sys.argv[2], allow_patterns=sys.argv[3:])\n")


class SetUp:
    def __init__(self, home, run=subprocess.run, ask=input, out=print, yes=False, processor=False,
                 brain_repo=BRAIN_REPO, current=sys.executable, version=sys.version_info[:2], windows=os.name == "nt"):
        self.home = Path(home)
        self.run, self.ask, self.out, self.yes, self.processor = run, ask, out, yes, processor
        self.brain_repo, self.current, self.version, self.windows = brain_repo, current, tuple(version), windows
        self.venv = self.home / "python" / "maker"
        self.log = self.home / "logs" / "setup_maker.log"

    @property
    def python(self):
        return self.venv / ("Scripts/python.exe" if self.windows else "bin/python")

    def say(self, words):
        self.out(words)
        try:
            self.log.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log, "a", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S  ") + words + "\n")
        except OSError:
            pass

    def agreed(self, question):
        if self.yes:
            return True
        return str(self.ask(question + " [y/n] ")).strip().lower().startswith("y")

    def do(self, command, what):
        self.say("  > " + " ".join(str(c) for c in command))
        try:
            done = self.run([str(c) for c in command])
        except OSError as e:
            self.say(f"That could not be run ({e}).")
            return False
        if done.returncode != 0:
            self.say(f"{what} did not finish (exit code {done.returncode}). What it printed above says why; the "
                     "usual reasons are no internet, or no room left on the disk.")
            return False
        return True

    def base_python(self):
        """A Python to build from: the best of the Pythons KaliburOfKuda's launcher knows of (this one, the one
        in data/python.txt, one inside or beside this folder, and those the Windows "py" launcher lists)."""
        import start_kalibur as launcher
        found = {}
        if self.version in PYTHONS:
            found[self.version] = self.current
        for candidate in launcher.candidates(self.home, self.current, self.run, self.windows):
            if candidate.path == self.current or not os.path.isfile(candidate.path):
                continue
            version, _ = launcher.probe(candidate.path, (), self.run)
            if version in PYTHONS:
                found.setdefault(version, candidate.path)
        for wanted in PYTHONS:
            if wanted in found:
                return found[wanted]
        return None

    def go(self):
        self.say("Setting up the maker's Python (python/maker).")
        if not self.python.is_file():
            base = self.base_python()
            if base is None:
                self.say("No Python 3.10 to 3.14 was found to build from (this one is "
                         f"{self.version[0]}.{self.version[1]}, and PyTorch has no build for it). Install Python "
                         "3.12 from https://www.python.org/downloads/ and run this again.")
                return 1
            self.say(f"Building it from {base}.")
            if not self.do([base, "-m", "venv", self.venv], "Making python/maker"):
                return 1
        else:
            self.say("python/maker is already there: only what is missing is added.")
        if not self.agreed("Download and install PyTorch and the model libraries (several GB, about 6 GB on the disk)?"):
            self.say("Nothing was downloaded.")
            return 1
        self.do([self.python, "-m", "pip", "install", "--upgrade", "pip"], "Bringing pip up to date")
        torch = [self.python, "-m", "pip", "install", *TORCH]
        if not self.processor:
            torch += ["--index-url", TORCH_SITE]
        if not self.do(torch, "Installing PyTorch"):
            return 1
        if not self.do([self.python, "-m", "pip", "install", *LIBRARIES], "Installing the model libraries"):
            return 1
        ok = True
        if self.agreed("Fetch the two models' small settings files from Hugging Face (a few MB)?"):
            ok = self.do([self.python, "-c", FETCH, self.brain_repo, self.home / "models" / "brain" / "config",
                          "*.json", "*.txt", "**/*.json", "**/*.txt"], "Fetching the drawing model's settings files")
            self.do([self.python, "-c", FETCH, CUTOUT_REPO, self.home / "models" / "cutout",
                     "preprocessor_config.json", "processor_config.json"], "Fetching the cut-out model's settings file")
        self.say("The maker's Python is set up." if ok else
                 "The maker's Python is set up, but the drawing model's settings files could not be fetched: run "
                 "this again when the internet is there.")
        self.say("Next: \"Check the maker.bat\" tries each model once and says how it went.")
        return 0 if ok else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    home = argv[argv.index("--home") + 1] if "--home" in argv else ROOT
    repo = argv[argv.index("--brain-repo") + 1] if "--brain-repo" in argv else BRAIN_REPO
    return SetUp(home, yes="--yes" in argv, processor="--processor" in argv, brain_repo=repo).go()


if __name__ == "__main__":
    sys.exit(main())
