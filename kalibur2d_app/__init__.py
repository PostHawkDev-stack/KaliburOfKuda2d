# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""KaliburOfKuda's own program: a control window and an output window that OBS (or anything else) captures.

It uses the engine (the kalibur2d package) like any other program would, and needs numpy, OpenCV and tkinter
(Python's own window toolkit). Start it with "Start KaliburOfKuda.bat", or `python -m kalibur2d_app`.

    main.py            starting and closing: run()
    app.py             the program: App (what happens each picture)
    control_window.py  the control window (black, white text)
    outputs/           where the pictures go: the output window, a see-through window and Spout2
    inputs/            what drives the avatar: the mouse, a pretend voice, the microphone, hotkeys and other
                       programs
    frameloop.py       a steady picture rate on the window toolkit's timer
    loader.py          opening a rig on its own thread, so the windows never freeze
    display.py         turning frames into pictures the window toolkit can show
    settings.py        data/settings.json
    logbook.py         logs/kalibur.log
    screen.py          small Windows things: sharp windows, a finer timer, staying on screen
    theme.py           colours, letters and the flat buttons the windows are built from
    paths.py           where the program's own folders are
"""
