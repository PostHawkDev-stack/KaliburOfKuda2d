# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The made-up test character: a simple cat-eared figure drawn by this code, so the checks have a drawing to work
on and nobody's art is ever needed (or shared). Needs numpy and OpenCV.

    critter.picture()      her drawing, on a plain background (BGR)
    critter.sketch()       the same as a line sketch: dark lines on white
    critter.rig()          a rig's folder made from the drawing by KaliburForge's own steps (made once a run)

She is drawn the way KaliburForge asks of a drawing: facing front, thick upper lashes, a plain background.
"""
import atexit
import shutil
import tempfile
from pathlib import Path

import numpy as np

SIZE = (640, 900)                       # width, height
BACK = (250, 246, 240)                  # B, G, R
SKIN, HAIR, HAIR_DARK, SHIRT, LINE = (196, 216, 250), (92, 126, 178), (70, 98, 140), (170, 120, 80), (30, 30, 40)
IRIS = (120, 150, 60)
EYES = ((270, 345), (370, 345))         # the middles of her eyes
MOUTH = (320, 418)
_made = {}


FANCY_BACK = (237, 227, 221)            # a pale blue-grey, as a drawing model's "white" background often is
PALE_IRIS = (214, 216, 212)             # an iris nearly as light as the white of her eye
TRIM = HAIR                             # a band across her shirt, in her hair's own colour
NAVY = (96, 50, 30)
FUR = (252, 252, 252)
BAND = (648, 676)                       # the rows the trim lies in
FUR_AT = ((214, 190), (426, 190))       # a place inside each ear's white fur


def _draw(lines_only=False, fancy=False, brows=None):
    import cv2
    w, h = SIZE
    im = np.full((h, w, 3), (255, 255, 255) if lines_only else FANCY_BACK if fancy else BACK, np.uint8)
    thick = 3

    def shape(points, colour):
        pts = np.array(points, np.int32)
        if not lines_only:
            cv2.fillPoly(im, [pts], colour, cv2.LINE_AA)
        cv2.polylines(im, [pts], True, LINE, thick, cv2.LINE_AA)

    def oval(centre, radii, colour, start=0, end=360):
        if not lines_only:
            cv2.ellipse(im, centre, radii, 0, start, end, colour, -1, cv2.LINE_AA)
        cv2.ellipse(im, centre, radii, 0, start, end, LINE, thick, cv2.LINE_AA)

    # ears on top of her head, then the hair behind her
    shape([(196, 232), (176, 70), (290, 176)], HAIR)
    shape([(444, 232), (464, 70), (350, 176)], HAIR)
    shape([(170, 300), (160, 640), (230, 660), (240, 420), (400, 420), (410, 660), (480, 640), (470, 300)], HAIR_DARK)
    oval((320, 300), (152, 150), HAIR)
    # her body and neck
    shape([(150, 900), (170, 640), (250, 590), (390, 590), (470, 640), (490, 900)], SHIRT)
    shape([(290, 440), (290, 600), (320, 622), (350, 600), (350, 440)], SKIN)
    if fancy:                           # the trim, with dark blue diamonds, and a lock of hair falling across it
        shape([(176, BAND[0]), (464, BAND[0]), (466, BAND[1]), (174, BAND[1])], TRIM)
        for x in range(200, 450, 36):
            cv2.fillPoly(im, [np.array([(x, 662), (x + 12, 652), (x + 24, 662), (x + 12, 672)], np.int32)], NAVY, cv2.LINE_AA)
        shape([(190, 560), (184, 730), (224, 742), (230, 585)], HAIR)
        shape([(450, 560), (456, 730), (416, 742), (410, 585)], HAIR)
        for cx, cy in FUR_AT:           # white fur inside her ears
            cv2.fillPoly(im, [np.array([(cx - 14, cy + 26), (cx, cy - 40), (cx + 16, cy + 20)], np.int32)], FUR, cv2.LINE_AA)
    # her face
    oval((320, 340), (112, 128), SKIN)
    # her fringe, and a lock down each side
    shape([(206, 330), (212, 250), (250, 200), (320, 184), (390, 200), (428, 250), (434, 330), (404, 300), (380, 278),
           (352, 300), (322, 276), (292, 300), (262, 278), (236, 300)], HAIR)
    shape([(196, 300), (184, 560), (226, 590), (232, 330)], HAIR)
    shape([(444, 300), (456, 560), (414, 590), (408, 330)], HAIR)
    # her eyes: a white with a thin edge, an iris and a pupil, and a thick upper lash
    for cx, cy in EYES:
        oval((cx, cy + 6), (27, 17), (250, 250, 250))
        if not lines_only:
            cv2.circle(im, (cx, cy + 4), 13, PALE_IRIS if fancy else IRIS, -1, cv2.LINE_AA)
            cv2.circle(im, (cx, cy + 4), 6, LINE, -1, cv2.LINE_AA)
            cv2.circle(im, (cx - 4, cy), 3, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(im, (cx, cy + 4), 13, LINE, 2, cv2.LINE_AA)
        cv2.ellipse(im, (cx, cy + 4), (30, 18), 0, 196, 344, LINE, 9, cv2.LINE_AA)
    if brows:                           # a brow over each eye; "unlike": one of them is only a crease on her lid
        for (cx, cy), up in zip(EYES, (33, 33 if brows == "alike" else 27)):
            cv2.line(im, (cx - 22, cy - up + 2), (cx + 22, cy - up), LINE, 4 if up > 30 else 2, cv2.LINE_AA)
    # her nose and mouth
    cv2.line(im, (318, 388), (322, 392), LINE, 2, cv2.LINE_AA)
    cv2.ellipse(im, (MOUTH[0], MOUTH[1] - 6), (22, 8), 0, 20, 160, LINE, 3, cv2.LINE_AA)
    if fancy:                           # a white edge all round her, as round a sticker
        hers = (np.abs(im.astype(np.int16) - np.array(FANCY_BACK, np.int16)).max(axis=2) > 6).astype(np.uint8)
        edge = (cv2.dilate(hers, np.ones((13, 13), np.uint8)) > 0) & (hers == 0)
        im[edge] = (255, 255, 255)
    return im


def picture():
    """Her drawing (BGR), 640 x 900."""
    return _draw()


def with_brows(alike=True):
    """Her drawing with a brow over each eye; alike=False: one "brow" lies low on her lid, as a crease does."""
    return _draw(brows="alike" if alike else "unlike")


def fancy():
    """Her drawing the way a drawing model would hand it over, with the things that have tripped the maker up: a
    pale blue-grey background, a white edge all round her, pale irises, white fur in her ears, and a trim across
    her shirt in her hair's colour with a lock of hair falling over it (BGR)."""
    return _draw(fancy=True)


def sketch():
    """Her drawing as a sketch: dark lines on white (BGR)."""
    return _draw(lines_only=True)


def rig():
    """The folder of a rig made from her drawing (made once, and cleared away when the checks end)."""
    if "rig" not in _made:
        from kaliburforge import pipeline
        home = Path(tempfile.mkdtemp(prefix="kalibur-critter-"))
        atexit.register(shutil.rmtree, home, ignore_errors=True)
        made = pipeline.make(picture(), "Test critter", home / "rig",
                             credits=["A made-up test character, drawn by KaliburOfKuda's own checks."])
        _made["rig"], _made["made"] = made.folder, made
    return _made["rig"]


def made():
    """What making her rig gave (pipeline.Made): its notes and marks."""
    rig()
    return _made["made"]
