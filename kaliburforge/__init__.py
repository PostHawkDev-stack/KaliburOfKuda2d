# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""KaliburForge: the maker. It turns one drawing of a character into a rig KaliburOfKuda 2D can run.

The steps, each of which leaves its work in the character's job folder so it can be looked at and done again:

    1. you give a sketch (or a finished drawing) and a description;
    2. the secretary (a small model that reads pictures and words) writes the job sheet;
    3. the brain (an image model) draws the character from the sketch and the job sheet;
       GATE 1: you look at the drawing, and approve it or send it back with a note;
    4. the drawing is cut from its background, its parts are found and split into layers, what the layers hide
       of each other is painted in, her mouth shapes and eyelids are drawn, and how she moves is worked out;
       GATE 2: you try her out, and approve her or send her back with a note;
    5. everything is packed into rigs/<her name>/, ready to open in KaliburOfKuda.

No model is part of KaliburForge: each is a file you download yourself and point the Forge at (docs/FORGE.md).
Without any model, a finished drawing can still be made into a rig: every model step has a plain way of our own
behind it (and says so when it is used).

What is where (none of it opens a window):
    jobs.py        a character's job folder: its job sheet, its steps, the two gates
    cutout.py      the character cut from its background
    features.py    finding her eyes, face, mouth, brows, hair and ears in the drawing
    layers.py      the drawing split into parts, with what each hides painted in
    mouths.py      her open mouths and her eyelids, drawn to match her
    rigger.py      how she moves: the head's frame, what carries what, what sways
    packer.py      the parts packed onto one sheet and written as a rig
    pipeline.py    step 4 and 5 as one call, used by the window and by tools/make_character.py
    cards.py       this computer's graphics cards, and which suits which model
    llama.py       llama-server (the program that runs the secretary) started, asked and stopped
    secretary.py   what the secretary is asked and how its answers are read
    painter.py     the painting helper (workers/paint_worker.py) started, asked and stopped
    setup.py       what the maker needs and whether this computer has it, in plain words
"""
from kalibur2d import __version__  # noqa: F401  (one version for the whole of KaliburOfKuda 2D)
