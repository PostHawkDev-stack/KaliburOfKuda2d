# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""What the maker needs, where it is on this computer, and whether it is all there, in plain words. Needs nothing
but Python.

KaliburForge ships no model and no model library. Each is something you download yourself:

    llama-server            the program that runs the secretary (part of llama.cpp)        its file is chosen once
    models/secretary/       the secretary: a .gguf model and its vision file (mmproj-...)
    models/brain/           the drawing model: one .safetensors file
    models/brain/config/    its small settings files (fetched by "Set up the maker.bat")
    models/sketch/          the sketch model: config.json and its .safetensors
    models/cutout/          the cut-out model: config.json and model.safetensors
    python/maker/           the maker's Python, with PyTorch and friends ("Set up the maker.bat" makes it)

Nothing here is needed to make a rig from a finished drawing: every model step has a plain way behind it.
The settings are kept in data/forge.json; a path left empty means "look in the usual place".
"""
import json
import os
import shutil
from pathlib import Path

from . import cards as card_list

DEFAULTS = {
    "llama_server": "",         # llama-server's program file
    "maker_python": "",         # the maker's Python (empty: python/maker inside the folder)
    "models": "",               # the models folder (empty: models inside the folder)
    "card_secretary": "auto",   # a card's number, "auto", or "none" (the processor)
    "card_brain": "auto",
    "card_finish": "auto",
    "use_secretary": True,
    "use_brain": True,
    "use_finish": True,         # the cut-out model, and the drawing model's repainting of what hair hides
    "width": 832, "height": 1216, "steps": 28, "guide": 5.0,
    "sketch_hold": 0.6,         # how tightly a drawing is held to the sketch (0 not at all, 1 line for line)
    "sketch_until": 0.6,        # the share of the drawing's steps the sketch is held for; after it she is drawn freely
    "style": "anime coloring, bold lineart, thick outlines, vibrant colors, cel shading",
}


class Settings:
    """data/forge.json, with a default for everything. A file that cannot be read is set aside, not lost."""

    def __init__(self, path, save=True):
        self.path, self._save = Path(path), save
        self.values = dict(DEFAULTS)
        if self.path.is_file():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                for key, default in DEFAULTS.items():
                    if key in data and isinstance(data[key], type(default)) or (
                            key in data and isinstance(default, float) and isinstance(data[key], (int, float))):
                        self.values[key] = data[key]
            except (OSError, json.JSONDecodeError):
                try:
                    self.path.replace(self.path.with_name("forge.broken.json"))
                except OSError:
                    pass

    def get(self, key):
        return self.values[key]

    def set(self, key, value):
        if key not in DEFAULTS:
            raise KeyError(key)
        self.values[key] = value
        if self._save:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            part = self.path.with_name(self.path.name + ".part")
            part.write_text(json.dumps(self.values, indent=1) + "\n", encoding="utf-8")
            part.replace(self.path)
        return value


class Found:
    """Where everything is (None for what is not there)."""

    def __init__(self, places, settings):
        s = settings
        self.models = Path(s.get("models")) if s.get("models") else places.models
        self.llama = self._llama(places, s.get("llama_server"))
        self.python = self._python(places, s.get("maker_python"))
        sec = self.models / "secretary"
        ggufs = sorted(sec.glob("*.gguf")) if sec.is_dir() else []
        models = [p for p in ggufs if not p.name.lower().startswith("mmproj")]
        visions = [p for p in ggufs if p.name.lower().startswith("mmproj")]
        self.secretary = (sorted(models, key=lambda p: ("q4_k_m" not in p.name.lower(), p.name)) or [None])[0]
        self.vision = (sorted(visions, key=lambda p: ("f16" not in p.name.lower(), p.name)) or [None])[0]
        brain = self.models / "brain"
        files = sorted(brain.glob("*.safetensors")) if brain.is_dir() else []
        self.brain = (sorted(files, key=lambda p: ("opt" not in p.name.lower(), p.name)) or [None])[0]
        self.brain_config = brain / "config" if (brain / "config" / "model_index.json").is_file() else None
        self.sketch = self._folder(self.models / "sketch", "diffusion_pytorch_model.safetensors")
        self.cutout = self._folder(self.models / "cutout", "model.safetensors")

    @staticmethod
    def _folder(folder, weights):
        return folder if (folder / "config.json").is_file() and (folder / weights).is_file() else None

    @staticmethod
    def _llama(places, chosen):
        names = ("llama-server.exe", "llama-server")
        if chosen:
            chosen = Path(chosen)
            if chosen.is_dir():
                for name in names:
                    if (chosen / name).is_file():
                        return chosen / name
            return chosen if chosen.is_file() else None
        for folder in (places.home / "llama", places.home / "tools" / "llama"):
            for name in names:
                if (folder / name).is_file():
                    return folder / name
        on_path = shutil.which("llama-server")
        return Path(on_path) if on_path else None

    @staticmethod
    def _python(places, chosen):
        if chosen:
            return Path(chosen) if Path(chosen).is_file() else None
        for path in (places.home / "python" / "maker" / "Scripts" / "python.exe",
                     places.home / "python" / "maker" / "bin" / "python"):
            if path.is_file():
                return path
        return None


def card_for(settings, which, cards):
    """The card's number for "secretary", "brain" or "finish" (None: the processor)."""
    chosen = str(settings.get(f"card_{which}")).strip().lower()
    if chosen == "none":
        return None
    if chosen.isdigit() and any(c.number == int(chosen) for c in cards):
        return int(chosen)
    return card_list.pick(cards)[which]


