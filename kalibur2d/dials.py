# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Dials: every value that drives the avatar, by name. Needs nothing but Python.

A dial has a lowest, a resting and a highest setting: "look_x" goes from -1 (looking left) through 0 to 1
(looking right). Whatever drives the avatar writes dials: the mouse, the microphone, a button on the control
panel, and in later stages moods, hotkeys and other programs. The avatar reads each dial once a picture.

Several things may write the same dial at once (the mouse moves the eyes while another program says "look
left"). Our rule, kept simple and predictable:
  1. each writer (named by `by`) keeps at most one value per dial: writing again replaces its old one;
  2. of the "set" values, the one with the highest priority counts; on a tie, the newest;
  3. "add" values are then added on top (moods, in a later stage, will use these);
  4. the result is kept between the dial's lowest and highest setting;
  5. with no "set" value at all, the dial is at rest (plus any "add" values).
A value can be written for a while only (`hold`, in seconds). After that it no longer counts, so a program
that stops talking to KaliburOfKuda cannot leave the avatar stuck looking one way.
"""
import math
import time

# Who usually writes, and how much they count (a higher number wins). Any other number may be used too.
MOUSE = 10        # the mouse pointer
VOICE = 20        # the microphone, or the "Test talking" button
PANEL = 30        # the control panel: you
REMOTE = 40       # another program telling KaliburOfKuda what to do (a later stage)
MODES = ("set", "add")


class Dial:
    """One named value with its lowest, resting and highest setting, and a few words on what it does."""

    __slots__ = ("name", "lowest", "rest", "highest", "about")

    def __init__(self, name, lowest, rest, highest, about=""):
        if not name or not isinstance(name, str):
            raise ValueError("A dial needs a name.")
        lowest, rest, highest = float(lowest), float(rest), float(highest)
        if not (math.isfinite(lowest) and math.isfinite(highest) and lowest < highest and lowest <= rest <= highest):
            raise ValueError(f'The dial "{name}" needs its lowest setting below its highest, and its rest between them.')
        self.name, self.lowest, self.rest, self.highest, self.about = name, lowest, rest, highest, str(about)

    def clamp(self, value):
        return min(max(float(value), self.lowest), self.highest)

    def __repr__(self):
        return f"Dial({self.name!r}, {self.lowest:g}, {self.rest:g}, {self.highest:g})"


class DialBoard:
    """All of an avatar's dials, and what each writer last wrote to them."""

    def __init__(self, dials=(), clock=time.monotonic):
        self.clock = clock
        self._dials = {}
        self._writes = {}           # dial name -> {by: [mode, value, priority, order, until]}
        self._order = 0             # counts writes, so "the newest" is always clear
        for dial in dials:
            self.add(dial)

    # ---- which dials there are
    def add(self, dial):
        if not isinstance(dial, Dial):
            raise TypeError("DialBoard.add needs a Dial.")
        if dial.name in self._dials:
            raise ValueError(f'There is already a dial called "{dial.name}".')
        self._dials[dial.name] = dial
        self._writes[dial.name] = {}

    def __contains__(self, name):
        return name in self._dials

    def names(self):
        return list(self._dials)

    def dial(self, name):
        try:
            return self._dials[name]
        except KeyError:
            raise KeyError(f'There is no dial called "{name}". There are: {", ".join(self._dials) or "none"}.') from None

    # ---- writing
    def write(self, name, value, by, priority=0, mode="set", hold=None):
        """`by` writes `value` to the dial `name`. mode "set" (counts by priority) or "add" (added on top).
        hold: seconds the value counts for (None: until it is written again or released)."""
        self.dial(name)
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError(f'The dial "{name}" takes a number, not {value!r}.') from None
        if not math.isfinite(value):
            raise ValueError(f'The dial "{name}" takes an ordinary number, not {value!r}.')
        if mode not in MODES:
            raise ValueError(f'A dial is written with mode "set" or "add", not {mode!r}.')
        until = None
        if hold is not None:
            hold = float(hold)
            if not math.isfinite(hold) or hold < 0:
                raise ValueError("hold is a number of seconds, 0 or more.")
            until = self.clock() + hold
        self._order += 1
        self._writes[name][str(by)] = [mode, value, float(priority), self._order, until]

    def release(self, name, by):
        """Forget what `by` wrote to the dial `name` (it then rests, or follows another writer)."""
        self.dial(name)
        self._writes[name].pop(str(by), None)

    def release_all(self, by):
        """Forget everything `by` wrote, on every dial."""
        for writes in self._writes.values():
            writes.pop(str(by), None)

    # ---- reading
    def value(self, name):
        """The dial's value now, by the rule at the top of this file."""
        dial = self.dial(name)
        writes = self._writes[name]
        if not writes:
            return dial.rest
        now = None
        best = None                 # (priority, order, value) of the "set" that counts
        extra = 0.0
        for by, (mode, value, priority, order, until) in list(writes.items()):
            if until is not None:
                if now is None:
                    now = self.clock()
                if now >= until:
                    del writes[by]
                    continue
            if mode == "add":
                extra += value
            elif best is None or (priority, order) > best[:2]:
                best = (priority, order, value)
        base = dial.rest if best is None else best[2]
        return dial.clamp(base + extra)

    def values(self):
        return {name: self.value(name) for name in self._dials}

    def writers(self, name):
        """Who writes the dial now: [(by, mode, value, priority)], the one that counts most first."""
        self.value(name)                                    # drops values whose time is up
        rows = [(by, mode, value, priority, order) for by, (mode, value, priority, order, _) in self._writes[name].items()]
        rows.sort(key=lambda r: (r[1] != "set", -r[3], -r[4]))
        return [r[:4] for r in rows]
