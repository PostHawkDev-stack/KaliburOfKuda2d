# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The Rig2D engine: every part's places worked out for each picture, and drawn in order. Needs numpy (and
OpenCV when the processor draws instead of the graphics card).

Once, when a rig is opened: each part's picture is cut from the sheet and given a mesh (mesh.py); every place gets
its shares of the three bones (moves.py), how far along it hangs if its part sways, and what its eye, brow or
mouth does to it. All parts' places are kept in one long list, in drawing order.

Each picture, in this order:
1. update(dt): the engine's own life moves on (life.py: breathing, sway, blinks, the mouth and its vowels, the
   reactions); the head follows where it looks, a little behind the eyes (springs.py); hair and ears trail.
2. The face: each iris shifts inside its eye; a blink brings each lid down from under its lash to the eye's
   closing line and the lash with it; the brows rise or lower; the mouth's closed picture gives way to an open
   one (one vowel's picture leads at a time, changed quickly, as anime mouths do) and the jaw drops a little.
3. The head's turn (moves.turn): what lies on the head slides round its round shape, the outline staying put.
4. The bones: head, neck and chest move every place by its shares.
5. What hangs trails behind and settles: two springs for each sway, the second trailing the first, so a long
   lock bends rather than swinging like a board.
6. The places are scaled to the picture's size and drawn (draw.py), parts in order, each over what is there.

How the eyes work (our own way): an eye's white and iris are drawn first; the face is drawn over them with a
hole where the eye is, so an iris that looks aside slips under the face's skin with no mask needed; the lid, a
patch of her skin's colour the shape of the hole, is squashed flat under the lash while the eye is open and
grows down over the eye as it shuts; the lash rides its lower edge.
"""
import math
import random

import numpy as np

from . import draw, mesh, moves
from .dials import Dial
from .errors import RigError
from .life import REACTIONS, Life
from .springs import Spring

OWN_DIALS = (
    Dial("turn_x", -1.0, 0.0, 1.0, "the head turned aside: left (-1) to right (1), 10 degrees at most"),
    Dial("turn_y", -1.0, 0.0, 1.0, "the head turned up (-1) or down (1)"),
    Dial("tilt", -1.0, 0.0, 1.0, "the head leant toward a shoulder"),
    Dial("brows", -1.0, 0.0, 1.0, "the brows: lowered (-1) to raised (1)"),
    Dial("smile", -1.0, 0.0, 1.0, "the mouth's corners: down (-1) to up (1)"),
    Dial("lids", 0.0, 0.0, 1.0, "the eyelids: open (0) to shut (1)"),
)
HEAD_FOLLOWS = 0.7          # how much of where it looks the head takes on (the eyes do the rest)
EYES_LEAD = 0.55            # how much the eyes still look aside once the head has turned
SHAPE_FADE = 0.05           # seconds for one mouth picture to give way to another
LEAD_BY = 1.2               # a vowel takes the lead only when its share is this many times the leader's
YAW_LEVER = 0.16            # a full turn pulls hair as if the head had moved this many head widths
TILT_LEVER = 0.10
WIND = 0.10                 # what hangs drifts this much of its reach by itself


def _along(line, span, x):
    """A line given as evenly spaced samples across `span`, read at x (held at its ends beyond them)."""
    line = np.asarray(line, np.float64)
    t = np.clip((np.asarray(x, np.float64) - span[0]) / (span[1] - span[0]), 0.0, 1.0) * (len(line) - 1)
    i = np.minimum(t.astype(int), len(line) - 2)
    f = t - i
    return line[i] * (1 - f) + line[i + 1] * f


class Engine:
    """One rig at one size, moving. rig: rig.Rig; sheet: its sheet of pictures, BGRA (straight)."""

    reactions = ("blink", "wink") + REACTIONS
    own_dials = OWN_DIALS

    def __init__(self, rig, sheet, height=720, liveliness=1.0, seed=None, card=True):
        self.rig = rig
        cw, ch = rig.canvas
        self.scale = float(height) / ch
        self._size = (max(int(round(cw * self.scale)), 1), int(height))
        self.motion = float(liveliness)
        self.life = Life(random.Random(seed))
        self.values = {"voice": 0.0, "speaking": 0.0, "thinking": 0.0, "vowel_open": 1.0, "vowel_wide": 0.0,
                       "liveliness": self.motion}
        self.look = (0.0, 0.0)
        self.dials = {d.name: d.rest for d in OWN_DIALS}
        self._lead, self._shape_share = None, {}
        self._time = 0.0
        self._build(sheet)
        self._springs = {"yaw": Spring(9.0, 0.85), "pitch": Spring(9.0, 0.85), "tilt": Spring(7.0, 0.7),
                         "eye_x": Spring(26.0, 0.9), "eye_y": Spring(26.0, 0.9), "brows": Spring(16.0, 0.8)}
        self.places = self.rest.copy()
        self._pose(0.0)
        self.drawer, self.note = draw.best(self.sheet, self._size, card=card)
        self.kind = self.drawer.kind

    # ---- once: the rig made ready ------------------------------------------------------------------------------
    def _build(self, sheet):
        rig = self.rig
        sh, sw = sheet.shape[:2]
        head, body = rig.head, rig.body
        self.width = float(head["width"])
        self.centre = (float(head["centre"][0]), float(head["centre"][1]))
        self.half = (float(head["size"][0]), float(head["size"][1]))
        chin, collar = float(head["pivot"][1]), float(body["collar"][1])
        drop = max(collar - chin, 1.0) + 0.55 * self.width
        sways = {s["name"]: dict(s, parts=[]) for s in rig.sways}
        rest, uv, tris, weights, runs = [], [], [], [], []
        self.slices, at, drawn = {}, 0, 0
        shell, depth = [], []
        self.riders = []
        for part in sorted(rig.parts, key=lambda p: p.order):
            x, y, w, h = part.box
            if x + w > sw or y + h > sh:
                raise RigError(f'The part "{part.name}" lies outside the rig\'s sheet of pictures.')
            places, triangles = mesh.lattice(sheet[y:y + h, x:x + w, 3], part.cell)
            n = len(places)
            self.slices[part.name] = slice(at, at + n)
            if not n:
                continue
            canvas = places.astype(np.float64) + part.at
            rest.append(canvas)
            uv.append((places + (x, y)) / (sw, sh))
            tris.append(triangles + at)
            runs.append((drawn, drawn + len(triangles)))
            drawn += len(triangles)
            weights.append(moves.shares(part.carry, canvas, chin, collar, drop))
            riding = part.ride is not None and part.shell > 0
            shell.append(np.full(n, 0.0 if riding else part.shell))
            depth.append(np.full(n, part.depth))
            if riding:
                self.riders.append((slice(at, at + n), part.ride, part.shell))
            if part.sway:
                sways[part.sway]["parts"].append((slice(at, at + n), part.carry))
            at += n
        if not rest:
            raise RigError("This rig's parts have nothing drawn in them.")
        self.rest = np.concatenate(rest)
        self.count = len(self.rest)
        self.weights = np.concatenate(weights)
        shell, self.depth = np.concatenate(shell), np.concatenate(depth)
        self.turning = np.nonzero(shell > 0)[0]
        self.turn_half = np.stack([shell[self.turning] * self.half[0], shell[self.turning] * self.half[1]], 1)
        self.deep = np.nonzero(self.depth != 0)[0]
        self.alpha = np.ones(self.count, np.float32)
        self.sheet = draw.Sheet(sheet, np.concatenate(uv), np.concatenate(tris), runs)
        # what hangs
        self.sways = []
        for sway in sways.values():
            index, share, on_body = [], [], False
            for sl, carry in sway["parts"]:
                h = moves.hang(self.rest[sl, 1], sway["from"], sway["to"])
                index.append(np.arange(sl.start, sl.stop))
                share.append(h)
                on_body = on_body or carry == "body"
            if not index:
                continue
            index, share = np.concatenate(index), np.concatenate(share)
            moving = share > 0
            quick = sway["quick"]
            self.sways.append({"name": sway["name"], "index": index[moving], "h": share[moving],
                               "reach": sway["reach"], "body": on_body, "up": sway["to"] < sway["from"],
                               "first": Spring(quick, sway["settle"]), "second": Spring(quick * 0.6, sway["settle"]),
                               "phase": self.life.rng.uniform(0, 2 * math.pi), "started": False})
        # the eyes
        self.eyes = []
        for eye in rig.eyes:
            span = eye["span"]
            made = {"side": eye["side"], "reach": eye["reach"]}
            if "iris" in eye:
                made["iris"] = self.slices[eye["iris"]]
            if "lid" in eye:
                sl = self.slices[eye["lid"]]
                top = _along(eye["top"], span, self.rest[sl, 0])
                made["lid"] = (sl, top, self.rest[sl, 1] - top)
            if "lash" in eye:
                sl = self.slices[eye["lash"]]
                x = self.rest[sl, 0]
                made["lash"] = (sl, _along(eye["close"], span, x) - _along(eye["top"], span, x))
            self.eyes.append(made)
        # the brows
        self.brows = []
        for brow in rig.brows:
            sl = self.slices[brow["part"]]
            if sl.stop == sl.start:
                continue
            x = self.rest[sl, 0]
            inner = (x - x.min()) / max(x.max() - x.min(), 1.0)
            self.brows.append((sl, brow["lift"], inner if brow["side"] == "l" else 1.0 - inner))
        # the mouth
        self.mouth = None
        if rig.mouth:
            m = rig.mouth
            closed = self.slices[m["closed"]]
            xs = self.rest[closed, 0] if closed.stop > closed.start else np.array([m["centre"] - 1, m["centre"] + 1])
            half = max(float(xs.max() - xs.min()) / 2, 1.0)
            shapes = {}
            for letter, name in m["shapes"].items():
                sl = self.slices[name]
                shapes[letter] = (sl, self.rest[sl, 1] - m["line"])
            self.mouth = {"closed": closed, "shapes": shapes, "line": m["line"], "centre": m["centre"],
                          "open_at": m["open_at"], "half": half, "jaw": m["jaw"]}
            self._shape_share = {letter: 0.0 for letter in shapes}
            # the jaw: what is on the face below the mouth's line drops a little as it opens
            self.jaw = []
            if m["jaw"] > 0:
                low = chin + 0.04 * self.width
                for part in rig.parts:
                    if part.role == "face" or part.name == m["closed"] or part.name in m["shapes"].values():
                        sl = self.slices[part.name]
                        g = moves.smooth((self.rest[sl, 1] - m["line"]) / max(low - m["line"], 1.0))
                        u = (self.rest[sl, 0] - self.centre[0]) / self.half[0]
                        self.jaw.append((sl, g * np.clip(1.0 - u * u, 0.0, 1.0)))
        self._head_pivot = (float(head["pivot"][0]), float(head["pivot"][1]))
        self._collar = (float(body["collar"][0]), float(body["collar"][1]))
        self._base = (float(body["base"][0]), float(body["base"][1]))

    # ---- the contract every engine keeps -----------------------------------------------------------------------
    @property
    def size(self):
        return self._size

    def face_point(self):
        return self.centre[0] * self.scale, self.centre[1] * self.scale

    def set_speaking(self, on):
        self.values["speaking"] = 1.0 if on else 0.0

    def set_thinking(self, on):
        self.values["thinking"] = 1.0 if on else 0.0

    def set_voice_level(self, level):
        self.values["voice"] = min(max(float(level), 0.0), 1.0)

    def set_vowel(self, open_, wide):
        self.values["vowel_open"] = min(max(float(open_), 0.0), 1.0)
        self.values["vowel_wide"] = min(max(float(wide), -1.0), 1.0)

    def set_look(self, x, y):
        self.look = (min(max(float(x), -1.0), 1.0), min(max(float(y), -1.0), 1.0))

    def set_dials(self, values):
        for name, value in values.items():
            if name in self.dials:
                self.dials[name] = float(value)

    def trigger(self, what):
        if what not in self.reactions:
            raise ValueError(f'"{what}" is not one of its reactions.')
        self.life.trigger(what)

    def update(self, dt):
        dt = max(float(dt), 0.0)
        self.values["liveliness"] = self.motion
        self.life.update(dt, self.values)
        self._pose(dt)

    def render(self):
        return self.drawer.draw(self.places * self.scale, self.alpha)

    def close(self):
        self.drawer.close()

    # ---- each picture ------------------------------------------------------------------------------------------
    def _pose(self, dt):
        v, d, s = self.values, self.dials, self._springs
        self._time += dt
        life = v.get("life", self.motion)
        think = 1.0 if v.get("thinking", 0.0) >= 0.5 else 0.0
        lx = self.look[0] + 0.45 * think
        ly = self.look[1] - 0.5 * think
        curious, happy = v.get("curious", 0.0), v.get("happy", 0.0)
        yaw_s = s["yaw"].step(float(np.clip(d["turn_x"] + HEAD_FOLLOWS * lx, -1, 1)), dt)
        pitch_s = s["pitch"].step(float(np.clip(d["turn_y"] + HEAD_FOLLOWS * ly + 0.35 * v.get("nod", 0.0), -1, 1)),
                                  dt)
        tilt_s = s["tilt"].step(float(np.clip(d["tilt"] - 0.5 * think + 0.75 * curious, -1.2, 1.2)), dt)
        eye_x = s["eye_x"].step(float(np.clip(lx * (1 + EYES_LEAD) - yaw_s, -1, 1)), dt)
        eye_y = s["eye_y"].step(float(np.clip(ly * (1 + EYES_LEAD) - pitch_s, -1, 1)), dt)
        brows = s["brows"].step(float(np.clip(d["brows"] + 0.6 * curious + 0.4 * happy, -1, 1)), dt)
        yaw, pitch = moves.YAW_MOST * yaw_s, moves.PITCH_MOST * pitch_s
        sway, breath = v.get("sway", 0.0), v.get("breath", 0.0)
        W = self.width

        P = self.rest.copy()
        # the face
        for eye, shut in zip(self.eyes, self._shut(v, d)):
            if "iris" in eye:
                P[eye["iris"]] += (eye_x * eye["reach"][0], eye_y * eye["reach"][1])
            if "lid" in eye:
                sl, top, below = eye["lid"]
                P[sl, 1] = top + shut * below
            if "lash" in eye:
                sl, fall = eye["lash"]
                P[sl, 1] += shut * fall
        for sl, lift, inner in self.brows:
            # raised: the whole brow, its inner end a little more; lowered: its inner end most (a frown)
            P[sl, 1] -= lift * brows * ((0.8 + 0.2 * inner) if brows >= 0 else (0.5 + 0.9 * inner))
        if self.mouth:
            self._mouth(P, v, d, dt)
        # the head's turn
        if len(self.turning) and (yaw or pitch):
            P[self.turning] = _turned(P[self.turning], self.centre, self.turn_half, yaw, pitch)
        for sl, anchor, shell in self.riders:
            P[sl] += moves.turn_of(anchor, self.centre, self.half, shell, yaw, pitch)
        if len(self.deep):
            P[self.deep] += self.depth[self.deep, None] * (W * math.sin(yaw), W * math.sin(pitch))
        # the bones
        # the chest turns and stretches about the bottom of the drawing, so her lower edge never leaves the frame:
        # a breath lifts her shoulders a little, a happy bounce more
        chest = moves.own_move(self._base, roll=0.5 * sway + 0.5 * yaw_s + 0.8 * curious,
                               stretch=(1.0, 1.0 + 0.006 * breath + 0.02 * happy))
        neck = moves.after(chest, moves.own_move(self._collar, roll=0.3 * moves.TILT_MOST * tilt_s + 1.0 * yaw_s))
        head = moves.after(neck, moves.own_move(self._head_pivot, roll=0.7 * moves.TILT_MOST * tilt_s + 1.0 * sway,
                                                shift=(0.02 * W * yaw_s, 0.012 * W * pitch_s)))
        P = moves.blend(P, (head, neck, chest), self.weights)
        # what hangs
        anchor_head = head[:, :2] @ self.centre + head[:, 2]
        anchor_body = chest[:, :2] @ self._collar + chest[:, 2]
        pull = W * (YAW_LEVER * yaw_s + TILT_LEVER * tilt_s)
        twitch, flutter = v.get("twitch", 0.0), v.get("flutter", 0.0)
        for i, sw in enumerate(self.sways):
            anchor = (anchor_body[0] if sw["body"] else anchor_head[0] + pull)
            if not sw["started"]:
                sw["first"].x = sw["second"].x = anchor
                sw["started"] = True
            first = sw["first"].step(anchor, dt)
            second = sw["second"].step(first, dt)
            reach = sw["reach"]
            a = float(np.clip(first - anchor, -reach, reach))
            b = float(np.clip(second - first, -reach, reach))
            a += reach * WIND * life * math.sin(2 * math.pi * self._time / 5.3 + sw["phase"])
            if sw["up"]:                                    # an ear: it also twitches and flutters
                a += reach * (twitch * (1 if i % 2 else -1) + 0.8 * flutter)
            h = sw["h"]
            P[sw["index"], 0] += a * h + b * h * h
        self.places = P
        self.pose = {"yaw": yaw, "pitch": pitch, "tilt": tilt_s, "eye": (eye_x, eye_y)}

    def _shut(self, v, d):
        """How shut each eye is, 0 to 1, in the rig's order of eyes."""
        out = []
        for eye in self.eyes:
            blink = v.get("blink_left" if eye["side"] == "l" else "blink_right", 0.0)
            out.append(1.0 - (1.0 - min(max(blink, 0.0), 1.0)) * (1.0 - min(max(d["lids"], 0.0), 1.0)))
        return out

    def _mouth(self, P, v, d, dt):
        m = self.mouth
        opening = min(max(v.get("mouth", 0.0), 0.0), 1.0)
        o = float(moves.smooth(opening / m["open_at"])) if m["shapes"] else 0.0
        # which vowel's picture leads
        shares = {k: v.get(f"vowel_{k}", 0.0) for k in m["shapes"]}
        if shares:
            best = max(shares, key=shares.get)
            if self._lead is None or (best != self._lead and shares[best] > LEAD_BY * shares.get(self._lead, 0.0)):
                self._lead = best
            step = 1.0 if dt <= 0 else min(dt / SHAPE_FADE, 1.0)
            for k in self._shape_share:
                aim = 1.0 if k == self._lead else 0.0
                self._shape_share[k] += (aim - self._shape_share[k]) * step
            total = sum(self._shape_share.values()) or 1.0
            squash = 0.3 + 0.7 * min(opening / 0.6, 1.0)        # barely open: drawn low and flat
            for k, (sl, below) in m["shapes"].items():
                self.alpha[sl] = o * self._shape_share[k] / total
                P[sl, 1] = m["line"] + below * squash
        self.alpha[m["closed"]] = 1.0 - o
        smile = d["smile"]
        if smile:
            for sl in [m["closed"]] + [sl for sl, _ in m["shapes"].values()]:
                u = (P[sl, 0] - m["centre"]) / m["half"]
                P[sl, 1] -= smile * 0.22 * m["half"] * u * u
        if o > 0:
            for sl, g in self.jaw:
                P[sl, 1] += m["jaw"] * o * min(opening / 0.6, 1.0) * g


def _turned(places, centre, half, yaw, pitch):
    """moves.turn for places that each have their own half-width and half-height (half: n x 2)."""
    out = places.copy()
    u = (out[:, 0] - centre[0]) / half[:, 0]
    v = (out[:, 1] - centre[1]) / half[:, 1]
    inside = u * u + v * v < 1.0
    if not inside.any():
        return out
    u, v, hw, hh = u[inside], v[inside], half[inside, 0], half[inside, 1]
    h = np.sqrt(np.maximum(1.0 - v * v, 1e-12))
    A = np.arcsin(np.clip(u / h, -1.0, 1.0))
    A = A + yaw * (1.0 - (2.0 * A / math.pi) ** 2)
    u2 = h * np.sin(A)
    k = np.sqrt(np.maximum(1.0 - u2 * u2, 1e-12))
    B = np.arcsin(np.clip(v / k, -1.0, 1.0))
    B = B + pitch * (1.0 - (2.0 * B / math.pi) ** 2)
    out[inside, 0] = centre[0] + u2 * hw
    out[inside, 1] = centre[1] + k * np.sin(B) * hh
    return out
