# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Her open mouths, drawn to match her. Needs numpy and OpenCV.

A drawing has one mouth, usually shut. To talk she needs five more, one for each vowel sound, and they are
drawn here by rule, in her own colours: the line's colour is read from her mouth's line, the inside is a dark
warm colour made from it, the tongue a pink made from her skin, the teeth nearly white.

Each open mouth is a rounded shape hanging from the line of her lips: nearly flat on top, round below. How wide
and how deep it is, for a mouth `wide` pixels across when shut (our own numbers, from how the sounds are made):

    a  ("ah")   0.80 wide, 0.78 deep, tongue             wide open
    i  ("ee")   1.05 wide, 0.30 deep, teeth              spread and nearly shut
    u  ("oo")   0.40 wide, 0.40 deep                     small and round
    e  ("eh")   0.95 wide, 0.50 deep, teeth and tongue   half open
    o  ("oh")   0.56 wide, 0.70 deep, tongue             round

The engine shows one at a time, squashed flat toward the line of her lips when her mouth is barely open
(kalibur2d/engine.py), so each picture is drawn fully open.
"""
import numpy as np

SHAPES = {          # letter: (width, depth, teeth, tongue), in closed-mouth widths
    "a": (0.80, 0.78, False, True),
    "i": (1.05, 0.30, True, False),
    "u": (0.40, 0.40, False, False),
    "e": (0.95, 0.50, True, True),
    "o": (0.56, 0.70, False, True),
}
FINE = 4            # drawn this many times bigger, then brought down, for smooth edges


def colours(figure, box, skin):
    """(line, inside, tongue, teeth) colours (B, G, R) for her mouth: the line's from the darkest of her mouth's
    line, the rest made from it and her skin's colour."""
    x0, y0, x1, y1 = [int(v) for v in box]
    patch = figure[max(y0 - 2, 0):y1 + 2, max(x0, 0):x1, :3].reshape(-1, 3).astype(np.float32)
    if len(patch):
        dark = patch[np.argsort(patch.sum(axis=1))[:max(len(patch) // 6, 1)]]
        line = np.median(dark, axis=0)
    else:
        line = np.array([40.0, 40.0, 70.0])
    skin = np.asarray(skin, np.float32)
    inside = 0.55 * line + 0.45 * np.array([55.0, 45.0, 120.0])
    tongue = 0.5 * skin + 0.5 * np.array([150.0, 140.0, 235.0])
    teeth = np.array([246.0, 247.0, 250.0])
    return line, inside, tongue, teeth


def outline(width, depth, points=48):
    """An open mouth's edge as places (x, y) round it, x from -width/2 to width/2, y down from the line of the
    lips (0): nearly flat on top (a tenth of its depth above the line), round below."""
    a, top, bottom = width / 2.0, 0.10 * depth, 0.90 * depth
    t = np.linspace(0.0, np.pi, points)
    upper = np.stack([-a * np.cos(t), -top * np.sin(t)], 1)                 # left corner over to right corner
    lower = np.stack([a * np.cos(t), bottom * np.sin(t) ** 0.8], 1)         # and back underneath
    return np.concatenate([upper, lower[1:-1]])


def draw(letter, wide, line_width, palette):
    """(BGRA picture, (x, y) of the line of the lips' middle inside it) for one vowel's open mouth."""
    import cv2
    width_f, depth_f, teeth, tongue = SHAPES[letter]
    width, depth = width_f * wide, depth_f * wide
    line, inside, tongue_colour, teeth_colour = palette
    pad = int(np.ceil(line_width)) + 3
    w = int(np.ceil(width)) + 2 * pad
    h = int(np.ceil(depth)) + 2 * pad
    cx, cy = w / 2.0, pad + 0.10 * depth                    # where the line of the lips' middle is
    big = np.zeros((h * FINE, w * FINE, 3), np.float32)
    edge = ((outline(width, depth) + (cx, cy)) * FINE).astype(np.int32)
    inner = np.zeros((h * FINE, w * FINE), np.uint8)
    cv2.fillPoly(inner, [edge], 255)
    big[:] = inside
    if tongue:
        blob = np.zeros_like(inner)
        centre = (int(cx * FINE), int((cy + 0.80 * depth) * FINE))
        cv2.ellipse(blob, centre, (int(0.34 * width * FINE), int(0.36 * depth * FINE)), 0, 0, 360, 255, -1)
        big[(blob > 0) & (inner > 0)] = tongue_colour
    if teeth:
        band = np.zeros_like(inner)
        band[:int((cy + 0.16 * depth) * FINE)] = 255
        big[(band > 0) & (inner > 0)] = teeth_colour
    solid = inner.copy()
    cv2.polylines(solid, [edge], True, 255, max(int(round(line_width * FINE)), 1), cv2.LINE_AA)
    stroke = np.zeros_like(inner)
    cv2.polylines(stroke, [edge], True, 255, max(int(round(line_width * FINE)), 1), cv2.LINE_AA)
    share = (stroke.astype(np.float32) / 255.0)[..., None]
    big = big * (1 - share) + np.asarray(line, np.float32) * share
    colour = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA)
    alpha = cv2.resize(solid, (w, h), interpolation=cv2.INTER_AREA)
    return np.dstack([np.clip(colour, 0, 255), alpha]).astype(np.uint8), (cx, cy)


def open_mouths(figure, box, skin, line_width):
    """{("mouth_" + letter): (BGRA picture, [x, y] of its top left on the canvas)} for all five vowels, hung
    from the middle of her mouth's line."""
    x0, y0, x1, y1 = box
    wide = max(float(x1 - x0), 8.0)
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    palette = colours(figure, box, skin)
    out = {}
    for letter in SHAPES:
        picture, (cx, cy) = draw(letter, wide, line_width, palette)
        out[f"mouth_{letter}"] = (picture, [int(round(mx - cx)), int(round(my - cy))])
    return out