def report(places, settings, cards=None, problem=""):
    """[(ok, words)]: everything the maker uses and whether it is there. ok None: not needed, said for interest."""
    found = Found(places, settings)
    lines = []

    def line(ok, words):
        lines.append((ok, words))

    def size(path):
        return f"{os.path.getsize(path) / 2 ** 30:.1f} GB"

    if cards is None:
        cards, problem = card_list.look()
    if cards:
        for card in cards:
            line(True, card.describe().capitalize())
        picks = {w: card_for(settings, w, cards) for w in ("secretary", "brain", "finish")}
        line(None, "Which card does what: the secretary on card {secretary}, the drawing model on card {brain}, the "
                   "finishing touches on card {finish}.".format(**{k: ("none (the processor)" if v is None else v)
                                                                   for k, v in picks.items()}))
    else:
        line(False, problem or "No NVIDIA graphics card was found: the models would run on the processor, very "
                               "slowly.")
    line(found.llama is not None, f"llama-server: {found.llama}" if found.llama else
         "llama-server (the program that runs the secretary) has not been chosen yet: under SET UP, press \"Choose "
         "llama-server...\".")
    line(found.secretary is not None, f"The secretary's model: {found.secretary.name} ({size(found.secretary)})"
         if found.secretary else f"No secretary model (.gguf) in {found.models / 'secretary'}.")
    line(found.vision is not None, f"The secretary's vision file: {found.vision.name}" if found.vision else
         f"No vision file (mmproj-....gguf) in {found.models / 'secretary'}: the secretary could not see pictures.")
    line(found.brain is not None, f"The drawing model: {found.brain.name} ({size(found.brain)})" if found.brain
         else f"No drawing model (.safetensors) in {found.models / 'brain'}.")
    line(found.brain_config is not None, "The drawing model's settings files are there." if found.brain_config else
         f"The drawing model's small settings files are not in {found.models / 'brain' / 'config'} yet: "
         "\"Set up the maker.bat\" fetches them.")
    line(found.sketch is not None, "The sketch model is there." if found.sketch else
         f"No sketch model in {found.models / 'sketch'} (config.json and diffusion_pytorch_model.safetensors): "
         "drawings would be made from the job sheet alone, not held to your sketch.")
    line(found.cutout is not None, "The cut-out model is there." if found.cutout else
         f"No cut-out model in {found.models / 'cutout'} (config.json and model.safetensors).")
    line(found.python is not None, f"The maker's Python: {found.python}" if found.python else
         "The maker's Python is not set up yet: \"Set up the maker.bat\" makes it (it downloads PyTorch and the "
         "model libraries, several GB).")
    return lines, found


def ready_words(lines):
    missing = sum(1 for ok, _ in lines if ok is False)
    if not missing:
        return "Everything the maker uses is here."
    return (f"{missing} thing{'s are' if missing != 1 else ' is'} not here yet. A finished drawing can still be made "
            "into a rig without any of them; the secretary and the drawing model need theirs.")
