# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Mouth shapes from the voice's vowels. Hearing them needs numpy; the vowels' places and shares
need nothing but Python.

A vowel's mouth shape is put in two numbers (our own way of putting it):
- open: how far the mouth opens for it: 1 for "a" (as in "father"), about 0.55 for "e" and "o", 0.15 for "i"
  (as in "see") and "u" (as in "you");
- wide: how the lips are: 1 spread (as in "i"), 0 relaxed (as in "a"), -1 rounded (as in "u").

Hearing a vowel (VowelEar) is general speech science, written here from first principles:
1. the sound is brought down to about 12 000 samples a second (a smoothing filter, then every so many samples);
2. every 10 ms, the last 30 ms are lifted in the highs (pre-emphasis), tapered at both ends (a Hann window)
   and summed against themselves (autocorrelation);
3. linear prediction (the Levinson-Durbin recursion) gives the voice's resonances as the roots of a polynomial:
   the lowest two clear ones are the first two formants, F1 and F2;
4. F1 says how open the vowel is, F2 how far forward the tongue is (and with it, spread or rounded lips). The
   nearness of (F1, F2) to five vowels' typical ones, on a log scale, gives each vowel a share; open and wide are
   the shares' blend. A voice keeps all its formants higher or lower (a woman's are about 15 % above a man's),
   so the ear follows the middle of the voice it hears and moves the five vowels to match, slowly.
