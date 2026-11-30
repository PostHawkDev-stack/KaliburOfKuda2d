# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Global hotkeys: keys that set off reactions, moods and more while another program (a game, OBS)
has the focus. Windows only. Needs nothing but Python.

- A hotkey is written the way people say it: "Ctrl+Alt+1", "Ctrl+Shift+F5", "Alt+Num7". parse() reads it
  (any letter case, any order of Ctrl, Alt, Shift and Win) and says plainly what is wrong with one it cannot
  read; tidy() writes it back the same way every time.
- Each action has at most one hotkey (ACTIONS lists them). Windows gives a hotkey to one program only, so one
  another program already uses is reported, and the others still work.
- Holding a key down does not repeat the action (Windows' "no repeat" flag).
- The keys are asked of Windows by a window that is never seen (outputs/win32.py, HotkeyWindow); a press
  arrives on the window thread, and the program does the action.
- Off until you switch them on, so KaliburOfKuda never takes a key you did not expect it to.
"""
import re

from . import Input

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
MODIFIERS = (("Ctrl", MOD_CONTROL), ("Alt", MOD_ALT), ("Shift", MOD_SHIFT), ("Win", MOD_WIN))
_MOD_WORDS = {"ctrl": MOD_CONTROL, "control": MOD_CONTROL, "alt": MOD_ALT, "shift": MOD_SHIFT, "win": MOD_WIN,
              "windows": MOD_WIN}


def _keys():
    """Key name (as written) -> Windows' number for it."""
    keys = {}
    for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        keys[c] = ord(c)
    for d in range(10):
        keys[str(d)] = 0x30 + d
        keys[f"Num{d}"] = 0x60 + d
    for n in range(1, 25):
        keys[f"F{n}"] = 0x6F + n
    keys.update({"Space": 0x20, "PageUp": 0x21, "PageDown": 0x22, "End": 0x23, "Home": 0x24, "Left": 0x25,
                 "Up": 0x26, "Right": 0x27, "Down": 0x28, "Insert": 0x2D, "Delete": 0x2E, "Pause": 0x13,
                 "Num*": 0x6A, "Num+": 0x6B, "Num-": 0x6D, "Num.": 0x6E, "Num/": 0x6F})
    return keys


KEYS = _keys()
_KEY_BY_LOWER = {name.lower(): name for name in KEYS}
_SAFE_ALONE = {f"F{n}" for n in range(13, 25)} | {f"Num{d}" for d in range(10)}


def parse(text):
    """'Ctrl+Alt+1' -> (modifiers, key number, tidy text). ValueError with plain words if it cannot be read.
    '' (nothing) is not a hotkey: ValueError too."""
    words = [w.strip() for w in re.split(r"\s*\+\s*(?=.)", str(text or "").strip()) if w.strip()]
    if not words:
        raise ValueError("No key given.")
    modifiers, key = 0, None
    for word in words:
        lower = word.lower()
        if lower in _MOD_WORDS:
            if modifiers & _MOD_WORDS[lower]:
                raise ValueError(f'"{word}" is written twice.')
            modifiers |= _MOD_WORDS[lower]
        elif lower in _KEY_BY_LOWER:
            if key is not None:
                raise ValueError(f'Only one key besides Ctrl, Alt, Shift and Win ("{key}" and "{word}").')
            key = _KEY_BY_LOWER[lower]
        else:
            raise ValueError(f'"{word}" is not a key KaliburOfKuda knows. Use a letter, a digit, F1 to F24, '
                             "Num0 to Num9, or Space, arrows (Left, Up...), Home, End, PageUp, PageDown, Insert, "
                             "Delete, Pause.")
    if key is None:
        raise ValueError("Ctrl, Alt, Shift and Win need a key with them (for example Ctrl+Alt+1).")
    if not modifiers and key not in _SAFE_ALONE:
        raise ValueError(f'"{key}" alone would stop that key working everywhere else. Add Ctrl, Alt or Shift '
                         "(F13 to F24 and the number pad's keys may be used alone).")
    return modifiers, KEYS[key], tidy_from(modifiers, key)


def tidy_from(modifiers, key):
    return "+".join([name for name, bit in MODIFIERS if modifiers & bit] + [key])


def tidy(text):
    """The hotkey written the usual way ("ctrl + alt+1" -> "Ctrl+Alt+1"), or "" if it is empty."""
    if not str(text or "").strip():
        return ""
    return parse(text)[2]


# What a hotkey can do: (action, words). The program knows how to do each one.
ACTIONS = (
    ("react:blink", "Blink"), ("react:wink", "Wink"), ("react:twitch", "Twitch"), ("react:curious", "Curious"),
    ("react:happy", "Happy"), ("react:flutter", "Flutter"),
    ("talk", "Test talking"), ("thinking", "Thinking on or off"),
    ("mood:none", "No mood"), ("mood:calm", "Mood: calm"), ("mood:cheerful", "Mood: cheerful"),
    ("mood:shy", "Mood: shy"), ("mood:curious", "Mood: curious"), ("mood:sleepy", "Mood: sleepy"),
    ("mood:excited", "Mood: excited"),
    ("mic", "Microphone on or off"), ("seethrough", "See-through window on or off"),
)
ACTION_WORDS = dict(ACTIONS)
DEFAULTS = {
    "react:blink": "Ctrl+Alt+1", "react:wink": "Ctrl+Alt+2", "react:twitch": "Ctrl+Alt+3",
    "react:curious": "Ctrl+Alt+4", "react:happy": "Ctrl+Alt+5", "react:flutter": "Ctrl+Alt+6",
    "talk": "Ctrl+Alt+T", "thinking": "Ctrl+Alt+K",
    "mood:none": "Ctrl+Shift+0", "mood:calm": "Ctrl+Shift+1", "mood:cheerful": "Ctrl+Shift+2",
    "mood:shy": "Ctrl+Shift+3", "mood:curious": "Ctrl+Shift+4", "mood:sleepy": "Ctrl+Shift+5",
    "mood:excited": "Ctrl+Shift+6", "mic": "Ctrl+Alt+M",
}


def windows_keys(on_press):
    from ..outputs.win32 import HotkeyWindow
    return HotkeyWindow(on_press)


class Hotkeys(Input):
    """The hotkeys: which key does what, asking Windows for them, and passing presses on to do(action)."""

    name = "hotkeys"
    label = "Hotkeys"

    def __init__(self, do=None, make=windows_keys, windows=None):
        import os
        self.do = do                        # do(action): the program does it
        self._make = make
        self._windows = (os.name == "nt") if windows is None else windows
        self.keys = dict(DEFAULTS)          # action -> hotkey text ("" for none)
        self.enabled = False                # (an Input that is never polled: presses arrive by themselves)
        self.owner = None                   # the never-seen window that holds the keys
        self.troubles = {}                  # action -> why its key could not be had
        self.presses = 0
        self._numbers = {}                  # hotkey number -> action

    @property
    def ready(self):
        return self._windows

    @property
    def problem(self):
        return "" if self._windows else "Global hotkeys need Windows."

    def set_keys(self, keys):
        """Use these hotkeys ({action: text}; actions not given keep theirs). Re-asks Windows if on. Gives back
        {action: why} for texts that cannot be read (those actions keep their old key)."""
        wrong = {}
        for action, text in dict(keys).items():
            if action not in ACTION_WORDS:
                continue
            try:
                self.keys[action] = tidy(text)
            except ValueError as e:
                wrong[action] = str(e)
        taken = {}
        for action, text in self.keys.items():
            if text:
                taken.setdefault(text, []).append(action)
        for text, actions in taken.items():
            for action in actions[1:]:
                wrong[action] = f"{text} is already used for \"{ACTION_WORDS[actions[0]]}\"."
                self.keys[action] = ""
        if self.enabled:
            self._ask_windows()
        return wrong

    def turn_on(self):
        if not self._windows:
            return False
        self.troubles = {}
        if self.owner is None:
            try:
                self.owner = self._make(self._pressed)
            except Exception as e:
                self.troubles = {"": f"Windows would not take hotkeys ({type(e).__name__}: {e})."}
                return False
        self.enabled = True
        self._ask_windows()
        return True

    def turn_off(self):
        self.enabled = False
        owner, self.owner = self.owner, None
        if owner is not None:
            owner.destroy()
        self._numbers = {}
        self.troubles = {}

    close = turn_off

    def _ask_windows(self):
        owner = self.owner
        for number in list(self._numbers):
            owner.unregister(number)
        self._numbers, self.troubles = {}, {}
        for number, (action, _) in enumerate(ACTIONS, start=1):
            text = self.keys.get(action, "")
            if not text:
                continue
            modifiers, key, _ = parse(text)
            why = owner.register(number, modifiers | MOD_NOREPEAT, key)
            if why:
                self.troubles[action] = f"{text}: {why}."
            else:
                self._numbers[number] = action

    def _pressed(self, number):
        action = self._numbers.get(number)
        if action is not None and self.do is not None:
            self.presses += 1
            self.do(action)

    def poll(self, now, dials):
        pass

    def words(self):
        """(text, colour) for the control window."""
        if not self._windows:
            return self.problem, "soft"
        if "" in self.troubles:
            return self.troubles[""], "bad"
        if not self.enabled:
            return "Off. Switch it on and the hotkeys work in any program.", "soft"
        if self.troubles:
            return ("These could not be had: " + "; ".join(self.troubles.values()) +
                    " Change them under \"Change hotkeys...\"."), "warn"
        return f"On: {len(self._numbers)} hotkeys work in any program.", "good"
