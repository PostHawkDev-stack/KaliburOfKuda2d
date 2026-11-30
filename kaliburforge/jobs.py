# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""A character's job: the folder KaliburForge keeps its work on her in. Needs nothing but Python.

    jobs/<her name>/
        job.json          her name, your description, the art's credit, the job sheet, where the job stands,
                          your changes at gate 2, and what happened when (every step, every gate, every note)
        sketch.png        what you gave (a sketch, or a finished drawing); one given before it is kept beside it
        drawings/         what the drawing model made, newest last
        approved.png      the drawing you approved at gate 1
        work/             pictures of each step of making her rig, for looking at
        rig/              her rig as it stands, to try out at gate 2

Where a job stands, in order: "new", "sheet" (the job sheet is written), "drawn" (a drawing waits at gate 1),
"approved" (gate 1 passed), "rigged" (her rig waits at gate 2), "packed" (gate 2 passed: she is in rigs/).
Sending something back at a gate moves the job back and is written into what happened.
"""
import json
import re
import shutil
import time
from pathlib import Path

from .errors import ForgeError

STAGES = ("new", "sheet", "drawn", "approved", "rigged", "packed")
FILE = "job.json"
AI_ART = "AI-generated character art"


USED_ORDER = ("secretary", "drawing", "sketch", "cutout", "repaint")
USED_WORDS = {"secretary": "the secretary", "drawing": "the drawing model", "sketch": "the sketch model",
              "cutout": "the cut-out model", "repaint": "repainting by"}


def credit_lines(made_with="", by="", ai=True, used=None):
    """The lines that go with a character.
    made_with: who or what made her concept art (an artist's name, or an AI tool such as "Grok by xAI").
    by: who brought it to KaliburForge. ai: any of her art is AI-generated (said first, and always).
    used: {job: model's name} of the models KaliburForge itself used on her (None: not said at all; empty: said
    to be none)."""
    lines = []
    if ai:
        lines.append(AI_ART + ".")
    if made_with:
        lines.append(f"Concept art made with {made_with}." if ai else f"Concept art by {made_with}.")
    if by:
        lines.append(f"Brought to KaliburForge by {by}.")
    if used is not None:
        from kalibur2d import __version__
        named = [f"{USED_WORDS[k]} {used[k]}" for k in USED_ORDER if used.get(k)]
        lines.append(f"Made into a character by KaliburForge {__version__}, " +
                     ("using " + "; ".join(named) + "." if named else "by its own ways, with no AI model."))
    return lines


NOT_NAMED = "(its name was not written down by the older version that drew her)"


def named_again(credits):
    """Credits written before the fallback above knew better: where a line says the drawing model's name was not
    written down and the same line names the model that did the repainting, the name is put in. Other lines, and
    credits that already name it, come back as they were."""
    out = []
    for line in credits:
        if NOT_NAMED in line and "repainting by " in line:
            name = line.split("repainting by ", 1)[1].rstrip(". ").split(";")[0].strip()
            if name:
                line = line.replace(NOT_NAMED, name)
        out.append(line)
    return out


def model_name(path):
    """A model's name for the credits: its file's name without the ending, or for a folder, the folder's name."""
    path = Path(path)
    return path.stem if path.is_file() else f"in models/{path.name}"


def safe_name(name):
    """A folder name from a character's name: letters, digits, spaces, dots, dashes and underscores kept."""
    kept = re.sub(r"[^\w .\-]", "_", str(name)).strip(" .")
    return kept[:60] or "character"


class Job:
    def __init__(self, folder, data=None):
        self.folder = Path(folder)
        self.data = data or {"name": self.folder.name, "description": "", "credit": {"ai": True, "with": "", "by": ""},
                             "finished": False, "sheet": None, "prompt": None, "stage": "new", "seed": 1,
                             "drawing": None, "tweaks": {}, "happened": []}

    # ---- where things are
    @property
    def name(self):
        return self.data["name"]

    @property
    def stage(self):
        return self.data["stage"] if self.data.get("stage") in STAGES else "new"

    @property
    def sketch(self):
        for name in ("sketch.png", "sketch.jpg", "sketch.webp"):
            if (self.folder / name).is_file():
                return self.folder / name
        return None

    @property
    def drawings(self):
        return self.folder / "drawings"

    @property
    def approved(self):
        return self.folder / "approved.png"

    @property
    def work(self):
        return self.folder / "work"

    @property
    def rig(self):
        return self.folder / "rig"

    # ---- keeping it
    def save(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        part = self.folder / (FILE + ".part")
        part.write_text(json.dumps(self.data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        part.replace(self.folder / FILE)

    def note(self, words):
        """Write down something that happened (with the time), and save."""
        self.data.setdefault("happened", []).append(time.strftime("%Y-%m-%d %H:%M  ") + str(words))
        self.data["happened"] = self.data["happened"][-200:]
        self.save()

    def move_to(self, stage, words=None):
        if stage not in STAGES:
            raise ValueError(stage)
        self.data["stage"] = stage
        self.note(words or f"Now at: {stage}.")

    def take_sketch(self, path):
        """Copy the person's sketch or drawing into the job (their own file is left as it is)."""
        path = Path(path)
        if not path.is_file():
            raise ForgeError(f"There is no picture at {path}.")
        kind = path.suffix.lower() if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") else None
        if kind is None:
            raise ForgeError("The sketch must be a PNG, JPEG or WebP picture.")
        self.folder.mkdir(parents=True, exist_ok=True)
        for old in ("sketch.png", "sketch.jpg", "sketch.webp"):       # one given before is kept, under another name
            if (self.folder / old).is_file():
                stamp, n = time.strftime("%Y%m%d-%H%M%S"), 1
                aside = self.folder / f"before {stamp} {old}"
                while aside.exists():
                    n += 1
                    aside = self.folder / f"before {stamp} {n} {old}"
                try:
                    (self.folder / old).replace(aside)
                except OSError as e:
                    raise ForgeError(f"The picture given before ({old}) could not be set aside: another program "
                                     f"has it open. Close it and try again. ({e.strerror or e})") from None
        target = self.folder / ("sketch" + (".jpg" if kind == ".jpeg" else kind))
        shutil.copyfile(path, target)
        self.note(f"Took the picture {path.name}.")
        return target

    @property
    def tweaks(self):
        """Her changes at gate 2: {"marks": {"eye_l": box, "eye_r": box, "mouth": box, "ear_l": box, "ear_r":
        box}, "drawn": [the names in marks that were drawn as boxes by hand], "sway": share}."""
        if not isinstance(self.data.get("tweaks"), dict):
            self.data["tweaks"] = {}
        return self.data["tweaks"]

    def credit_lines(self):
        credit = self.data.get("credit") or {}
        used = self.data.get("used")
        drawing = Path(str(self.data.get("drawing") or "")).name
        if isinstance(used, dict) and drawing.startswith("drawing_") and not used.get("drawing"):
            # drawn by a model before model names were written down (before 0.1.0a9): said, though not by name
            # (the drawing model also does the repainting: when its name is there for that, it is the same model)
            used = dict(used, drawing=used.get("repaint") or NOT_NAMED)
        ai = bool(credit.get("ai", True)) or bool(used and (used.get("drawing") or used.get("repaint")))
        return credit_lines(credit.get("with", ""), credit.get("by", ""), ai, used if isinstance(used, dict) else None)

    def used(self, **models):
        """Write down which model did a job on her (None takes a job's model out again)."""
        kept = self.data.get("used") if isinstance(self.data.get("used"), dict) else {}
        for job, name in models.items():
            if name is None:
                kept.pop(job, None)
            else:
                kept[job] = str(name)
        self.data["used"] = kept


def open_job(jobs, name):
    """The job for a character's name in the jobs folder: the one there, or a new one (not yet saved)."""
    folder = Path(jobs) / safe_name(name)
    path = folder / FILE
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "name" in data:
                return Job(folder, data)
        except (OSError, json.JSONDecodeError):
            pass
        raise ForgeError(f"The job in {folder.name} could not be read (its job.json is damaged).")
    job = Job(folder)
    job.data["name"] = str(name).strip() or folder.name
    return job


def all_jobs(jobs):
    """The names of the jobs there are, newest first."""
    jobs = Path(jobs)
    if not jobs.is_dir():
        return []
    found = [p for p in jobs.iterdir() if (p / FILE).is_file()]
    found.sort(key=lambda p: (p / FILE).stat().st_mtime, reverse=True)
    return [p.name for p in found]
