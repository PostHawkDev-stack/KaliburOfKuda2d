# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""KaliburOfKuda 2D's engine: it turns a rig (a folder with rig.json and one sheet of pictures) into moving
pictures. A rig is made by KaliburForge (the kaliburforge package) from one drawing of a character.

There are no windows in here, and nothing of any other program: KaliburOfKuda's own program (kalibur2d_app)
uses the engine like this, and so can anything else.

    from kalibur2d import Avatar
    avatar = Avatar.open("path/to/a/rig", height=720)
    avatar.dials.write("voice", 0.6, by="mic", priority=20)    # what drives it: dials (dials.py)
    avatar.trigger("blink")                                    # one-off reactions
    avatar.update(1 / 30)                                      # move on in time (seconds)
    frame = avatar.render()                                    # the picture: see frames.py

What is where:
    avatar.py      the avatar: one rig ready to draw, and the dials that drive it
    rig.py         Rig2D: a rig's folder read, checked and written (docs/RIG_FORMAT.md)
    mesh.py        the net of triangles each part is bent with
    moves.py       how places move: the head's turn, the three bones and their weights, what hangs and sways
    engine.py      the engine: every part's places worked out for each picture
    draw.py        drawing them: on the graphics card (OpenGL), or by the processor when that cannot be used
    gl.py          our own small binding to OpenGL, through Python's ctypes
    life.py        the engine's own life: breathing, sway, blinks, the mouth and its vowels, reactions
    moods.py       moods: a named way of being that lasts until another is chosen
    dials.py       dials: every value that drives the avatar, by name
    springs.py     springs: follow-through and overshoot
    speech.py      from loudness to "is it speaking?"
    vowels.py      mouth shapes from the voice's vowels
    frames.py      what a frame is (premultiplied BGRA), and colours
    imaging.py     reading and writing pictures
    errors.py      RigError: a rig that cannot be used, in plain words
"""
__version__ = "0.1.0a21"
NAME = "KaliburOfKuda 2D"
STAGE = ("the first build of the 2D engine: Rig2D rigs made by KaliburForge from one drawing, a head that turns up "
         "to 10 degrees, eyes that look and blink, a mouth that talks, hair and ears that sway")
__all__ = ["Avatar", "RigInfo", "STANDARD_DIALS", "Dial", "DialBoard", "RigError", "__version__", "STAGE", "NAME"]

from .dials import Dial, DialBoard  # noqa: E402
from .errors import RigError  # noqa: E402


def __getattr__(name):
    if name in ("Avatar", "RigInfo", "STANDARD_DIALS"):     # the avatar is brought in only when asked for
        from . import avatar
        return getattr(avatar, name)
    raise AttributeError(name)
