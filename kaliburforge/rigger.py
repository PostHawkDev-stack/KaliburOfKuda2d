# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""How she moves: from her parts and what was found in her drawing to a rig (kalibur2d/rig.py). Needs numpy.

Everything here is a rule of thumb of our own, measured in D, the distance between her eyes, so a rig comes out
the same whatever size her drawing is. Any of it can be changed afterwards in rig.json (docs/RIG_FORMAT.md).

- The head's round shape (what the turn slides her face round): its middle a little under her eye line, half
  as wide as her face plus a little, and reaching just past her chin, so her chin swings with a turn.
- The head's pivot: a little above her chin. The neck's: where her neck meets her clothes. The chest's: the
  bottom of the drawing, so she leans without her lower edge lifting off the frame.
- Carried by: her face and everything on it, the head; her body, the "neck" rule (the head at her jaw, the
  chest from her collar down); her hair, "hang" (the head down to her chin, then over to the chest).
- What sways: her hair from her chin down, more the longer it is; ears on top of her head, from their roots up,
  stiffer and quicker.
- Each eye: the lid's top line and the line it shuts on (a tenth of the opening's height above its bottom),
  16 places across; how far its iris can travel before it would leave the white.
- Mesh cells: small where things bend a lot (eyes, mouth), large where they barely do (her body).
"""
import numpy as np

from kalibur2d.rig import Part, Rig

ORDER = {"body": 10, "ear_l": 14, "ear_r": 15, "white_l": 20, "white_r": 21, "iris_l": 22, "iris_r": 23,
         "face": 30, "lid_l": 32, "lid_r": 33, "lash_l": 34, "lash_r": 35, "brow_l": 36, "brow_r": 37, "mouth": 40,
         "mouth_a": 41, "mouth_i": 42, "mouth_u": 43, "mouth_e": 44, "mouth_o": 45, "hair": 50}
LID_PLACES = 16
MARGIN = (0.07, 0.05)       # room added at each side and at the top, as shares of the drawing's width and height


def drawing_order(parts):
    return sorted(parts, key=lambda name: ORDER.get(name, 60))


def margin_for(size):
    """(left and right, top) pixels of see-through room to add round a drawing of `size` (w, h), so a lean or a
    swing of hair is not cut off at the frame's edge."""
    return int(round(MARGIN[0] * size[0])), int(round(MARGIN[1] * size[1]))


