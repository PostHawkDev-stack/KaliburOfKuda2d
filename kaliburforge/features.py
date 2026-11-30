# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Finding a character's face in her drawing: her eyes first, then her skin, face, chin, mouth, brows, hair and
ears. Needs numpy and OpenCV. Our own way of looking, written from first principles.

What is looked for, and how (D is the distance between her eyes' middles):
- EYES. An anime eye has a thick dark upper lash with something pale or coloured under it. Thick dark strokes
  wider than tall are gathered, and the best pair is chosen: alike in width, nearly level, a sensible distance
  apart, in the upper part of the drawing. The secretary (a model that reads pictures) can say where the eyes
  are instead: then the strokes inside its boxes are used, which is surer on unusual styles.
- SKIN. Its colour is read just under the middle of her eyes; her face is the skin that can be reached from
  there without crossing a line of the drawing, so the jaw's line stops it at her chin.
- Each EYE'S INSIDE, column by column: its lash's lower edge (the top of the opening), and the bottom of what is
  neither skin nor line under it. The iris is what is not white in the opening.
- The MOUTH: the longest level dark stroke under the nose, near the middle. The BROWS: a level dark stroke over
  each eye (drawn on skin or over the hair: both are found, or left where they are when none is clear).
- HAIR: its tones are read above the eyes; hair is what has those tones and joins up with the hair of her head.
- EARS on top of the head (a cat's, a fox's): whatever of her rises above the round of her head.

Everything found is a "mark" in canvas pixels, kept in marks.json in the job folder, so it can be looked at and
mended by hand. Left and right are as you look at the picture.
"""
import math

import numpy as np

from kalibur2d.errors import RigError

INK = 80                # darker than this (L of Lab, 0 to 255) is a line of the drawing
SKIN_NEAR = 16.0        # how close to her skin's colour counts as skin (Lab units)
HAIR_NEAR = 15.0        # and to one of her hair's tones as hair


class Marks:
    """What was found, as plain numbers (see as_json)."""

    def __init__(self):
        self.eyes = {}          # "l" / "r": {"box", "lash", "span", "top", "bottom", "iris"}
        self.brows = {}         # "l" / "r": box, when found
        self.mouth = None       # box
        self.face = None        # {"box", "axis": x, "chin": [x, y], "eye_line": y, "apart": D, "skin": [b, g, r]}
        self.collar = None      # [x, y]
        self.hair = None        # {"tones": [[b, g, r], ...]}
        self.ears = []          # boxes of ears on top of the head, left to right
        self.notes = []

    def as_json(self):
        return {"eyes": self.eyes, "brows": self.brows, "mouth": self.mouth, "face": self.face,
                "collar": self.collar, "hair": self.hair, "ears": self.ears, "notes": self.notes}


def _cv2():
    import cv2
    return cv2


def lab_of(bgr):
    return _cv2().cvtColor(np.ascontiguousarray(bgr[..., :3]), _cv2().COLOR_BGR2LAB).astype(np.float32)


def lab_colour(colour):
    return _cv2().cvtColor(np.uint8([[np.clip(colour, 0, 255)]]), _cv2().COLOR_BGR2LAB)[0, 0].astype(np.float32)


def near(lab, colour_lab, light=0.6):
    """How far each pixel's colour is from a colour, with lightness counted less than hue (shading changes
    lightness first)."""
    d = lab - colour_lab
    return np.sqrt(light * d[..., 0] ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2)


def _components(mask):
    cv2 = _cv2()
    count, labels, stats, centres = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    return [(i, stats[i]) for i in range(1, count)], labels


# ---- eyes ------------------------------------------------------------------------------------------------------
# Looser ways to look for a lash when the usual way finds none: (how much thinner, how much paler). A fine or
# brown lash on a small head with a lot of hair is thinner than an outline of the whole figure would be.
LOOSER = ((1, 0), (1, 20), (2, 20), (2, 40))


def lash_strokes(lab, solid, within=None, thinner=0, paler=0):
    """Thick dark strokes wider than tall: [(x0, y0, x1, y1, area, number)], and a picture in which each
    stroke's own pixels hold its number. thinner, paler: look for strokes that many pixels thinner, and that
    much paler, than the usual."""
    cv2 = _cv2()
    h, w = solid.shape
    x0, y0, x1, y1 = within if within else (0, 0, w, h)
    figure_w = max(int(np.count_nonzero(solid.any(axis=0))), 1)
    thick = max(max(int(round(figure_w / 260)), 2) - thinner, 1)  # a lash is thicker than an outline
    dark = ((lab[..., 0] < INK + paler) & solid).astype(np.uint8)
    core = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * thick + 1,) * 2))
    core[:y0] = 0
    core[y1:] = 0
    core[:, :x0] = 0
    core[:, x1:] = 0
    # grow each kept core back along its own stroke
    grown = cv2.dilate(core, np.ones((2 * thick + 3,) * 2, np.uint8)) & dark
    found = []
    parts, labels = _components(grown)
    for i, s in parts:
        bw, bh, area = int(s[2]), int(s[3]), int(s[4])
        if bw >= 0.035 * figure_w and bw <= 0.3 * figure_w and bw >= 1.25 * bh and area >= 0.18 * bw * bh * 0.5:
            found.append((int(s[0]), int(s[1]), int(s[0]) + bw, int(s[1]) + bh, area, i))
    return found, labels


def _pale_under(lab, solid, stroke):
    """How much of what lies just under a lash is paler than a line: an eye has its white and iris there."""
    x0, y0, x1, y1 = stroke[:4]
    w = x1 - x0
    below = lab[y1:y1 + max(int(0.45 * w), 4), x0 + w // 6:x1 - w // 6, 0]
    return float((below > INK + 40).mean()) if below.size else 0.0


def find_eye_pair(lab, solid, hints=None):
    """The two lash strokes that are her eyes, left then right, each (x0, y0, x1, y1, area, its own mask, how
    much paler than a line of the drawing it was looked for), or
    RigError. hints: {"l": box, "r": box} from the secretary, each (x0, y0, x1, y1)."""
    h, w = solid.shape
    if hints and "l" in hints and "r" in hints:
        # Eyes that were pointed out are looked for harder: the usual way first, then the looser ways, the same
        # way for both eyes, until two lashes about as wide as each other are found.
        closest = None
        for thinner, paler in ((0, 0),) + LOOSER:
            pair = []
            for side in ("l", "r"):
                bx0, by0, bx1, by1 = [int(v) for v in hints[side]]
                pad_x, pad_y = int(0.25 * (bx1 - bx0)), int(0.5 * (by1 - by0))
                strokes, labels = lash_strokes(lab, solid, (max(bx0 - pad_x, 0), max(by0 - pad_y, 0),
                                                            min(bx1 + pad_x, w), min(by1 + pad_y // 2, h)),
                                               thinner, paler)
                if not strokes:
                    break
                best = max(strokes, key=lambda s: s[4])
                pair.append(best[:5] + (labels == best[5], paler))
            if len(pair) < 2 or pair[0][0] >= pair[1][0]:
                continue
            if not (thinner or paler):
                return pair
            wl, wr = pair[0][2] - pair[0][0], pair[1][2] - pair[1][0]
            unlike = max(wl, wr) / max(min(wl, wr), 1)
            if unlike <= 1.25:
                return pair
            if closest is None or unlike < closest[0]:
                closest = (unlike, pair)
        if closest is not None:
            return closest[1]
    for thinner, paler in ((0, 0),) + LOOSER:
        best = _pair_of(lab, solid, thinner, paler)
        if best is not None:
            return best
    raise RigError("Her eyes could not be found in the drawing. KaliburForge looks for two dark upper lashes "
                   "side by side. Point her eyes and mouth out on the picture, or use a clearer, front-facing "
                   "face.")


def _pair_of(lab, solid, thinner=0, paler=0):
    """The best two lash strokes side by side, or None."""
    h, w = solid.shape
    strokes, labels = lash_strokes(lab, solid, None, thinner, paler)
    ys = np.nonzero(solid.any(axis=1))[0]
    top, height = int(ys[0]), int(ys[-1] - ys[0] + 1)
    strokes = [s for s in strokes if (s[1] + s[3]) / 2 < top + 0.62 * height and _pale_under(lab, solid, s) > 0.35]
    best, best_score = None, 0.0
    for i, a in enumerate(strokes):
        for b in strokes[i + 1:]:
            left, right = (a, b) if a[0] < b[0] else (b, a)
            wl, wr = left[2] - left[0], right[2] - right[0]
            apart = (right[0] + right[2]) / 2 - (left[0] + left[2]) / 2
            level = abs((left[1] + left[3]) / 2 - (right[1] + right[3]) / 2)
            mean = (wl + wr) / 2
            if not (1.15 * mean <= apart <= 3.2 * mean) or level > 0.6 * mean or max(wl, wr) > 1.6 * min(wl, wr):
                continue
            score = (min(wl, wr) / max(wl, wr)) * (1.0 - level / (0.6 * mean)) * (left[4] + right[4]) \
                * (1.0 - 0.5 * ((left[1] + right[1]) / 2 - top) / height)
            if score > best_score:
                best, best_score = [left, right], score
    if best is not None:
        best = [s[:5] + (labels == s[5], paler) for s in best]
    return best


def eye_inside(lab, solid, stroke, skin_lab, lash=None, inner=None, paler=0):
    """One eye's opening. Gives {"box", "lash", "span": [x0, x1], "top": [...], "bottom": [...], "iris": box} with
    top and bottom one number for each column of the span, or None when no opening is found. lash: the lash's own
    pixels (a mask the size of the drawing), when known. inner: which end is toward her nose ("left" or "right").
    paler: how much paler than a line of the drawing her lash is (it was found by looking for paler strokes), so
    that the whole of it is read as lash, and not only its darkest part.

    Read column by column under the lash, from what is certain:
    - the lash's UPPER edge is clear everywhere (skin lies above it). Its LOWER edge, which is the opening's top,
      can only be seen where something light (the white) lies under it: over the iris, its dark top and the
      pupil run into the lash. So the lash's thickness is read at the light columns on each side and carried
      across between them, and the opening's top is the upper edge plus that thickness (a little too thin does no
      harm: the lash is drawn over it; too thick would leave skin showing inside the eye).
    - the opening's BOTTOM is the last line (or thing far from her skin's colour) before a long quiet stretch,
      her cheek. A white the colour of her skin is quiet too, so it is not mistaken for the eye's edge. The
      bottom therefore lies just under the lower lid's line, which keeps all of the iris inside the opening."""
    cv2 = _cv2()
    h, w = solid.shape
    sx0, sy0, sx1, sy1 = stroke[:4]
    sw = sx1 - sx0
    x0, x1 = max(sx0 - sw // 8, 0), min(sx1 + sw // 8, w)
    y0, y1 = max(sy0 - sw // 10, 0), min(sy1 + int(1.1 * sw), h)
    region = lab[y0:y1, x0:x1]
    rows_n, cols_n = region.shape[:2]
    L = region[..., 0]
    ink = L < INK
    lash_ink = ink                      # (reading a paler lash as lash was tried: it read her eyes narrower)
    own = lash[y0:y1, x0:x1] if lash is not None else ink
    k = max(sw // 6, 3) | 1
    marked = ink | (cv2.blur(L, (k, k)) - L > 12) | (near(region, skin_lab) > 2.2 * SKIN_NEAR)
    light = max(INK + 60.0, float(skin_lab[0]) - 85.0)
    need = max(int(0.4 * sw), 6)
    upper, edges, bottoms = np.full(cols_n, np.nan), np.full(cols_n, np.nan), np.full(cols_n, np.nan)
    sure = np.zeros(cols_n, bool)
    lash_rows = slice(max(sy0 - y0, 0), sy1 - y0)
    for cx in range(max(sx0 - x0, 0), min(sx1 - x0, cols_n)):
        column = own[lash_rows, cx] & lash_ink[lash_rows, cx]
        if not column.any():
            continue
        # the lash's own band in this column: its thickest unbroken stretch (a stray lash hair above is passed)
        change = np.diff(np.concatenate([[0], column.astype(np.int8), [0]]))
        begins, ends = np.nonzero(change == 1)[0], np.nonzero(change == -1)[0]
        widest = int(np.argmax(ends - begins))
        start = int(begins[widest]) + lash_rows.start
        r = int(ends[widest]) - 1 + lash_rows.start
        while r + 1 < rows_n and lash_ink[r + 1, cx] and r - start < sw // 2:
            r += 1                                      # down through the lash (and anything dark joined to it)
        edge = r + 1
        if edge + 4 >= rows_n:
            continue
        upper[cx], edges[cx] = start, edge
        sure[cx] = L[edge + 1:edge + 4, cx].mean() > light
        last, quiet, found = None, 0, False
        for r in range(edge, rows_n):
            if marked[r, cx]:
                last, quiet = r, 0
            else:
                quiet += 1
                if quiet >= need:
                    found = True
                    break
        if (found or quiet >= 0.6 * need) and last is not None:
            bottoms[cx] = last + 1
    ok = ~np.isnan(edges) & ~np.isnan(bottoms) & (bottoms - edges >= max(3, int(0.07 * sw)))
    have = np.nonzero(ok)[0]
    if len(have) < 0.2 * sw:
        return None
    runs, begin = [], have[0]                               # the widest run of columns, small gaps allowed
    for a, b in zip(have[:-1], have[1:]):
        if b - a > max(sw // 6, 4):
            runs.append((begin, a))
            begin = b
    runs.append((begin, have[-1]))
    c0, c1 = max(runs, key=lambda q: q[1] - q[0])
    if c1 - c0 < 0.2 * sw:
        return None
    # toward her nose the opening runs on to the lash's end, even where the lower lid has no line to read
    lashed = np.nonzero(~np.isnan(upper))[0]
    if inner == "left":
        c0 = min(c0, int(lashed[0]))
    elif inner == "right":
        c1 = max(c1, int(lashed[-1]))
    cols = np.arange(c0, c1 + 1)
    t = (cols - (c0 + c1) / 2) / max((c1 - c0) / 2, 1.0)
    good = ok[cols]
    has_lash = ~np.isnan(upper[cols])
    # the top: the lash's upper edge plus its thickness, read where the white meets the lash
    up = np.interp(cols, cols[has_lash], _median(upper[cols][has_lash], 7))
    thick = edges[cols] - upper[cols]
    known = good & sure[cols] & (thick <= 0.4 * sw)
    left, right = known & (t < -0.2), known & (t > 0.2)
    if left.any() and right.any():
        a, b = float(np.median(thick[left])), float(np.median(thick[right]))
        thickness = np.interp(t, [float(t[left].mean()), float(t[right].mean())], [a, b])
    elif known.any():
        thickness = np.full(len(cols), float(np.median(thick[known])))
    else:
        thickness = np.full(len(cols), 0.6 * float(np.median(thick[good])))
    top = up + np.minimum(thickness, np.where(has_lash, thick, np.inf))
    top = _arc(t, _median(top, 7), t, 3)
    # the bottom: one arc through what is read, lying low rather than high, so that the lower lid's line and all
    # of the iris are inside the opening (the white's picture keeps that line: layers.py); it closes on the top
    # at the end toward her nose
    low = np.interp(cols, cols[good], _median(bottoms[cols][good], 5))
    ts, lows = list(t[good]), list(low[good])
    if inner in ("left", "right"):
        end = 0 if inner == "left" else len(cols) - 1
        ts += [float(t[end])] * 6
        lows += [float(top[end]) + 1.0] * 6
    bottom = _arc(np.array(ts), np.array(lows), t, 3, drop="above")
    bottom = np.maximum(bottom, top + 1)
    # the iris: the darker of the two kinds of thing in the opening, with the lines inside it, made whole
    opening = np.zeros((rows_n, cols_n), bool)
    for i, cx in enumerate(cols):
        opening[int(round(top[i])):int(round(bottom[i])), cx] = True
    iris, iris_mask = None, None
    if opening.sum() > 30:
        # an iris is the darker of the opening's two kinds of thing. A pale one (light grey, light blue) is far
        # nearer the white than its own pupil, so when that way gives nothing iris-like (about as tall as the
        # opening, not much wider than tall), it is told from the white by being a little darker than the white
        seen = L[opening & ~ink]
        ways = [_split(seen), float(np.percentile(seen, 92)) - 14.0] if seen.size > 10 else [INK]
        tall = float((bottom - top).max())
        parts, labels, st, i, fallback = [], None, None, None, None
        wide = int(opening.any(axis=0).sum())

        def darkest(within):
            """The biggest dark piece within a mask, by each way in turn: the first that is iris-like, or failing
            that the first found at all."""
            first = None
            for cut in ways:
                dark = (within & (ink | (L < cut))).astype(np.uint8)
                dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
                found, marked = _components(dark)
                if not found:
                    continue
                n, s4 = max(found, key=lambda q: q[1][4])
                if first is None:
                    first = (found, marked, s4, n)
                if 0.12 <= s4[4] / opening.sum() <= 0.92 and s4[2] <= 1.75 * s4[3] and s4[3] >= 0.55 * tall:
                    return found, marked, s4, n
            return first

        got = darkest(opening)
        if got is not None and got[2][2] >= 0.95 * wide:
            # it runs the whole width of her eye: the eye's own dark edge has been taken with a pale iris. Looked
            # for again clear of that edge
            clear = cv2.erode(opening.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
            again = darkest(clear) if clear.sum() >= 0.3 * opening.sum() else None
            if again is not None and again[2][2] < 0.9 * wide:
                got = again
        if got is not None:
            parts, labels, st, i = got
        if parts:
            if 0.12 <= st[4] / opening.sum() <= 0.92:
                iris = [int(st[0]) + x0, int(st[1]) + y0, int(st[0] + st[2]) + x0, int(st[1] + st[3]) + y0]
                ys, xs = np.nonzero(labels == i)
                hull = cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32))
                whole = np.zeros((rows_n, cols_n), np.uint8)
                cv2.fillConvexPoly(whole, hull, 1)
                iris_mask = (whole > 0) & opening
    box = [int(min(sx0, c0 + x0)), int(sy0), int(max(sx1, c1 + x0 + 1)), int(math.ceil(bottom.max())) + y0 + 1]
    info = {"box": box, "lash": [int(sx0), int(sy0), int(sx1), int(sy1)], "span": [int(c0 + x0), int(c1 + x0 + 1)],
            "top": [round(float(v) + y0, 2) for v in top], "bottom": [round(float(v) + y0, 2) for v in bottom],
            "iris": iris}
    # the same as pictures the size of the drawing: the opening, the iris, and the lash's own pixels above it
    masks = {}
    for name, small in (("opening", opening), ("iris", iris_mask)):
        if small is None:
            masks[name] = None
            continue
        full = np.zeros((h, w), bool)
        full[y0:y1, x0:x1] = small
        masks[name] = full
    lash_mask = np.zeros((h, w), bool)
    own_ink = own & lash_ink
    lid_row = np.full(cols_n, rows_n, np.int64)
    lid_row[cols] = np.round(top).astype(np.int64) + 1
    lid_row[:c0], lid_row[c1 + 1:] = rows_n, rows_n          # beside the opening the whole lash is the lash
    own_ink &= np.arange(rows_n)[:, None] < lid_row[None, :]
    lash_mask[y0:y1, x0:x1] = own_ink
    masks["lash"] = lash_mask
    return info, masks


def _opening_as_drawn(info, masks, box, shape):
    """An eye whose box was drawn by hand: its opening is made as wide as the box and as low as the box's
    bottom. The opening's top stays where it was read (the underside of her lash, running on level past what
    was read), since a box says nothing of how thick a lash is; its lower lid is the lower half of a round from
    one side of the box to the other. Changes info and masks in place and gives True; a box much narrower than
    the eye that was read (an iris boxed as an eye) changes nothing and gives False."""
    h, w = shape
    bx0, by0, bx1, by1 = [int(round(float(v))) for v in box]
    bx0, bx1 = max(bx0, 0), min(bx1, w)
    old0, old1 = info["span"]
    if bx1 - bx0 < 6 or old1 - old0 < 2 or bx1 - bx0 < 0.75 * (old1 - old0):
        return False
    cols = np.arange(bx0, bx1)
    top = np.interp(cols, np.arange(old0, old1), np.array(info["top"], np.float64))
    t = (cols - (bx0 + bx1 - 1) / 2) / max((bx1 - bx0 - 1) / 2, 1.0)
    lowest = min(max(by1, 0), h) - 1
    corners = np.interp(cols, [cols[0], cols[-1]], [top[0], top[-1]])
    bottom = corners + (lowest - corners) * np.sqrt(np.clip(1 - t * t, 0, 1))
    bottom = np.maximum(bottom, top + 1)
    opening = np.zeros(shape, bool)
    for i, x in enumerate(cols):
        opening[max(int(round(top[i])), 0):min(int(round(bottom[i])), h), x] = True
    if opening.sum() < 30:
        return False
    masks["opening"] = opening
    if masks.get("iris") is not None:
        masks["iris"] = masks["iris"] & opening
    info["span"] = [int(bx0), int(bx1)]
    info["top"], info["bottom"] = [round(float(v), 2) for v in top], [round(float(v), 2) for v in bottom]
    info["box"] = [min(info["box"][0], int(bx0)), info["box"][1], max(info["box"][2], int(bx1)),
                   int(math.ceil(bottom.max())) + 1]
    return True


def _round_in(box, shape):
    """The round (an oval) that just fits inside a box, as a picture of the given (height, width)."""
    cv2 = _cv2()
    x0, y0, x1, y1 = [float(v) for v in box]
    out = np.zeros(shape, np.uint8)
    cv2.ellipse(out, (int(round((x0 + x1) / 2)), int(round((y0 + y1) / 2))),
                (max(int(round((x1 - x0) / 2)), 1), max(int(round((y1 - y0) / 2)), 1)), 0, 0, 360, 1, -1)
    return out > 0


def _arc(t, y, at, degree, drop=None):
    """A smooth arc (of the given degree) through measured places, read at `at`. Places that stand off it are
    left out and it is fitted again; with drop="below", only places below it (greater y) are left out (a pupil
    joined to a lash reads too low); with drop="above", only places above it."""
    t, y = np.asarray(t, np.float64), np.asarray(y, np.float64)
    keep = np.ones(len(t), bool)
    fit = np.polyfit(t, y, min(degree, len(t) - 1))
    for _ in range(5):
        off = y - np.polyval(fit, t)
        limit = max(1.5, 2.0 * float(np.median(np.abs(off[keep]))))
        new = (off < limit) if drop == "below" else (off > -limit) if drop == "above" else (np.abs(off) < limit)
        if new.sum() < degree + 3 or (new == keep).all():
            break
        keep = new
        fit = np.polyfit(t[keep], y[keep], min(degree, int(keep.sum()) - 1))
    return np.polyval(fit, np.asarray(at, np.float64))


def _split(values):
    """The lightness that best parts values into a darker and a lighter kind (the split that leaves each kind's
    own spread smallest: Otsu's way, written out)."""
    hist = np.bincount(np.clip(values, 0, 255).astype(int), minlength=256).astype(np.float64)
    total = hist.sum()
    levels = np.arange(256)
    below = np.cumsum(hist)
    sums = np.cumsum(hist * levels)
    with np.errstate(divide="ignore", invalid="ignore"):
        mean_low = sums / below
        mean_high = (sums[-1] - sums) / (total - below)
        between = below * (total - below) * (mean_low - mean_high) ** 2
    between[~np.isfinite(between)] = 0
    return float(np.argmax(between)) + 0.5


def _median(values, k):
    """A running middle value over k places (k odd), the ends held."""
    values = np.asarray(values, np.float64)
    if k <= 1 or len(values) < 3:
        return values
    pad = k // 2
    padded = np.concatenate([np.full(pad, values[0]), values, np.full(pad, values[-1])])
    return np.median(np.lib.stride_tricks.sliding_window_view(padded, k), axis=1)


# ---- the whole face ----------------------------------------------------------------------------------------------
def find(figure, hints=None, sure=()):
    """Marks for a cut-out figure (BGRA). hints: boxes from the secretary, by name ("eye_l", "eye_r", "mouth",
    "face"...), each (x0, y0, x1, y1): used where they help and checked against what is seen."""
    cv2 = _cv2()
    hints = hints or {}
    sure = set(sure or ())      # the names of hints a person drew as boxes: used as drawn, not only looked near
    marks = Marks()
    solid = figure[..., 3] > 128
    h, w = solid.shape
    lab = lab_of(figure)
    eye_hints = {s: hints[f"eye_{s}"] for s in ("l", "r") if f"eye_{s}" in hints}
    left, right = find_eye_pair(lab, solid, eye_hints or None)
    centres = [((s[0] + s[2]) / 2, (s[1] + s[3]) / 2) for s in (left, right)]
    apart = math.hypot(centres[1][0] - centres[0][0], centres[1][1] - centres[0][1])
    axis = (centres[0][0] + centres[1][0]) / 2
    eye_line = (left[3] + right[3]) / 2                         # about the lashes' lower edges
    eye_w = ((left[2] - left[0]) + (right[2] - right[0])) / 2

    # her skin's colour: just under the middle of her eyes (the bridge of her nose), where nothing else is
    px0, px1 = int(axis - 0.12 * apart), int(axis + 0.12 * apart)
    py0, py1 = int(eye_line + 0.10 * apart), int(eye_line + 0.38 * apart)
    patch = lab[py0:py1, px0:px1].reshape(-1, 3)
    patch = patch[patch[:, 0] > INK + 30]
    if len(patch) < 20:
        raise RigError("Her skin's colour could not be read between her eyes: is the face clear in the drawing?")
    skin_lab = np.median(patch, axis=0)
    skin_bgr = np.median(figure[py0:py1, px0:px1, :3].reshape(-1, 3)[lab[py0:py1, px0:px1, 0].ravel() > INK + 30],
                         axis=0)

    # her hair's tones: above her eyes, what is neither skin nor line
    hy0, hy1 = max(int(eye_line - 1.15 * apart), 0), max(int(eye_line - 0.45 * apart), 1)
    hx0, hx1 = max(int(axis - 0.9 * apart), 0), min(int(axis + 0.9 * apart), w)
    above = lab[hy0:hy1, hx0:hx1].reshape(-1, 3)
    above_solid = solid[hy0:hy1, hx0:hx1].ravel()
    keep = above_solid & (above[:, 0] > INK) & (near(above, skin_lab) > SKIN_NEAR * 1.3)
    tones = _tones(above[keep], 3)
    marks.hair = {"tones": [[round(float(v), 1) for v in t] for t in tones]}

    # her face: skin reached from between the eyes without crossing a line
    skin = (near(lab, skin_lab) < SKIN_NEAR) & solid & (lab[..., 0] >= INK)
    fy0, fy1 = max(int(eye_line - 1.3 * apart), 0), min(int(eye_line + 1.9 * apart), h)
    fx0, fx1 = max(int(axis - 1.5 * apart), 0), min(int(axis + 1.5 * apart), w)
    window = np.zeros_like(skin)
    window[fy0:fy1, fx0:fx1] = skin[fy0:fy1, fx0:fx1]
    tight = cv2.erode(window.astype(np.uint8), np.ones((3, 3), np.uint8))
    count, labels = cv2.connectedComponents(tight, connectivity=4)
    seed = labels[(py0 + py1) // 2 - 2:(py0 + py1) // 2 + 3, int(axis) - 2:int(axis) + 3]
    seed = seed[seed > 0]
    if not len(seed):
        raise RigError("Her face could not be found under her eyes.")
    face = labels == np.bincount(seed).argmax()
    face = cv2.dilate(face.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    face &= window
    ys, xs = np.nonzero(face)
    # her chin: the lowest of her face near the middle
    middle = np.abs(xs - axis) < 0.3 * apart
    chin_y = float(ys[middle].max()) + 1 if middle.any() else float(ys.max()) + 1
    chin_x = float(np.median(xs[middle & (ys > chin_y - 0.06 * apart)])) if middle.any() else axis
    marks.face = {"box": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
                  "axis": round(float(axis), 1), "chin": [round(chin_x, 1), round(chin_y, 1)],
                  "eye_line": round(float(eye_line), 1), "apart": round(float(apart), 1),
                  "eye_width": round(float(eye_w), 1),
                  "skin": [round(float(v), 1) for v in skin_bgr], "skin_lab": [round(float(v), 1) for v in skin_lab]}

    # each eye's inside
    eye_masks = {}
    for side, stroke in (("l", left), ("r", right)):
        inside = eye_inside(lab, solid, stroke, skin_lab, stroke[5], inner="right" if side == "l" else "left",
                            paler=stroke[6] if len(stroke) > 6 else 0)
        if inside is not None:
            inside, eye_masks[side] = inside
        if inside is None:
            raise RigError(f"Her {'left' if side == 'l' else 'right'} eye was found, but not what is inside it "
                           "(its white and iris). A clearer eye in the drawing would help.")
        if f"eye_{side}" in sure and hints.get(f"eye_{side}") is not None:
            if not _opening_as_drawn(inside, eye_masks[side], hints[f"eye_{side}"], solid.shape):
                marks.notes.append(f"The box drawn round her {'left' if side == 'l' else 'right'} eye is smaller than "
                                   "the eye that was read there, so it was only used to find her eye. Draw it round "
                                   "her whole eye, lash to lower lid (for the coloured round alone, draw her iris).")
        drawn = hints.get(f"iris_{side}") if f"iris_{side}" in sure else None
        if drawn is not None:                               # an iris drawn by hand: the round inside her box
            round_one = _round_in(drawn, solid.shape) & eye_masks[side]["opening"]
            if round_one.sum() >= 20:
                ys_i, xs_i = np.nonzero(round_one)
                inside["iris"] = [int(xs_i.min()), int(ys_i.min()), int(xs_i.max()) + 1, int(ys_i.max()) + 1]
                inside["iris_drawn"] = True
                eye_masks[side]["iris"] = round_one
            else:
                marks.notes.append(f"The box drawn round her {'left' if side == 'l' else 'right'} iris is not inside "
                                   "her eye's opening, so her iris was found the usual way.")
        marks.eyes[side] = inside

    # her mouth and brows: level dark strokes
    level = _level_strokes(lab, solid, max(int(apart / 18), 2))
    marks.mouth = _mouth(level, marks, hints.get("mouth"))
    if "mouth" in sure and hints.get("mouth") is not None:          # a box drawn by hand is her mouth, as drawn
        qx0, qy0, qx1, qy1 = [int(round(float(v))) for v in hints["mouth"]]
        marks.mouth = [qx0, qy0, max(qx1, qx0 + 4), max(qy1, qy0 + 3)]
    if marks.mouth is None and hints.get("mouth") is not None:      # pointed out, but no line was seen there
        qx0, qy0, qx1, qy1 = [float(v) for v in hints["mouth"]]       # (not the names her hair's seed is kept in)
        mx, my = (qx0 + qx1) / 2, (qy0 + qy1) / 2
        if solid[int(np.clip(my, 0, h - 1)), int(np.clip(mx, 0, w - 1))]:
            marks.notes.append("No mouth line was seen where her mouth was pointed out, so a mouth was placed there.")
            marks.mouth = [int(mx - 0.2 * apart), int(my - 3), int(mx + 0.2 * apart), int(my + 4)]
    if marks.mouth is None:
        marks.notes.append("Her mouth's line was not found, so a mouth was placed where one usually is.")
        my = eye_line + 0.62 * (chin_y - eye_line)
        marks.mouth = [int(axis - 0.2 * apart), int(my - 3), int(axis + 0.2 * apart), int(my + 4)]
    for side in ("l", "r"):
        brow = _brow(level, marks.eyes[side], apart, hints.get(f"brow_{side}"))
        if brow is not None:
            marks.brows[side] = brow
    if len(marks.brows) == 2:
        # two brows sit alike over their eyes: each clear of its lash, and both about as high. A "brow" that is
        # really a lid's crease or a lash (her true brow hidden under her hair) fails this, and neither is lifted
        rise = {}
        for side, (bx0, by0, bx1, by1) in marks.brows.items():
            eye = marks.eyes[side]
            rise[side] = (eye["lash"][1] - by1) / max(eye["span"][1] - eye["span"][0], 1)
        if min(rise.values()) < 0.08 or abs(rise["l"] - rise["r"]) > 0.2:
            marks.brows = {"unlike": None}
    if len(marks.brows) < 2:
        marks.brows = {}
        marks.notes.append("Her brows were not clear enough to lift off, so they stay where they are drawn.")

    # where her neck meets her clothes: down the middle from her chin while it is skin
    column = skin[:, int(np.clip(chin_x, 0, w - 1))]
    y = int(chin_y) + max(int(0.04 * apart), 2)
    last, misses = y, 0
    while y < h and misses < max(int(0.05 * apart), 3) and y - chin_y < 1.2 * apart:
        if column[y]:
            last, misses = y, 0
        else:
            misses += 1
        y += 1
    collar_y = float(last + 1) if last - chin_y > 0.08 * apart else chin_y + 0.4 * apart
    marks.collar = [round(chin_x, 1), round(collar_y, 1)]

    # her neck's own skin: reached from just under her chin, through skin and skin in shadow, without crossing a
    # line. (Hair the colour of shaded skin would otherwise claim it.)
    neck = np.zeros_like(solid)
    # the search starts above her chin's lowest point: her neck shows beside her chin too, under her jaw
    ny0, ny1 = max(int(chin_y - 0.5 * apart), 0), min(int(chin_y + 1.3 * apart), h)
    nx0, nx1 = max(int(chin_x - 0.8 * apart), 0), min(int(chin_x + 0.8 * apart), w)
    under_chin = lab[ny0:ny1, nx0:nx1]                       # skin in shadow keeps its hue and loses lightness
    shaded = (np.hypot(under_chin[..., 1] - skin_lab[1], under_chin[..., 2] - skin_lab[2]) < 20.0) \
        & (under_chin[..., 0] > skin_lab[0] - 95) & (under_chin[..., 0] >= INK + 20) & solid[ny0:ny1, nx0:nx1]
    shaded &= ~face[ny0:ny1, nx0:nx1]
    shaded = cv2.erode(shaded.astype(np.uint8), np.ones((3, 3), np.uint8))
    count, labels = cv2.connectedComponents(shaded, connectivity=4)
    sy = min(int(chin_y) - ny0 + int(0.05 * apart) + 3, ny1 - ny0 - 1)
    under = labels[sy:sy + max(int(0.12 * apart), 4), max(int(chin_x) - nx0 - 3, 0):int(chin_x) - nx0 + 4]
    under = under[under > 0]
    if len(under):
        piece = labels == np.bincount(under).argmax()
        neck[ny0:ny1, nx0:nx1] = cv2.dilate(piece.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        neck &= ~face
    marks.ears, ear_masks = _top_ears(solid, marks)
    if "ear_l" in sure and "ear_r" in sure and hints.get("ear_l") and hints.get("ear_r"):
        marks.ears, ear_masks = _ears_as_drawn(solid, marks, ear_masks, [hints["ear_l"], hints["ear_r"]])
    return marks, {"skin_lab": skin_lab, "hair_labs": tones, "face": face, "lab": lab, "eyes": eye_masks,
                   "ears": ear_masks, "hair_seed": (hx0, hy0, hx1, hy1), "neck": neck}


def _tones(samples, count):
    """The main colours among samples (n x 3, Lab): `count` of them, by our own small k-means."""
    samples = np.asarray(samples, np.float32)
    if len(samples) < count * 5:
        return [samples.mean(axis=0)] if len(samples) else []
    if len(samples) > 20000:
        samples = samples[:: len(samples) // 20000]
    order = np.argsort(samples[:, 0])
    centres = np.stack([samples[order[int((i + 0.5) * len(order) / count)]] for i in range(count)])
    for _ in range(12):
        which = np.argmin(((samples[:, None, :] - centres[None]) ** 2).sum(axis=2), axis=1)
        for i in range(count):
            if (which == i).any():
                centres[i] = samples[which == i].mean(axis=0)
    share = np.bincount(which, minlength=count) / len(samples)
    return [centres[i] for i in range(count) if share[i] > 0.06]


def _level_strokes(lab, solid, thick):
    """Strokes darker than what is round them that run level: [(x0, y0, x1, y1, area)]. Lines that run up and
    down (the edges of locks of hair) are left out: only what is several pixels long across is kept, and
    strokes side by side on one line (a mouth drawn dark at its ends and pale in the middle) are joined."""
    cv2 = _cv2()
    L = lab[..., 0]
    k = 4 * thick + 1
    lines = (solid & (cv2.blur(L, (k, k)) - L > 16) & (L < 218)).astype(np.uint8)
    across = cv2.morphologyEx(lines, cv2.MORPH_OPEN, np.ones((1, thick + 3), np.uint8))
    across = cv2.dilate(across, np.ones((3, 3), np.uint8)) & lines
    joined = cv2.morphologyEx(across, cv2.MORPH_CLOSE, np.ones((3, 3 * thick + 1), np.uint8))
    return [(int(s[0]), int(s[1]), int(s[0] + s[2]), int(s[1] + s[3]), int(s[4])) for _, s in _components(joined)[0]
            if s[2] >= 2 * thick and s[2] >= 1.6 * s[3]]


def _mouth(strokes, marks, hint=None):
    face = marks.face
    axis, eye_line, apart = face["axis"], face["eye_line"], face["apart"]
    chin = face["chin"][1]
    lowest_eye = max(max(e["bottom"]) for e in marks.eyes.values())
    best, score = None, 0.0
    for x0, y0, x1, y1, area in strokes:
        cx, cy, wide = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0
        if hint is not None:
            if not (hint[0] - 0.1 * apart <= cx <= hint[2] + 0.1 * apart and hint[1] - 0.1 * apart <= cy <= hint[3] + 0.1 * apart):
                continue
        elif not (abs(cx - face["chin"][0]) < 0.3 * apart and lowest_eye + 0.3 * (chin - lowest_eye) < cy < chin - 0.06 * apart):
            continue
        if wide > 0.9 * apart or wide < 0.08 * apart:
            continue
        s = wide * (1.0 - abs(cx - (axis + face["chin"][0]) / 2) / (0.5 * apart))
        if s > score:
            best, score = [x0, y0, x1, y1], s
    return best


def _brow(strokes, eye, apart, hint=None):
    x0, x1 = eye["span"]
    eye_w = x1 - x0
    lash_top = eye["lash"][1]
    best, score = None, 0.0
    for sx0, sy0, sx1, sy1, area in strokes:
        cx, cy, wide = (sx0 + sx1) / 2, (sy0 + sy1) / 2, sx1 - sx0
        if hint is not None:
            if not (hint[0] - 0.1 * apart <= cx <= hint[2] + 0.1 * apart and hint[1] - 0.1 * apart <= cy <= hint[3] + 0.1 * apart):
                continue
        elif not (x0 - 0.35 * eye_w < cx < x1 + 0.35 * eye_w and lash_top - 0.75 * eye_w < cy < lash_top - 0.12 * eye_w):
            continue
        if wide < 0.4 * eye_w or wide > 1.7 * eye_w or sy1 - sy0 > 0.45 * eye_w:
            continue
        if wide > score:
            best, score = [sx0, sy0, sx1, sy1], wide
    return best


def _ears_as_drawn(solid, marks, found, boxes):
    """Ears from two boxes drawn by hand, left to right: where the finder saw an ear inside a box, that ear cut
    to the box; where it saw none, all of her inside the box that is above her eye line."""
    h, w = solid.shape
    out_boxes, masks = [], []
    for x0, y0, x1, y1 in boxes:
        x0, y0, x1, y1 = max(int(x0), 0), max(int(y0), 0), min(int(x1), w), min(int(y1), h)
        inside = np.zeros_like(solid)
        inside[y0:y1, x0:x1] = True
        seen = np.zeros_like(solid)
        for m in found:
            if (m & inside).sum() >= 0.3 * max(int(m.sum()), 1):
                seen |= m & inside
        if not seen.any():
            seen = solid & inside
            seen[int(marks.face["eye_line"]):] = False
        if not seen.any():
            return [], []
        ys, xs = np.nonzero(seen)
        out_boxes.append([int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
        masks.append(seen)
    return out_boxes, masks


def _top_ears(solid, marks):
    """Ears on top of her head: whatever of her rises above the round of her head. Gives (boxes, masks), left
    to right; nothing when she has not two."""
    cv2 = _cv2()
    face = marks.face
    axis, apart, eye_line = face["axis"], face["apart"], face["eye_line"]
    h, w = solid.shape
    tops = np.where(solid.any(axis=0), np.argmax(solid, axis=0), h).astype(np.float64)
    near_middle = tops[max(int(axis - 0.2 * apart), 0):int(axis + 0.2 * apart)]
    if not len(near_middle) or near_middle.min() >= h:
        return [], []
    crown = float(np.median(near_middle))
    rise = eye_line - crown                                      # from her eye line up to the top of her head
    if rise < 0.5 * apart:
        return [], []
    half_w = 1.55 * apart                                        # the round of her head, generously wide
    xs = np.arange(w)
    u = np.clip((xs - axis) / half_w, -1, 1)
    arc = eye_line - rise * np.sqrt(1 - u * u) - 0.06 * apart    # the round's top edge at each column
    rows = np.arange(h)[:, None]
    above = solid & (rows < arc[None, :]) & (np.abs(xs - axis) < half_w)[None, :]
    above = cv2.morphologyEx(above.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    ears = []
    parts, labels = _components(above)
    for i, s in parts:
        if s[4] > 0.02 * apart * apart * 4 and s[3] > 0.25 * apart:
            ears.append(([int(s[0]), int(s[1]), int(s[0] + s[2]), int(s[1] + s[3])], labels == i))
    ears.sort(key=lambda e: e[0][0])
    if len(ears) < 2:
        return [], []
    ears = [ears[0], ears[-1]]
    return [e[0] for e in ears], [e[1] for e in ears]
