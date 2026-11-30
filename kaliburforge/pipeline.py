# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""From an approved drawing to a rig, as one call: cut out, find, split, draw mouths, work out movement, pack.
Needs numpy and OpenCV. The Forge's window uses it, and so does tools/make_character.py.

    made = pipeline.make(drawing, "Her name", folder)       # folder: where the rig is written
    made.folder, made.notes, made.marks

Each model is optional and is handed in ready to use:
    hints      boxes from the secretary, by name (secretary.point_at)
    cut_model  masks from the cut-out model, by name (painter.Painter.cut)
    painter    the painting model (painter.Painter), to repaint what her hair hides
Without them our own plain ways are used, and the notes say so. hints may also be a person's own (marks made by
hand at gate 2). sway: how far what hangs swings, as a share of what the rules give.

work: a folder for pictures of each step (her cut-out, what was found, her parts laid back together), so a
person can see what happened; nothing is written there when it is None.
"""
import json
from pathlib import Path

import numpy as np

from kalibur2d.errors import RigError
from kalibur2d.imaging import imread, imwrite

from . import cutout, features, layers, mouths, packer, rigger
from .jobs import AI_ART, credit_lines  # noqa: F401  (the credit's words are kept with the job)


class Made:
    def __init__(self, folder, rig, notes, marks):
        self.folder, self.rig, self.notes, self.marks = folder, rig, notes, marks


def make(drawing, name, folder, hints=None, cut_model=None, painter=None, credits=(), work=None, progress=None,
         sway=1.0, sure=()):
    """Make the rig. drawing: a picture (BGR or BGRA array) or the path of one. progress(words): told what is
    being done, step by step. RigError, in plain words, when a step cannot be done."""
    say = progress or (lambda words: None)
    picture = imread(drawing) if isinstance(drawing, (str, Path)) else np.asarray(drawing)
    name = str(name).strip()
    if not name:
        raise RigError("The character needs a name.")
    notes = []
    h, w = picture.shape[:2]
    if min(h, w) < 400:
        raise RigError(f"This drawing is {w} x {h} pixels, which is too small to make a rig from: at least 400 "
                       "pixels on its shorter side is needed, and 1000 or more is best.")
    say("Cutting her out of the background")
    back = cutout.background_colour(picture[..., :3])
    figure, note = cutout.cut(picture)
    if note:
        notes.append(note)
        back = None
    if cut_model and cut_model.get("figure") is not None:
        figure = cutout.with_model(figure, cut_model["figure"], notes)
    say("Finding her eyes, face, mouth and hair")
    marks, extra = features.find(figure, hints, sure)       # sure: the hints a person drew as boxes
    if "ear_l" in sure and "ear_r" in sure and cut_model and cut_model.get("ears") and hints:
        drawn = []                                          # the cut-out model's ears, kept to the boxes drawn
        for mask, name in zip(cut_model["ears"], ("ear_l", "ear_r")):
            x0, y0, x1, y1 = [max(int(v), 0) for v in hints[name]]
            kept = np.zeros(figure.shape[:2], bool)
            kept[y0:y1, x0:x1] = np.asarray(mask, bool)[y0:y1, x0:x1]
            drawn.append(kept & (figure[..., 3] > 128))
        if all(m.sum() > 50 for m in drawn):
            extra["ears"] = drawn
            marks.ears = [[int(np.nonzero(m)[1].min()), int(np.nonzero(m)[0].min()), int(np.nonzero(m)[1].max()) + 1,
                           int(np.nonzero(m)[0].max()) + 1] for m in drawn]
    notes += marks.notes
    say("Splitting her into parts and painting in what they hide")
    parts = layers.split(figure, marks, extra, back=back, painter=painter, cut_model=cut_model, notes=notes)
    say("Drawing her open mouths")
    if "mouth" in parts:
        parts.update(mouths.open_mouths(figure, marks.mouth, marks.face["skin"], max(marks.face["apart"] / 70, 1.5)))
    say("Working out how she moves")
    mx, my = rigger.margin_for((w, h))
    size = (w + 2 * mx, h + my)
    parts = {key: (pic, [at[0] + mx, at[1] + my]) for key, (pic, at) in parts.items()}
    sheet, boxes = packer.pack(parts)
    rig = rigger.make(name, size, parts, marks, boxes, shift=(mx, my), credits=credits, swing=sway)
    say("Writing her rig")
    order = rigger.drawing_order(parts)
    at_rest = [n for n in order if not n.startswith(("mouth_", "lid_"))]
    preview = layers.together(parts, size, at_rest)
    packer.write(folder, rig, sheet, preview, credits)
    if work is not None:
        work = Path(work)
        work.mkdir(parents=True, exist_ok=True)
        imwrite(work / "1_cut_out.png", figure)
        imwrite(work / "2_found.jpg", found_picture(figure, marks))
        imwrite(work / "3_parts.png", sheet)
        imwrite(work / "4_together.png", preview)
        (work / "marks.json").write_text(json.dumps(marks.as_json(), indent=1), encoding="utf-8")
        (work / "notes.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    return Made(Path(folder), rig, notes, marks)


def found_picture(figure, marks):
    """The drawing with what was found marked on it: for a person to check."""
    import cv2
    view = np.full(figure.shape[:2] + (3,), 255, np.uint8)
    a = figure[..., 3:4].astype(np.float32) / 255.0
    view = (figure[..., :3] * a + view * (1 - a)).astype(np.uint8)

    def box(b, colour):
        cv2.rectangle(view, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), colour, 2)

    for eye in marks.eyes.values():
        xs = np.arange(eye["span"][0], eye["span"][1])
        for x, top, bottom in zip(xs, eye["top"], eye["bottom"]):
            cv2.circle(view, (int(x), int(top)), 1, (0, 200, 0), -1)
            cv2.circle(view, (int(x), int(bottom)), 1, (0, 200, 255), -1)
        if eye.get("iris"):
            box(eye["iris"], (255, 0, 0))
    if marks.mouth:
        box(marks.mouth, (255, 0, 255))
    for b in marks.brows.values():
        box(b, (0, 128, 255))
    for b in marks.ears:
        box(b, (255, 128, 0))
    if marks.face:
        box(marks.face["box"], (128, 128, 128))
        cv2.circle(view, (int(marks.face["chin"][0]), int(marks.face["chin"][1])), 6, (0, 0, 255), -1)
    if marks.collar:
        cv2.circle(view, (int(marks.collar[0]), int(marks.collar[1])), 6, (255, 0, 0), -1)
    return view