Only voiced, loud enough sound counts: a hiss such as "s" crosses zero too often, and has no steady pitch.
In between, the last vowel holds.
"""
import math

# Where each vowel's mouth is: (open, wide).
SHAPES = {"a": (1.0, 0.0), "e": (0.55, 0.6), "i": (0.15, 1.0), "o": (0.6, -0.7), "u": (0.15, -1.0)}
LETTERS = tuple(SHAPES)
SPREAD = 0.35           # how far a vowel's share reaches, in the shape space (open counted twice)

# Each vowel's typical first two formants (Hz), between a man's and a woman's: general phonetics (the classic
# measurements of spoken vowels put these about here).
FORMANTS = {"a": (780.0, 1250.0), "e": (550.0, 1950.0), "i": (300.0, 2400.0), "o": (550.0, 900.0),
            "u": (340.0, 1050.0)}
REACH = 0.18            # how far a vowel's share reaches, in natural-log units of frequency
ADAPT_FRAMES = 1000     # how many voiced 10 ms pieces the voice's middle is followed over (about 10 s of vowels)
MOST_SHIFT = 0.25       # the five vowels are moved at most this far (natural-log units: about 28 %)

RATE = 12000.0          # the rate the sound is looked at, in samples a second (about)
HOP = 0.010             # a look every 10 ms
WINDOW = 0.030          # at the last 30 ms
ORDER = 14              # how many past samples predict the next one (2 + the rate in kHz, a general rule)
QUIETEST = 0.004        # quieter than this (root-mean-square, about -48 dB below full scale) is not heard
MOST_CROSSINGS = 0.22   # more zero crossings than this, a sample, is a hiss, not a vowel
LEAST_PITCH = 0.35      # a voice repeats itself (pitch 60 to 420 Hz) at least this well


def shares(open_, wide):
    """How much of each vowel a mouth shape is: {letter: share}, the shares adding up to 1."""
    weights = {}
    for letter, (o, w) in SHAPES.items():
        d2 = (2.0 * (open_ - o)) ** 2 + (wide - w) ** 2
        weights[letter] = math.exp(-d2 / (2.0 * SPREAD * SPREAD))
    total = sum(weights.values()) or 1.0
    return {letter: value / total for letter, value in weights.items()}


def shape_of(letter):
    """(open, wide) for one of "a", "e", "i", "o", "u" (any letter case). ValueError for any other."""
    key = str(letter).strip().lower()
    if key not in SHAPES:
        raise ValueError(f'"{letter}" is not a vowel: the vowels are {", ".join(LETTERS)}.')
    return SHAPES[key]


def nearest(open_, wide):
    """The vowel whose shape is nearest."""
    s = shares(open_, wide)
    return max(s, key=s.get)


def _np():
    import numpy as np
    return np


def lowpass(np, cutoff, taps=33):
    """A smoothing filter: a windowed sinc (Hann window), `cutoff` as a share of the sample rate, summing to 1."""
    n = np.arange(taps) - (taps - 1) / 2.0
    h = np.sinc(2.0 * cutoff * n) * (0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(taps) / (taps - 1)))
    return h / h.sum()


def predictor(np, r, order):
    """Linear prediction from the autocorrelation r[0..order] (Levinson-Durbin): a[0..order] with a[0] = 1, so
    that x[n] + a[1] x[n-1] + ... + a[order] x[n-order] is as small as it can be. None if r[0] is 0."""
    if r[0] <= 0:
        return None
    a = np.zeros(order + 1)
    a[0] = 1.0
    err = r[0]
    for i in range(1, order + 1):
        k = -(r[i] + np.dot(a[1:i], r[i - 1:0:-1])) / err
        a[1:i] = a[1:i] + k * a[i - 1:0:-1]
        a[i] = k
        err *= 1.0 - k * k
        if err <= 0:
            return None
    return a


def formants(np, frame, rate, order=ORDER):
    """The first two formants (Hz) of a voiced stretch of sound, or None: the roots of its linear predictor that
    are clear resonances (narrower than 450 Hz) between 180 and 3800 Hz, the lowest for F1 (200 to 1100 Hz) and
    the next one up for F2 (600 to 3200 Hz)."""
    x = np.asarray(frame, dtype=np.float64)
    x = np.append(x[0], x[1:] - 0.94 * x[:-1])                    # lift the highs
    x = x * (0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(len(x)) / (len(x) - 1)))
    r = np.array([np.dot(x[:len(x) - k], x[k:]) for k in range(order + 1)])
    r[0] *= 1.0001                                                # a touch of noise keeps the sums steady
    a = predictor(np, r, order)
    if a is None:
        return None
    roots = np.roots(a)
    roots = roots[roots.imag > 1e-6]
    freq = np.angle(roots) * rate / (2.0 * np.pi)
    width = -np.log(np.maximum(np.abs(roots), 1e-9)) * rate / np.pi
    clear = sorted(float(f) for f, b in zip(freq, width) if 180.0 < f < 3800.0 and b < 450.0)
    f1 = next((f for f in clear if 200.0 <= f <= 1100.0), None)
    if f1 is None:
        return None
    f2 = next((f for f in clear if f >= max(f1 + 150.0, 600.0) and f <= 3200.0), None)
    if f2 is None:
        return None
    return f1, f2


def voiced(np, frame, rate):
    """Is this stretch of sound a vowel (loud enough, not a hiss, with a pitch)? The pitch: how well the sound
    matches itself shifted by one pitch period (60 to 420 Hz), each overlap's match scaled by its loudness."""
    x = np.asarray(frame, dtype=np.float64)
    x = x - x.mean()
    n = len(x)
    if math.sqrt(float(np.mean(x * x))) < QUIETEST:
        return False
    if float(np.mean(np.abs(np.diff(np.signbit(x).astype(np.int8))))) > MOST_CROSSINGS:
        return False
    lo, hi = max(int(rate / 420.0), 1), min(int(rate / 60.0), n - 8)
    if hi <= lo:
        return False
    size = 1 << (2 * n - 1).bit_length()
    spectrum = np.fft.rfft(x, size)
    r = np.fft.irfft(spectrum * np.conj(spectrum), size)[:hi + 1]     # r[lag]: the sound against itself
    e = np.cumsum(x * x)
    lags = np.arange(lo, hi + 1)
    head = e[n - 1 - lags]                                            # the overlap's loudness, at each end
    tail = e[n - 1] - e[lags - 1]
    match = r[lags] / np.sqrt(np.maximum(head * tail, 1e-30))
    return float(match.max()) >= LEAST_PITCH


