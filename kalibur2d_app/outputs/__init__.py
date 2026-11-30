# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Where the avatar's pictures go, so OBS (or anything else) can capture them.

    window.py       the output window: the avatar on a solid colour, for OBS's Window Capture with a
                    Chroma Key filter
    seethrough.py   a see-through window: only the avatar, no background to key out
    spout.py        Spout2: the picture straight from the graphics card, see-through
    win32.py        the Windows calls the see-through window and Spout2 stand on

An output is anything with these: name, label, ready and problem (False and why, when it cannot be used on this
computer), visible, show(frame) and close().
"""


class Output:
    name = "output"
    label = ""
    ready = True
    problem = ""
    visible = False

    def show(self, frame):
        """Show one frame (premultiplied BGRA, see kalibur2d/frames.py). Must not keep the frame: copy if needed."""

    def close(self):
        """Stop for good."""
