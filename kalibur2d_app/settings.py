# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The program's settings: data/settings.json, with a default for everything. Needs nothing but Python.

Each setting has a kind and a range. A value that does not fit is brought back into range, or its default is
used, instead of stopping the program. A settings file that cannot be read is set aside as
settings.broken.json (so nothing in it is lost) and the defaults are used. Saving writes a new file first and
then swaps it in, so a crash in the middle of saving cannot leave a half-written file.
"""
import json
import math
import os
from pathlib import Path

from kalibur2d.frames import colour_text, parse_colour

VERSION = 1
SCHEMA = {
    # name: (default, kind, lowest, highest)
    "rig": ("", "text", 0, 2000),               # the rig folder last opened
    "height": (720, "int", 120, 2160),          # how tall the avatar is drawn, in pixels
    "fps": (30, "int", 10, 60),                 # pictures a second
    "liveliness": (1.0, "float", 0.0, 2.0),     # 0 still (blinks and the mouth only), 1 as made, 2 twice as much
    "card": (True, "bool", 0, 0),               # draw on the graphics card (off: by the processor, slower)
    "background": ("#00FF00", "colour", 0, 0),  # the output window's background (for OBS's Chroma Key)
    "follow_mouse": (True, "bool", 0, 0),
    "mic_on": (False, "bool", 0, 0),            # listen to the microphone (off until you switch it on)
    "mic_name": ("", "text", 0, 200),           # words from the microphone's name; "" is Windows' default one
    "mic_boost": (0.0, "float", -20.0, 20.0),   # the microphone's sensitivity, in decibels
    "mic_vowels": (True, "bool", 0, 0),         # the mouth takes the shape of the vowels it hears
    "output_window": (True, "bool", 0, 0),      # the output window is shown
    "output_place": (None, "place", 0, 0),      # where the windows were: [x, y] on the screen
    "seethrough_on": (False, "bool", 0, 0),     # the see-through window is shown
    "seethrough_place": (None, "place", 0, 0),
    "seethrough_top": (True, "bool", 0, 0),     # the see-through window stays on top of other windows
    "spout_on": (False, "bool", 0, 0),          # Spout2 sends the pictures
    "spout_name": ("KaliburOfKuda", "text", 1, 200),    # the name other programs see it under
    "spout_straight": (False, "bool", 0, 0),    # send straight colours instead of premultiplied ones
    "hotkeys_on": (False, "bool", 0, 0),        # global hotkeys work (off until switched on)
    "hotkeys": (None, "map", 0, 40),            # {action: hotkey text} that differ from the defaults
    "remote_on": (False, "bool", 0, 0),         # other programs may drive it
    "remote_port": (47821, "int", 1024, 65535), # the port it listens on, on this computer only
    "panel_place": (None, "place", 0, 0),
}
FAR = 100000                                    # a window place further than this is not believed


def fit(key, value):
    """value made to fit setting `key`, or that setting's default."""
    default, kind, lowest, highest = SCHEMA[key]
    try:
        if kind == "text":
            return value[:highest] if isinstance(value, str) else default
        if kind == "bool":
            return value if isinstance(value, bool) else (bool(value) if value in (0, 1) else default)
        if kind == "int":
            if isinstance(value, bool):
                return default
            number = float(value)
            return min(max(int(round(number)), lowest), highest) if math.isfinite(number) else default
        if kind == "float":
            if isinstance(value, bool):
                return default
            number = float(value)
            return min(max(number, float(lowest)), float(highest)) if math.isfinite(number) else default
        if kind == "colour":
            return colour_text(parse_colour(value))
        if kind == "map":                       # {short text: text up to `highest` long}, or None for none
            if value is None:
                return None
            return {str(k)[:64]: str(v)[:highest] for k, v in list(dict(value).items())[:100]
                    if isinstance(k, str) and isinstance(v, str)}
        if kind == "place":
            if value is None:
                return None
            x, y = (int(v) for v in value)
            return [x, y] if abs(x) <= FAR and abs(y) <= FAR else None
    except (TypeError, ValueError, OverflowError):
        return default
    return default


class Settings:
    def __init__(self, path, save=True):
        self.path = Path(path)
        self.saving = bool(save)                    # False: change nothing on disk (the --check run)
        self.values = {key: spec[0] for key, spec in SCHEMA.items()}
        self.extra = {}                             # settings this version does not know: kept, written back
        self.notes = []                             # what happened while reading, in plain words
        self.load()

    def load(self):
        if not self.path.is_file():
            return
        try:
            found = json.loads(self.path.read_text(encoding="utf-8-sig"))
            if not isinstance(found, dict):
                raise ValueError("it is not a list of settings")
        except (OSError, ValueError) as e:
            self._set_aside(e)
            return
        for key, value in found.items():
            if key == "settings_version":
                continue
            if key in SCHEMA:
                self.values[key] = fit(key, value)
            else:
                self.extra[key] = value

    def _set_aside(self, why):
        broken = self.path.with_name("settings.broken.json")
        try:
            os.replace(self.path, broken)
            self.notes.append(f"The settings file could not be read ({why}), so it was kept as {broken.name} and the "
                              "usual settings are used.")
        except OSError:
            self.notes.append(f"The settings file could not be read ({why}); the usual settings are used.")

    def get(self, key):
        return self.values[key]

    def set(self, key, value):
        """Change one setting (made to fit) and save. Gives the value kept."""
        return self.update(**{key: value})[key]

    def update(self, **changes):
        for key, value in changes.items():
            if key not in SCHEMA:
                raise KeyError(f'There is no setting called "{key}".')
            self.values[key] = fit(key, value)
        self.save()
        return {key: self.values[key] for key in changes}

    def save(self):
        if not self.saving:
            return False
        data = {"settings_version": VERSION, **self.values, **self.extra}
        part = self.path.with_name(self.path.name + ".part")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            part.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(part, self.path)
            return True
        except OSError as e:
            self.notes.append(f"The settings could not be saved ({e}).")
            return False
