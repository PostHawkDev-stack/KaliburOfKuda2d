# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The Forge itself: a character's job taken through its steps, with whatever models this computer has. Needs
numpy and OpenCV. The window (kaliburforge_app) and tools/make_character.py both use this, so a rig made from
the window and one made from a command are made the same way.

    forge = Forge(places)
    job = forge.job("Her name")
    forge.write_sheet(job)              the secretary's job sheet (or the plain one)
    forge.draw(job)                     the brain's drawing, waiting at gate 1
    forge.send_back(job, "her note")    gate 1: the sheet is mended and she is drawn again
    forge.approve(job)                  gate 1 passed
    forge.make_rig(job)                 split, painted, rigged; waiting at gate 2
    forge.send_rig_back(job, ...)       gate 2: her eyes and mouth marked by hand, or her sway changed; made again
    forge.pack(job)                     gate 2 passed: she is in rigs/<her name>/

Every model step falls back to our own plain way when its model is not set up, is switched off, or fails, and
says so in the notes it gives back. A drawing marked as finished skips the brain: it goes to gate 1 as it is.

Models that share a card take turns: before one is started, whatever else holds that card is let go of, so the
secretary and the drawing model never have to fit in one card's memory together.
"""
import re
import shutil
import time
from pathlib import Path

from kalibur2d.errors import RigError
from kalibur2d.imaging import imread, imwrite

from . import cards as card_list
from . import jobs as job_files
from . import pipeline, secretary, setup
from .errors import ForgeError
from .llama import Server
from .painter import Painter


class Forge:
    def __init__(self, places, settings=None, log=None, cards=None):
        secretary.check_seal()              # no maker at all when the base list for minors is not as shipped
        self.places = places
        self.settings = settings or setup.Settings(places.forge_settings)
        self.log = log or (lambda words: None)
        self._cards = cards                 # None: asked of nvidia-smi when first needed
        self._server = None                 # (card, Server)
        self._painters = {}                 # card -> Painter
        self.progress = None                # called with (share 0 to 1 or None, words)

    # ---- what there is
    def cards(self):
        if self._cards is None:
            self._cards, problem = card_list.look()
            if problem:
                self.log(problem)
        return self._cards

    def found(self):
        return setup.Found(self.places, self.settings)

    def report(self):
        return setup.report(self.places, self.settings, self.cards())

    def job(self, name):
        return job_files.open_job(self.places.jobs, name)

    def say(self, words, share=None):
        self.log(words)
        if self.progress:
            self.progress(share, words)

    # ---- the models, taking turns on a card
    def _let_go(self, card, keep=None):
        if self._server is not None and keep != "server" and self._server[0] == card:
            self._server[1].stop()
            self._server = None
        if keep != "painter" and card in self._painters:
            self._painters.pop(card).close()

    def secretary(self):
        """The secretary, started if need be; None when it is switched off or not set up."""
        found = self.found()
        if not self.settings.get("use_secretary") or not (found.llama and found.secretary):
            return None
        card = setup.card_for(self.settings, "secretary", self.cards())
        if self._server is not None and self._server[1].running and self._server[0] == card:
            return self._server[1]
        self._let_go(card)
        self.say("Starting the secretary (its model takes up to a minute or two to load)")
        server = Server(found.llama, found.secretary, found.vision, card=card,
                        log=self.places.logs / "forge_secretary.log").start()
        self._server = (card, server)
        return server

    def painter(self, which):
        """The painting helper on the card for "brain" or "finish"; None when it is not set up."""
        found = self.found()
        if found.python is None:
            return None
        card = setup.card_for(self.settings, which, self.cards())
        if card in self._painters:
            return self._painters[card]
        self._let_go(card)
        painter = Painter(found.python, card=card, log=self.places.logs / "forge_painter.log")
        painter.progress = lambda share, words: self.progress and self.progress(share, words)
        self._painters[card] = painter
        return painter

    def close(self):
        """Let go of every model (their cards' memory is given back)."""
        if self._server is not None:
            self._server[1].stop()
            self._server = None
        for painter in self._painters.values():
            painter.close()
        self._painters = {}

    # ---- the steps
    def write_sheet(self, job):
        """Step 2: the job sheet. Gives the notes of what happened (a list of plain words)."""
        notes = []
        sheet = None
        try:
            server = self.secretary()
            if server is not None:
                self.say("The secretary is writing the job sheet")
                sheet = secretary.job_sheet(server, job.data.get("description", ""), job.sketch, notes)
                notes.append("The job sheet was written by the secretary.")
                job.used(secretary=job_files.model_name(self.found().secretary))
        except ForgeError as e:
            notes.append(f"The secretary could not write the job sheet ({e}); a plain one was written instead.")
            self.log(f"Secretary problem: {e} {e.said}")
        if sheet is None:
            sheet = secretary.plain_sheet(job.data.get("description", ""), notes)
            if not any("secretary" in n for n in notes):
                notes.append("The job sheet was written plainly, without the secretary (it is not set up, or is "
                             "switched off).")
        self._keep_sheet(job, sheet)
        job.move_to("sheet", "The job sheet was written.")
        return notes

    def _keep_sheet(self, job, sheet):
        style = [t.strip() for t in str(self.settings.get("style")).split(",") if t.strip()]
        positive, negative = secretary.prompt_of(sheet, style)
        job.data["sheet"] = sheet
        job.data["prompt"] = {"draw": positive, "never": negative}
        job.save()

    def draw(self, job, another=False, redraw=False):
        """Step 3: her drawing, put up at gate 1. another: a new try with the same sheet. redraw: start from the
        last drawing, so what was right in it is kept. Gives (the picture's path, notes)."""
        notes = []
        job.drawings.mkdir(parents=True, exist_ok=True)
        if job.data.get("finished"):
            if job.sketch is None:
                raise ForgeError("No picture has been given for this character yet.")
            target = job.drawings / "as_given.png"
            job.used(drawing=None, sketch=None)
            imwrite(target, imread(job.sketch))
            notes.append("Your picture is used as it is: it was marked as already finished.")
        else:
            found = self.found()
            if not self.settings.get("use_brain") or found.brain is None or found.python is None:
                raise ForgeError("The drawing model is not set up (or is switched off), so no drawing can be made "
                                 "from a sketch here. Mark your picture as already finished to make a rig from "
                                 "it as it is, or set the models up (the Setup page says what is missing).")
            if not job.data.get("prompt"):
                notes += self.write_sheet(job)
            if another:
                job.data["seed"] = int(job.data.get("seed", 1)) + 1
            painter = self.painter("brain")
            self.say("The drawing model is drawing her (the first drawing also loads the model)")
            last = Path(job.data["drawing"]) if job.data.get("drawing") else None
            use_sketch = job.sketch is not None and found.sketch is not None and not (redraw and last)
            if job.sketch is not None and found.sketch is None:
                notes.append("There is no sketch model, so she was drawn from the job sheet alone.")
            s = self.settings
            made = painter.draw(found.brain, job.data["prompt"]["draw"], job.data["prompt"]["never"], job.drawings,
                                config=found.brain_config, sketch=job.sketch if use_sketch else None,
                                sketch_model=found.sketch if use_sketch else None,
                                size=(s.get("width"), s.get("height")), steps=s.get("steps"), guide=s.get("guide"),
                                seed=job.data.get("seed", 1), hold=s.get("sketch_hold"), until=s.get("sketch_until"),
                                redraw=last if redraw and last and last.is_file() else None)
            if not made:
                raise ForgeError("The drawing model gave no picture.")
            job.used(drawing=job_files.model_name(found.brain))
            if use_sketch:
                job.used(sketch=job_files.model_name(found.sketch))
            target = unused(job.drawings / f"drawing_{time.strftime('%Y%m%d-%H%M%S')}.png")
            Path(made[0]).replace(target)
        job.data["drawing"] = str(target)
        job.move_to("drawn", f"A drawing is at gate 1: {target.name}.")
        return target, notes

    def send_back(self, job, note):
        """Gate 1, sent back with a note: the job sheet is mended and she is drawn again from the last drawing."""
        notes = []
        job.note(f"Gate 1: sent back. \"{note}\"")
        if job.data.get("finished"):
            raise ForgeError("This picture was given as already finished, so there is nothing to draw again. "
                             "Give another picture, or unmark it as finished to have the drawing model redraw it.")
        try:
            server = self.secretary()
            sheet = secretary.mend(server, job.data.get("sheet") or secretary.plain_sheet(""), note,
                                   job.data.get("drawing"), notes)
            if server is not None:
                job.used(secretary=job_files.model_name(self.found().secretary))
        except ForgeError as e:
            notes.append(f"The secretary could not mend the job sheet ({e}); your note was added to it plainly.")
            sheet = secretary.mend(None, job.data.get("sheet") or secretary.plain_sheet(""), note, notes=notes)
        self._keep_sheet(job, sheet)
        target, more = self.draw(job, another=True, redraw=True)
        return target, notes + more

    def approve(self, job):
        """Gate 1 passed: the drawing is the one her rig is made from."""
        if not job.data.get("drawing") or not Path(job.data["drawing"]).is_file():
            raise ForgeError("There is no drawing to approve yet.")
        imwrite(job.approved, imread(job.data["drawing"]))
        job.move_to("approved", "Gate 1: approved.")

    def make_rig(self, job):
        """Step 4: her rig, put up at gate 2. Gives pipeline.Made (its notes say which ways were used)."""
        if not job.approved.is_file():
            raise ForgeError("A drawing has to be approved at gate 1 before a rig is made from it.")
        notes, hints, cut_model, painter = [], None, None, None
        job.used(cutout=None, repaint=None)
        found = self.found()
        picture = imread(job.approved)
        size = (picture.shape[1], picture.shape[0])
        try:
            server = self.secretary()
            if server is not None and found.vision is not None:
                self.say("The secretary is pointing out her eyes, mouth, hair and ears")
                hints = secretary.point_at(server, job.approved, size)
                job.used(secretary=job_files.model_name(found.secretary))
                notes.append("The secretary pointed out: " +
                             (", ".join(POINT_WORDS.get(k, k) for k in sorted(hints)) or "nothing it was sure of") + ".")
        except ForgeError as e:
            notes.append(f"The secretary could not point at her parts ({e}); they were found by looking.")
        tweaks = job.tweaks
        by_hand = {k: tuple(v) for k, v in (tweaks.get("marks") or {}).items() if k in MARKED_BY_HAND}
        sure = tuple(k for k in (tweaks.get("drawn") or ()) if k in by_hand)
        if by_hand:
            hints = dict(hints or {}, **by_hand)            # what she marked herself comes before any model's word
            notes.append("Your own marks were used for: " + ", ".join(HAND_WORDS[k] for k in sorted(by_hand)) + ".")
        if self.settings.get("use_finish") and found.python is not None:
            try:
                helper = self.painter("finish")
                helper.work = job.work
                if found.cutout is not None:
                    boxes = {k: hints[k] for k in ("figure", "hair", "ear_l", "ear_r") if hints and k in hints}
                    boxes.setdefault("figure", (0, 0, size[0], size[1]))
                    self.say("The cut-out model is cutting her out")
                    masks = helper.cut(found.cutout, job.approved, boxes)
                    cut_model = {"figure": masks.get("figure"), "hair": masks.get("hair"),
                                 "ears": [masks["ear_l"], masks["ear_r"]] if "ear_l" in masks and "ear_r" in masks
                                 else None}
                    notes.append("The cut-out model was used.")
                    job.used(cutout=job_files.model_name(found.cutout))
                if found.brain is not None and job.data.get("prompt"):
                    helper.brain = {"model": found.brain, "config": str(found.brain_config or "") or None,
                                    "negative": job.data["prompt"]["never"]}
                    helper.words = ", ".join((job.data.get("sheet") or {}).get("outfit", []))
                    painter = helper
            except ForgeError as e:
                notes.append(f"The finishing models could not be used ({e}); our own plain ways were used.")
                cut_model, painter = None, None
        sway = float(tweaks.get("sway", 1.0))
        if sway != 1.0:
            notes.append(f"What hangs swings {sway:.0%} as far as the rules alone would give.")
        if job.rig.exists():
            set_aside(job.rig)
        try:
            made = pipeline.make(picture, job.name, job.rig, hints=hints, cut_model=cut_model, painter=painter,
                                 credits=job.credit_lines(), work=job.work, progress=self.say, sway=sway,
                                 sure=sure)
        except RigError as e:
            if by_hand:
                raise RigError(f"{e} (Your own marks were in use: \"Forget my marks\" lets the finder look for "
                               "itself again, or point her eyes and mouth out once more.)") from None
            raise
        if any("repainted by the painting model" in note for note in made.notes) and found.brain is not None:
            job.used(repaint=job_files.model_name(found.brain))
        packer_credits(job)                                 # her credits, with every model that was used on her
        made.rig.credits = list(job.credit_lines())
        made.notes[:0] = notes
        job.move_to("rigged", "Her rig is at gate 2. " + " ".join(made.notes))
        return made

    def send_rig_back(self, job, points=None, sway=None, forget_marks=False, boxes=None):
        """Gate 2, sent back with a change, and her rig made again. points: where her left eye, her right eye and
        her mouth are in her approved drawing, as she pointed at them ((x, y) each, left meaning the left of the
        picture; None leaves the marks as they are). sway: how far what hangs swings (1 is as the rules give).
        forget_marks: her own marks are let go of, and the finder looks for itself again. boxes: boxes drawn by
        hand round her parts, {"eye_l": (x0, y0, x1, y1), "eye_r": ..., "iris_l": ..., "mouth": ..., "ear_l": ...}
        (any of them; see boxes_from), which take the place of any marks made before."""
        if not job.approved.is_file():
            raise ForgeError("There is no approved drawing to make a rig from yet.")
        tweaks = job.tweaks
        said = []
        if forget_marks:
            tweaks.pop("marks", None)
            tweaks.pop("drawn", None)
            said.append("her own marks were let go of")
        if points is not None:
            tweaks["marks"] = marks_from(points)
            tweaks.pop("drawn", None)
            said.append("her eyes and mouth were marked by hand")
        if boxes is not None:
            tweaks["marks"] = boxes_from(boxes)
            tweaks["drawn"] = sorted(tweaks["marks"])
            said.append("boxes were drawn by hand round " + ", ".join(HAND_WORDS[k] for k in tweaks["drawn"]))
        if sway is not None:
            tweaks["sway"] = min(max(float(sway), 0.0), 2.0)
            said.append(f"sway set to {tweaks['sway']:.0%}")
        job.move_to("approved", "Gate 2: sent back (" + ("; ".join(said) or "made again as it was") + ").")
        return self.make_rig(job)

    def pack(self, job):
        """Gate 2 passed: her rig goes into rigs/<her name>/ (one already there is set aside, never deleted)."""
        if not (job.rig / "rig.json").is_file():
            raise ForgeError("There is no rig to pack yet.")
        target = self.places.rigs / job.folder.name
        if target.exists():
            set_aside(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(job.rig, target)
        job.move_to("packed", f"Gate 2: approved. She is in rigs/{target.name}.")
        return target


MARKED_BY_HAND = ("eye_l", "eye_r", "iris_l", "iris_r", "mouth", "ear_l", "ear_r")
HAND_WORDS = {"eye_l": "her left eye", "eye_r": "her right eye", "iris_l": "her left iris", "iris_r": "her right iris",
              "mouth": "her mouth", "ear_l": "her left ear", "ear_r": "her right ear"}
POINT_WORDS = dict(HAND_WORDS, brow_l="her left brow", brow_r="her right brow", face="her face", hair="her hair",
                   figure="all of her")


def boxes_from(boxes):
    """Boxes drawn by hand, made tidy for the finder: {name: [x0, y0, x1, y1]} in her drawing's own pixels, for
    any of her left eye, right eye, left iris, right iris, mouth, left ear and right ear (left meaning the left
    of the picture). An eye is the whole eye, lash to lower lid; an iris is the coloured round in it. Her eyes
    go together, and so do her ears: one without the other cannot be used. An iris can be drawn alone."""
    tidy = {}
    for name, box in (boxes or {}).items():
        if name not in MARKED_BY_HAND or box is None:
            continue
        try:
            x0, y0, x1, y1 = [float(v) for v in box]
        except (TypeError, ValueError):
            raise ForgeError(f"The box round {HAND_WORDS[name]} could not be read.") from None
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        if x1 - x0 < 4 or y1 - y0 < 3:
            raise ForgeError(f"The box round {HAND_WORDS[name]} is too small: drag from one corner to the other.")
        tidy[name] = [int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))]
    if not tidy:
        raise ForgeError("No box was drawn, so there is nothing to change.")
    for a, b, what in (("eye_l", "eye_r", "eyes"), ("ear_l", "ear_r", "ears")):
        if (a in tidy) != (b in tidy):
            raise ForgeError(f"Her {what} go together: draw a box round both of them, or round neither.")
        if a in tidy and tidy[a][0] + tidy[a][2] > tidy[b][0] + tidy[b][2]:
            tidy[a], tidy[b] = tidy[b], tidy[a]             # drawn the other way round: left is the picture's left
    if "eye_l" in tidy and "mouth" in tidy and tidy["mouth"][1] + tidy["mouth"][3] <= max(
            tidy["eye_l"][1] + tidy["eye_l"][3], tidy["eye_r"][1] + tidy["eye_r"][3]):
        raise ForgeError("Her mouth should be below her eyes: look at which box is which.")
    return tidy


