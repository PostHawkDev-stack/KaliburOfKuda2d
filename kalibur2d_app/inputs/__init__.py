# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""What drives the avatar. Each input writes the avatar's dials (kalibur2d/dials.py) once a picture.

    mouse.py           the avatar looks toward the mouse pointer
    pretend_voice.py   "Test talking": a pretend voice, so you can see it talk
    microphone.py      your microphone moves the mouth, and shapes it by its vowels
    hotkeys.py         keys that change its mood or set off a reaction, in any program
    remote.py          other programs (a streaming tool, a chat bot, a game) drive it

An input is anything with these: name (written as the dials' `by`), label (plain words), ready and problem
(False and why, when it cannot be used on this computer), enabled, poll(now, dials) and stop(dials).
"""


class Input:
    """Something that drives the avatar by writing its dials."""

    name = "input"              # the `by` it writes the dials with
    label = ""                  # what it is, in plain words
    ready = True                # False: it cannot be used here; `problem` says why
    problem = ""
    enabled = True

    def poll(self, now, dials):
        """Write the dials for this moment (now: seconds, from time.monotonic())."""

    def stop(self, dials):
        """Stop driving: forget everything it wrote."""
        dials.release_all(self.name)
