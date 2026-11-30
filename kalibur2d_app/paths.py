# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Where the program keeps its own things. Needs nothing but Python.

Everything stays inside the KaliburOfKuda folder (it is portable: copy the folder and it goes with it):
    data/settings.json   your settings
    data/python.txt      which Python to use (written by start_kalibur.py when it finds one)
    logs/kalibur.log     what happened, in plain words
    rigs/<name>/         a character's rig, as KaliburForge made it: never shared
    jobs/<name>/         KaliburForge's work on a character (its job sheet, drawings and steps): never shared
    models/              the models you downloaded for KaliburForge: never shared
    BaseArt/             your own drawings and sketches (if you keep them here): never shared
    default/<name>/      the one default character that comes with the program, opened when no rig is chosen yet
Your rigs can be anywhere; the program only reads the folder you choose and never copies or changes it.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Places:
    def __init__(self, home=None):
        self.root = ROOT
        self.home = Path(home).resolve() if home else ROOT
        self.data = self.home / "data"
        self.logs = self.home / "logs"
        self.settings = self.data / "settings.json"
        self.python = self.data / "python.txt"
        self.rigs = self.home / "rigs"                     # characters' rigs
        self.jobs = self.home / "jobs"                     # KaliburForge's work on each character
        self.models = self.home / "models"                 # the models you downloaded for KaliburForge
        self.art = self.home / "BaseArt"                   # your own drawings and sketches, if you keep them here
        self.default = self.root / "default"               # the default character that comes with the program
        self.forge_settings = self.data / "forge.json"
        self.forge_log = self.logs / "forge.log"
        self.log = self.logs / "kalibur.log"
        self.startup_errors = self.logs / "startup_error.log"