def marks_from(points):
    """Boxes for the finder from three places pointed at: an eye, her other eye, her mouth (each (x, y), in her
    drawing's own pixels). The eyes may be given in either order; the boxes are sized from how far apart they are."""
    try:
        (ax, ay), (bx, by), (mx, my) = [(float(x), float(y)) for x, y in points]
    except (TypeError, ValueError):
        raise ForgeError("Three places are needed: her two eyes, then her mouth.") from None
    if ax > bx:
        (ax, ay), (bx, by) = (bx, by), (ax, ay)
    apart = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
    if apart < 8:
        raise ForgeError("Those two places are too close together to be her two eyes.")
    if my <= max(ay, by):
        raise ForgeError("Her mouth should be below her eyes: point at her eyes first, then her mouth.")
    wide, tall = 0.36 * apart, 0.24 * apart

    def box(x, y, w, h):
        return [int(round(x - w)), int(round(y - h)), int(round(x + w)), int(round(y + h))]

    return {"eye_l": box(ax, ay, wide, tall), "eye_r": box(bx, by, wide, tall),
            "mouth": box(mx, my, 0.30 * apart, 0.12 * apart)}


def packer_credits(job):
    """Write her rig's credits again from the job as it stands (CREDITS.txt, and the lines inside rig.json)."""
    from kalibur2d import rig as rigs
    from . import packer
    rig = rigs.read(job.rig)
    rig.credits = list(job.credit_lines())
    rigs.write(rig, job.rig)
    packer.write_credits(job.rig, rig.name, rig.credits)


def unused(path):
    """`path`, or the same with a number added if something is there already: nothing is ever written over."""
    path = Path(path)
    stem, kind = (path.stem, path.suffix) if re.fullmatch(r"\.\w{1,5}", path.suffix) else (path.name, "")
    n, free = 2, path
    while free.exists():
        free = path.with_name(f"{stem} {n}{kind}")
        n += 1
    return free


def set_aside(folder):
    """Move a folder out of the way under a name that says when: nothing a person made is ever deleted."""
    folder = Path(folder)
    aside = unused(folder.with_name(f"{folder.name} (before {time.strftime('%Y%m%d-%H%M%S')})"))
    try:
        folder.replace(aside)
    except OSError as e:
        raise ForgeError(f"The folder \"{folder.name}\" could not be set aside to make room for the new one: "
                         "something has it open (a window showing that folder, or a program using a file in it). "
                         f"Close it and try again. ({e.strerror or e})") from None
    return aside
