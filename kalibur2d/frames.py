# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Frames: the pictures the engine hands out, and putting them over a colour.

A frame is a numpy array, height x width x 4 bytes: blue, green, red and alpha (how opaque), with the colours
PREMULTIPLIED: each is already multiplied by its alpha, so a half see-through pure red is 0, 0, 128, 128.
Premultiplied pictures blend with one multiply and one add and get no dark fringes, which is why every
KaliburOfKuda engine hands them out this way. An avatar reuses one buffer: copy a frame to keep it.

parse_colour and colour_text need nothing but Python; over_colour needs numpy and OpenCV.
"""
import re

_HEX = re.compile(r"^#?([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})$")


def parse_colour(text):
    """'#RRGGBB' (also 'RRGGBB' or '#RGB') -> (blue, green, red), each 0 to 255. ValueError if it is not one."""
    found = _HEX.match(str(text).strip())
    if not found:
        raise ValueError(f'"{text}" is not a colour like #00FF00.')
    digits = found.group(1)
    if len(digits) == 3:
        digits = "".join(c * 2 for c in digits)
    r, g, b = (int(digits[i:i + 2], 16) for i in (0, 2, 4))
    return b, g, r


def colour_text(bgr):
    """(blue, green, red) -> '#RRGGBB'."""
    b, g, r = (min(max(int(round(v)), 0), 255) for v in bgr)
    return f"#{r:02X}{g:02X}{b:02X}"


def over_colour(frame, bgr, rgb=False):
    """The frame on a solid colour, height x width x 3 (blue, green, red; or red, green, blue with rgb=True),
    the way a window shows it. Each pixel: its own colour + the background colour x (1 - its alpha)."""
    import cv2

    b, g, r, a = cv2.split(frame)
    behind = cv2.bitwise_not(a)                             # 255 - alpha: how much of the background shows
    out = []
    for channel, c in zip((b, g, r), bgr):
        c = min(max(int(c), 0), 255)
        if c == 0:
            out.append(channel)
        elif c == 255:
            out.append(cv2.add(channel, behind))
        else:
            out.append(cv2.add(channel, cv2.convertScaleAbs(behind, alpha=c / 255.0)))
    if rgb:
        out.reverse()
    return cv2.merge(out)
