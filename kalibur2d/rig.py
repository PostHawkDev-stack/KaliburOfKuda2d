# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Rig2D: a rig's folder (rig.json and its sheet of pictures), read, checked and written. Needs nothing but
Python.

docs/RIG_FORMAT.md describes every field. In short, with every place and length in the drawing's own pixels
("canvas pixels": x to the right, y down, from the drawing's top left):

    {"format": "Rig2D", "version": 1, "name": ..., "canvas": [w, h], "sheet": "sheet.png",
     "head":  {"pivot": [x, y], "width": w, "centre": [x, y], "size": [a, b]},
     "body":  {"collar": [x, y], "base": [x, y]},
     "parts": [{"name", "order", "from": [x, y, w, h], "at": [x, y], "carry", "shell", "depth", "cell",
                "sway", "ride": [x, y], "role"}, ...],
     "eyes":  [{"side", "white", "iris", "lid", "lash", "span": [x0, x1], "top": [...], "close": [...],
                "reach": [rx, ry]}, ...],
     "brows": [{"part", "lift"}, ...],
     "mouth": {"closed": part, "shapes": {"a": part, ...}, "line": y, "centre": x, "open_at": 0.12, "jaw": px},
     "sways": [{"name", "from": y, "to": y, "reach": px, "quick": per second, "settle": 0 to 1}, ...],
     "credits": ["...", ...]}

Problems are RigError, in plain words, naming the field.
"""
import json
from pathlib import Path

from .errors import RigError

FORMAT = "Rig2D"
VERSION = 1
FILE = "rig.json"
CARRIES = ("head", "neck", "body", "hang")      # how the three bones carry a part (moves.py)
VOWELS = ("a", "i", "u", "e", "o")
MOST_PARTS = 400
SAMPLES_MOST = 64                               # an eye's lid lines have at most this many samples


class Part:
    """One picture of the character, cut from the sheet and laid on the canvas."""

    __slots__ = ("name", "order", "box", "at", "carry", "shell", "depth", "cell", "sway", "ride", "role")

    def __init__(self, name, order, box, at, carry="head", shell=0.0, depth=0.0, cell=24.0, sway=None, ride=None,
                 role=""):
        self.name, self.order = str(name), float(order)
        self.box = tuple(int(v) for v in box)           # on the sheet: x, y, width, height
        self.at = (float(at[0]), float(at[1]))          # on the canvas: its top left
        self.carry, self.shell, self.depth, self.cell = carry, float(shell), float(depth), float(cell)
        self.sway = sway or None
        self.ride = None if ride is None else (float(ride[0]), float(ride[1]))
        self.role = str(role or "")

    def as_json(self):
        out = {"name": self.name, "order": _tidy(self.order), "from": list(self.box),
               "at": [_tidy(self.at[0]), _tidy(self.at[1])], "carry": self.carry}
        if self.shell:
            out["shell"] = _tidy(self.shell)
        if self.depth:
            out["depth"] = _tidy(self.depth)
        out["cell"] = _tidy(self.cell)
        if self.sway:
            out["sway"] = self.sway
        if self.ride is not None:
            out["ride"] = [_tidy(self.ride[0]), _tidy(self.ride[1])]
        if self.role:
            out["role"] = self.role
        return out


class Rig:
    """A rig as it is written down. folder: where its files are (None for one not yet written)."""

    def __init__(self, name, canvas, head, body, parts, eyes=(), brows=(), mouth=None, sways=(), credits=(),
                 sheet="sheet.png", folder=None):
        self.name, self.canvas = str(name), (int(canvas[0]), int(canvas[1]))
        self.head, self.body = dict(head), dict(body)
        self.parts = list(parts)
        self.eyes, self.brows = [dict(e) for e in eyes], [dict(b) for b in brows]
        self.mouth = dict(mouth) if mouth else None
        self.sways = [dict(s) for s in sways]
        self.credits = [str(c) for c in credits]
        self.sheet = str(sheet)
        self.folder = None if folder is None else Path(folder)

    def part(self, name):
        for part in self.parts:
            if part.name == name:
                return part
        raise RigError(f'This rig has no part called "{name}".')

    def as_json(self):
        out = {"format": FORMAT, "version": VERSION, "name": self.name, "canvas": list(self.canvas),
               "sheet": self.sheet,
               "head": {k: _tidy_all(v) for k, v in self.head.items()},
               "body": {k: _tidy_all(v) for k, v in self.body.items()},
               "parts": [p.as_json() for p in sorted(self.parts, key=lambda p: p.order)],
               "eyes": [{k: _tidy_all(v) for k, v in e.items()} for e in self.eyes],
               "brows": [{k: _tidy_all(v) for k, v in b.items()} for b in self.brows]}
        if self.mouth:
            out["mouth"] = {k: _tidy_all(v) for k, v in self.mouth.items()}
        out["sways"] = [{k: _tidy_all(v) for k, v in s.items()} for s in self.sways]
        out["credits"] = list(self.credits)
        return out


def _tidy(value):
    """Numbers written short: whole ones without a point, the rest to a thousandth."""
    value = float(value)
    return int(value) if value == int(value) else round(value, 3)


def _tidy_all(value):
    if isinstance(value, bool) or isinstance(value, str) or value is None:
        return value
    if isinstance(value, dict):
        return {k: _tidy_all(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_tidy_all(v) for v in value]
    return _tidy(value)


# ---- reading, with every field checked ---------------------------------------------------------------------------
def _number(value, what, lowest=None, highest=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        raise RigError(f"{what} must be a number.")
    if lowest is not None and value < lowest or highest is not None and value > highest:
        raise RigError(f"{what} must be between {lowest} and {highest} (it is {value}).")
    return float(value)


def _numbers(value, count, what, lowest=None, highest=None):
    if not isinstance(value, (list, tuple)) or (count is not None and len(value) != count):
        raise RigError(f"{what} must be {count} numbers." if count else f"{what} must be a list of numbers.")
    return [_number(v, what, lowest, highest) for v in value]


def _text(value, what):
    if not isinstance(value, str) or not value.strip():
        raise RigError(f"{what} must be some words.")
    return value.strip()


def _keyed(value, what):
    if not isinstance(value, dict):
        raise RigError(f"{what} is missing or is not written as {{...}}.")
    return value


def check(data, folder=None):
    """A Rig from rig.json's contents (already read as JSON), or RigError saying what is wrong with it."""
    data = _keyed(data, "rig.json")
    if data.get("format") != FORMAT:
        raise RigError(f'This is not a Rig2D rig (its "format" says {data.get("format")!r}). KaliburOfKuda 2D opens '
                       "rigs made by KaliburForge.")
    version = data.get("version")
    if not isinstance(version, int) or version < 1:
        raise RigError('rig.json\'s "version" must be a whole number, 1 or more.')
    if version > VERSION:
        raise RigError(f"This rig was made for a newer KaliburOfKuda (rig version {version}; this one reads up to "
                       f"{VERSION}).")
    name = _text(data.get("name"), 'rig.json\'s "name"')
    cw, ch = _numbers(data.get("canvas"), 2, 'rig.json\'s "canvas"', 16, 16384)
    sheet = _text(data.get("sheet", "sheet.png"), 'rig.json\'s "sheet"')
    if Path(sheet).name != sheet:
        raise RigError('rig.json\'s "sheet" must be a file in the rig\'s own folder.')
    far = 4 * max(cw, ch)

    head = _keyed(data.get("head"), 'rig.json\'s "head"')
    head = {"pivot": _numbers(head.get("pivot"), 2, "The head's pivot", -far, far),
            "width": _number(head.get("width"), "The head's width", 8, far),
            "centre": _numbers(head.get("centre"), 2, "The head's centre", -far, far),
            "size": _numbers(head.get("size"), 2, "The head's size", 4, far)}
    body = _keyed(data.get("body"), 'rig.json\'s "body"')
    body = {"collar": _numbers(body.get("collar"), 2, "The body's collar", -far, far),
            "base": _numbers(body.get("base"), 2, "The body's base", -far, far)}

    sways, sway_names = [], set()
    for i, sway in enumerate(data.get("sways") or []):
        what = f"Sway {i + 1}"
        sway = _keyed(sway, what)
        entry = {"name": _text(sway.get("name"), f"{what}'s name"),
                 "from": _number(sway.get("from"), f"{what}'s \"from\"", -far, far),
                 "to": _number(sway.get("to"), f"{what}'s \"to\"", -far, far),
                 "reach": _number(sway.get("reach", 10), f"{what}'s reach", 0, far),
                 "quick": _number(sway.get("quick", 7.0), f"{what}'s \"quick\"", 0.5, 60),
                 "settle": _number(sway.get("settle", 0.35), f"{what}'s \"settle\"", 0.05, 2)}
        if abs(entry["to"] - entry["from"]) < 1:
            raise RigError(f'{what} ("{entry["name"]}") needs its "from" and "to" at least a pixel apart.')
        if entry["name"] in sway_names:
            raise RigError(f'Two sways are both called "{entry["name"]}".')
        sway_names.add(entry["name"])
        sways.append(entry)

    listed = data.get("parts")
    if not isinstance(listed, list) or not listed:
        raise RigError('rig.json needs its "parts": at least one.')
    if len(listed) > MOST_PARTS:
        raise RigError(f"This rig has {len(listed)} parts; the most is {MOST_PARTS}.")
    parts, names = [], set()
    for i, p in enumerate(listed):
        p = _keyed(p, f"Part {i + 1}")
        pname = _text(p.get("name"), f"Part {i + 1}'s name")
        what = f'The part "{pname}"'
        if pname in names:
            raise RigError(f'Two parts are both called "{pname}".')
        names.add(pname)
        box = _numbers(p.get("from"), 4, f'{what}\'s "from"', 0, 32768)
        if box[2] < 1 or box[3] < 1:
            raise RigError(f"{what} has no size on the sheet.")
        carry = p.get("carry", "head")
        if carry not in CARRIES:
            raise RigError(f'{what}\'s "carry" must be one of: {", ".join(CARRIES)} (it is {carry!r}).')
        sway = p.get("sway")
        if sway is not None and sway not in sway_names:
            raise RigError(f'{what} sways with "{sway}", which is not one of this rig\'s sways.')
        ride = p.get("ride")
        parts.append(Part(pname, _number(p.get("order", i), f"{what}'s order", -1e6, 1e6), box,
                          _numbers(p.get("at"), 2, f'{what}\'s "at"', -far, far), carry,
                          _number(p.get("shell", 0.0), f"{what}'s shell", 0, 2),
                          _number(p.get("depth", 0.0), f"{what}'s depth", -1, 1),
                          _number(p.get("cell", 24.0), f"{what}'s cell", 2, 512), sway,
                          None if ride is None else _numbers(ride, 2, f'{what}\'s "ride"', -far, far),
                          p.get("role") or ""))

    def known(value, what):
        value = _text(value, what)
        if value not in names:
            raise RigError(f'{what} names the part "{value}", which this rig has not got.')
        return value

    eyes = []
    for i, eye in enumerate(data.get("eyes") or []):
        what = f"Eye {i + 1}"
        eye = _keyed(eye, what)
        entry = {"side": _text(eye.get("side", "l"), f"{what}'s side")}
        for key in ("white", "iris", "lid", "lash"):
            if eye.get(key) is not None:
                entry[key] = known(eye.get(key), f"{what}'s {key}")
        span = _numbers(eye.get("span"), 2, f"{what}'s span", -far, far)
        if span[1] - span[0] < 2:
            raise RigError(f"{what}'s span must run from its left edge to its right edge.")
        top = _numbers(eye.get("top"), None, f"{what}'s top line", -far, far)
        close = _numbers(eye.get("close"), None, f"{what}'s closing line", -far, far)
        if len(top) != len(close) or not 2 <= len(top) <= SAMPLES_MOST:
            raise RigError(f"{what}'s top line and closing line must have the same number of places (2 to "
                           f"{SAMPLES_MOST}).")
        entry.update(span=span, top=top, close=close,
                     reach=_numbers(eye.get("reach", [0, 0]), 2, f"{what}'s reach", 0, far))
        eyes.append(entry)

    brows = []
    for i, brow in enumerate(data.get("brows") or []):
        brow = _keyed(brow, f"Brow {i + 1}")
        brows.append({"part": known(brow.get("part"), f"Brow {i + 1}"),
                      "lift": _number(brow.get("lift", 6), f"Brow {i + 1}'s lift", 0, far),
                      "side": _text(brow.get("side", "l"), f"Brow {i + 1}'s side")})

    mouth = data.get("mouth")
    if mouth is not None:
        mouth = _keyed(mouth, 'rig.json\'s "mouth"')
        shapes = {}
        for letter, part in _keyed(mouth.get("shapes", {}), "The mouth's shapes").items():
            if letter not in VOWELS:
                raise RigError(f'The mouth\'s shapes are for the vowels {", ".join(VOWELS)}, not "{letter}".')
            shapes[letter] = known(part, f'The mouth\'s "{letter}" shape')
        mouth = {"closed": known(mouth.get("closed"), "The mouth's closed picture"), "shapes": shapes,
                 "line": _number(mouth.get("line"), "The mouth's line", -far, far),
                 "centre": _number(mouth.get("centre"), "The mouth's centre", -far, far),
                 "open_at": _number(mouth.get("open_at", 0.12), "The mouth's \"open_at\"", 0.01, 1),
                 "jaw": _number(mouth.get("jaw", 0.0), "The mouth's jaw", 0, far)}

    credits = data.get("credits") or []
    if not isinstance(credits, list) or not all(isinstance(c, str) for c in credits):
        raise RigError('rig.json\'s "credits" must be a list of lines of words.')
    return Rig(name, (cw, ch), head, body, parts, eyes, brows, mouth, sways, credits, sheet, folder)


def read(folder):
    """The rig in `folder` (or the rig.json given), read and checked; RigError in plain words otherwise."""
    folder = Path(folder)
    if folder.is_file():
        folder = folder.parent
    path = folder / FILE
    if not folder.is_dir():
        raise RigError(f"There is no folder {folder}.")
    if not path.is_file():
        raise RigError(f"{folder.name} has no rig.json, so it is not a rig's folder. Choose the folder KaliburForge "
                       "made for your character (it holds rig.json and sheet.png).")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as e:
        raise RigError(f"rig.json could not be read ({e}).") from None
    except json.JSONDecodeError as e:
        raise RigError(f"rig.json is damaged (line {e.lineno}: {e.msg}).") from None
    rig = check(data, folder)
    if not (folder / rig.sheet).is_file():
        raise RigError(f"The rig's sheet of pictures, {rig.sheet}, is missing from its folder.")
    return rig


def write(rig, folder):
    """Write rig.json into `folder` (a new file first, then swapped in). The sheet is written by whoever made it."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    data = rig.as_json()
    check(data, folder)                                 # never write down a rig that could not be read back
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    part = folder / (FILE + ".part")
    part.write_text(text, encoding="utf-8")
    part.replace(folder / FILE)
    rig.folder = folder
    return folder / FILE
