# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Reading and writing pictures. Needs numpy and OpenCV.

A picture here is a numpy array of rows of pixels, each blue, green, red, alpha (BGRA), 0 to 255, "straight": a
pixel's colour is not yet multiplied by how solid it is. Files are read and written through memory, so a folder
with letters Windows' older calls cannot read (accents, kanji) works too.
"""
from pathlib import Path

import numpy as np

from .errors import RigError


def _cv2():
    try:
        import cv2
    except ImportError:
        raise RigError("Reading pictures needs the OpenCV package (pip install opencv-python-headless).") from None
    return cv2


def imread(path):
    """The picture at `path` as BGRA, or RigError in plain words."""
    cv2 = _cv2()
    path = Path(path)
    try:
        data = np.fromfile(str(path), np.uint8)
    except OSError as e:
        raise RigError(f"The picture {path.name} could not be opened ({e.strerror or e}).") from None
    picture = cv2.imdecode(data, cv2.IMREAD_UNCHANGED) if data.size else None
    if picture is None:
        raise RigError(f"{path.name} is not a picture this program can read (PNG, JPEG and WebP work).")
    if picture.dtype != np.uint8:
        picture = (picture / 257).astype(np.uint8) if picture.dtype == np.uint16 else picture.astype(np.uint8)
    if picture.ndim == 2:
        picture = cv2.cvtColor(picture, cv2.COLOR_GRAY2BGRA)
    elif picture.shape[2] == 3:
        picture = cv2.cvtColor(picture, cv2.COLOR_BGR2BGRA)
    return np.ascontiguousarray(picture)


def imwrite(path, picture):
    """Write a BGRA (or BGR, or grey) picture as PNG, or as JPEG if the name says so."""
    cv2 = _cv2()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    kind = ".jpg" if path.suffix.lower() in (".jpg", ".jpeg") else ".png"
    if kind == ".jpg" and picture.ndim == 3 and picture.shape[2] == 4:
        picture = flatten(picture)
    ok, data = cv2.imencode(kind, picture)
    if not ok:
        raise RigError(f"The picture {path.name} could not be written.")
    part = path.with_name(path.name + ".part")
    data.tofile(str(part))
    part.replace(path)


def premultiplied(picture):
    """BGRA with each colour multiplied by how solid its pixel is (what the engine draws with)."""
    out = picture.copy()
    a = picture[..., 3:4].astype(np.uint16)
    out[..., :3] = (picture[..., :3].astype(np.uint16) * a + 127) // 255
    return out


def flatten(picture, colour=(255, 255, 255)):
    """A BGRA picture laid on a plain colour: BGR."""
    a = picture[..., 3:4].astype(np.float32) / 255.0
    return (picture[..., :3] * a + np.array(colour, np.float32) * (1 - a) + 0.5).astype(np.uint8)
