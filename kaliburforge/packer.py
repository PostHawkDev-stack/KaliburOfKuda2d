# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The parts packed onto one sheet, and the rig's folder written. Needs numpy and OpenCV (to write the pictures).

One sheet means one picture for the graphics card to hold and one call to draw her. The parts are laid in rows,
tallest first, with a see-through gutter between them, so that when the card reads the sheet at a smaller size
no part's colours leak into its neighbour.

A rig's folder holds:
    rig.json        how she is put together and how she moves (docs/RIG_FORMAT.md)
    sheet.png       all her parts
    preview.png     her as she is drawn at rest, for looking at
    CREDITS.txt     who made her art, and that it is AI-generated when it is (these lines must stay with her)
"""
from pathlib import Path

import numpy as np

from kalibur2d import rig as rigs
from kalibur2d.errors import RigError
from kalibur2d.imaging import imwrite

GUTTER = 16
WIDEST = 4096           # every graphics card of the last fifteen years holds a picture this wide


def pack(parts, gutter=GUTTER):
    """(sheet BGRA, {name: (x, y, w, h)}) for parts {name: (picture, [x, y])}."""
    if not parts:
        raise RigError("There are no parts to pack.")
    names = sorted(parts, key=lambda n: (-parts[n][0].shape[0], n))
    area = sum((parts[n][0].shape[0] + gutter) * (parts[n][0].shape[1] + gutter) for n in names)
    widest = max(parts[n][0].shape[1] for n in names) + 2 * gutter
    width = int(min(max(widest, int(np.sqrt(area) * 1.15)), WIDEST))
    if widest > WIDEST:
        raise RigError(f"A part is {widest} pixels wide; the widest a sheet can be is {WIDEST}. A smaller drawing "
                       "is needed.")
    boxes, x, y, row = {}, gutter, gutter, 0
    for name in names:
        h, w = parts[name][0].shape[:2]
        if x + w + gutter > width:
            x, y, row = gutter, y + row + gutter, 0
        boxes[name] = (x, y, w, h)
        x += w + gutter
        row = max(row, h)
    height = y + row + gutter
    if height > WIDEST * 2:
        raise RigError("Her parts do not fit on one sheet. A smaller drawing is needed.")
    sheet = np.zeros((height, width, 4), np.uint8)
    for name, (bx, by, w, h) in boxes.items():
        sheet[by:by + h, bx:bx + w] = parts[name][0]
    return sheet, boxes


def write(folder, rig, sheet, preview=None, credits=()):
    """Write the rig's folder (made if need be). Gives the folder."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    imwrite(folder / rig.sheet, sheet)
    if preview is not None:
        imwrite(folder / "preview.png", preview)
    write_credits(folder, rig.name, credits)
    rigs.write(rig, folder)
    return folder


def write_credits(folder, name, credits):
    """CREDITS.txt: who and what made her, to be kept with her."""
    lines = [f"{name}: a character for KaliburOfKuda 2D, made with KaliburForge.", ""]
    lines += list(credits) or ["(No credits were given for this character's art.)"]
    lines += ["", "Keep this file with the character wherever she is shown or shared."]
    (Path(folder) / "CREDITS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