def make(name, size, parts, marks, boxes, shift=(0, 0), credits=(), swing=1.0):
    """A Rig for `parts` ({name: (picture, [x, y])}) of a drawing of `size` (w, h). marks: features.Marks.
    boxes: {name: (x, y, w, h)} on the sheet (packer.pack). shift: how far everything moved when room was added
    round the drawing (the canvas given here already includes it). swing: how far what hangs swings, as a share of
    what the rules give (1 is as the rules give; 0.5 half as far; 0 not at all)."""
    sx, sy = shift
    face = marks.face
    D = float(face["apart"])
    axis, eye_line = face["axis"] + sx, face["eye_line"] + sy
    chin_x, chin_y = face["chin"][0] + sx, face["chin"][1] + sy
    fx0, fy0, fx1, fy1 = face["box"]
    face_w = float(fx1 - fx0)
    mid_x = (axis + chin_x) / 2
    centre = (mid_x, eye_line + 0.10 * D)
    head = {"pivot": [mid_x, chin_y - 0.10 * D], "width": face_w, "centre": list(centre),
            "size": [0.5 * face_w + 0.05 * D, chin_y - centre[1] + 0.08 * D]}
    collar = [marks.collar[0] + sx, max(marks.collar[1] + sy, chin_y + 0.1 * D)]
    body = {"collar": collar, "base": [collar[0], float(size[1])]}

    sways, listed = [], []
    hair_sway = None
    if "hair" in parts:
        picture, (x, y) = parts["hair"]
        bottom = y + picture.shape[0]
        start = chin_y - 0.15 * D
        if bottom - start > 0.3 * D:
            long = (bottom - start) / D
            hair_sway = "hair"
            sways.append({"name": "hair", "from": start, "to": float(bottom),
                          "reach": 0.10 * D * float(np.clip(long / 2.0, 0.5, 1.8)), "quick": 5.5, "settle": 0.32})
    ear_roots = {}
    for ear in ("ear_l", "ear_r"):
        if ear in parts:
            picture, (x, y) = parts[ear]
            alpha = picture[..., 3]
            rows = np.nonzero((alpha > 128).any(axis=1))[0]
            top, bottom = y + int(rows[0]), y + int(rows[-1]) + 1
            root = bottom - min(int(0.22 * D), (bottom - top) // 3)
            cols = np.nonzero(alpha[min(root - y, picture.shape[0] - 1)] > 128)[0]
            root_x = x + (float(cols.mean()) if len(cols) else picture.shape[1] / 2)
            ear_roots[ear] = (root_x, float(root))
            sways.append({"name": ear, "from": float(root), "to": float(top), "reach": 0.05 * D, "quick": 13.0,
                          "settle": 0.45})

    def cell(part):
        if part.startswith(("white", "iris", "lid", "lash")):
            return max(D / 30, 3.0)
        if part.startswith(("mouth", "brow")):
            return max(D / 24, 3.0)
        if part == "face":
            return max(D / 9, 6.0)
        if part.startswith("ear"):
            return max(D / 8, 6.0)
        return max(D / 7, 8.0) if part == "hair" else max(D / 5, 10.0)

    for part in drawing_order(parts):
        picture, (x, y) = parts[part]
        carry, shell, depth, sway, ride, role = "head", 1.0, 0.0, None, None, part
        if part == "body":
            carry, shell = "neck", 0.0
        elif part == "hair":
            carry, shell, sway = "hang", 1.04, hair_sway
        elif part in ear_roots:
            sway, ride = part, ear_roots[part]
        elif part.startswith("brow"):
            depth = 0.004
        listed.append(Part(part, ORDER.get(part, 60), boxes[part], (x, y), carry, shell, depth, cell(part), sway, ride,
                           role))

    eyes = []
    for side in ("l", "r"):
        eye = marks.eyes.get(side)
        if not eye or f"lid_{side}" not in parts:
            continue
        x0, x1 = eye["span"]
        top, bottom = np.asarray(eye["top"], np.float64), np.asarray(eye["bottom"], np.float64)
        at = np.linspace(0, len(top) - 1, LID_PLACES)
        top_s = np.interp(at, np.arange(len(top)), top) + sy
        bottom_s = np.interp(at, np.arange(len(bottom)), bottom) + sy
        close = bottom_s - 0.10 * (bottom_s - top_s)
        wide, tall = float(x1 - x0), float((bottom - top).max())
        iris_w = float(eye["iris"][2] - eye["iris"][0]) if eye.get("iris") else 0.6 * wide
        entry = {"side": side, "span": [x0 + sx, x1 + sx], "top": [float(v) for v in top_s],
                 "close": [float(v) for v in close],
                 "reach": [max(0.35 * (wide - iris_w), 0.04 * wide), 0.10 * tall]}
        for key, part in (("white", f"white_{side}"), ("iris", f"iris_{side}"), ("lid", f"lid_{side}"),
                          ("lash", f"lash_{side}")):
            if part in parts:
                entry[key] = part
        eyes.append(entry)
    brows = [{"part": f"brow_{s}", "lift": 0.05 * D, "side": s} for s in ("l", "r") if f"brow_{s}" in parts]
    mouth = None
    if "mouth" in parts and marks.mouth:
        mx0, my0, mx1, my1 = marks.mouth
        mouth = {"closed": "mouth", "shapes": {k[-1]: k for k in parts if k.startswith("mouth_")},
                 "line": (my0 + my1) / 2 + sy, "centre": (mx0 + mx1) / 2 + sx, "open_at": 0.12, "jaw": 0.022 * D}
    for one in sways:
        one["reach"] = float(one["reach"]) * float(np.clip(swing, 0.0, 2.0))
    return Rig(name, size, head, body, listed, eyes, brows, mouth, sways, credits)