class VowelEar:
    """Hears vowels in a voice: hear(samples) with each new stretch of sound (mono, -1 to 1, at `rate`); then
    `open` and `wide` are the mouth shape of the last vowel heard, `letter` its nearest vowel, `formants` its
    (F1, F2) in Hz and `heard` whether the last look found a vowel. Needs numpy."""

    def __init__(self, rate=48000):
        self.np = np = _np()
        self.rate = float(rate)
        self.step = max(1, int(round(self.rate / RATE)))             # keep every so many samples
        self.look_rate = self.rate / self.step
        self.taps = lowpass(np, 0.42 / self.step) if self.step > 1 else None
        self.hop = int(round(HOP * self.rate))
        self.need = int(round(WINDOW * self.rate)) + (len(self.taps) - 1 if self.taps is not None else 0)
        self.sound = np.zeros(0)
        self.fresh = 0                                              # samples since the last look
        self.recent = []                                            # the last few (F1, F2), for a median
        self.middle = [sum(math.log(f[0]) for f in FORMANTS.values()) / len(FORMANTS),
                       sum(math.log(f[1]) for f in FORMANTS.values()) / len(FORMANTS)]
        self.home = list(self.middle)                               # the five vowels' own middle
        self.open, self.wide = SHAPES["a"]
        self.letter = "a"
        self.formants = None
        self.heard = False
        self.looks = 0

    @property
    def shift(self):
        """How far the five vowels are moved to match this voice (natural-log units, the same for F1 and F2)."""
        d = 0.5 * ((self.middle[0] - self.home[0]) + (self.middle[1] - self.home[1]))
        return min(max(d, -MOST_SHIFT), MOST_SHIFT)

    def hear(self, samples):
        np = self.np
        x = np.asarray(samples, dtype=np.float64).ravel()
        if x.size == 0:
            return
        self.sound = np.concatenate([self.sound, x])[-(self.need + self.hop * 4):]
        self.fresh += x.size
        while self.fresh >= self.hop:
            self.fresh -= self.hop
            end = len(self.sound) - self.fresh
            if end >= self.need:
                self._look(self.sound[end - self.need:end])

    def _look(self, raw):
        np = self.np
        if self.taps is not None:
            frame = np.convolve(raw, self.taps, mode="valid")[::self.step]
        else:
            frame = raw
        self.looks += 1
        self.heard = False
        if not voiced(np, frame, self.look_rate):
            return
        found = formants(np, frame, self.look_rate)
        if found is None:
            return
        self.heard = True
        self.recent = (self.recent + [found])[-3:]
        f1 = sorted(f[0] for f in self.recent)[len(self.recent) // 2]
        f2 = sorted(f[1] for f in self.recent)[len(self.recent) // 2]
        self.formants = (f1, f2)
        k = 1.0 / ADAPT_FRAMES
        self.middle[0] += (math.log(f1) - self.middle[0]) * k
        self.middle[1] += (math.log(f2) - self.middle[1]) * k
        s = self.shares_of(f1, f2)
        open_ = sum(s[v] * SHAPES[v][0] for v in LETTERS)
        wide = sum(s[v] * SHAPES[v][1] for v in LETTERS)
        keep = math.exp(-HOP / 0.04)                                 # smoothed over about 40 ms
        self.open = self.open * keep + open_ * (1.0 - keep)
        self.wide = self.wide * keep + wide * (1.0 - keep)
        self.letter = max(s, key=s.get)

    def shares_of(self, f1, f2):
        """Each vowel's share of a sound with formants f1 and f2 (Hz), for this voice: {letter: share}."""
        shift = self.shift
        x, y = math.log(f1) - shift, math.log(f2) - shift
        weights = {}
        for letter, (p1, p2) in FORMANTS.items():
            d2 = (x - math.log(p1)) ** 2 + (y - math.log(p2)) ** 2
            weights[letter] = math.exp(-d2 / (2.0 * REACH * REACH))
        total = sum(weights.values())
        if total < 1e-12:                                            # far from every vowel: the nearest takes it
            near = min(FORMANTS, key=lambda v: (x - math.log(FORMANTS[v][0])) ** 2 +
                       (y - math.log(FORMANTS[v][1])) ** 2)
            return {v: (1.0 if v == near else 0.0) for v in LETTERS}
        return {v: w / total for v, w in weights.items()}
