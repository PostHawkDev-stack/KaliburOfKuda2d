# How it is built

Two programs share one folder. Each is a thin window over a package that has no windows in it, so either
package can be used by another program.

```
kalibur2d/          the engine: a rig in, moving pictures out            needs numpy and OpenCV
kalibur2d_app/      KaliburOfKuda's program: control window, outputs     adds tkinter
kaliburforge/       the maker: a drawing in, a rig out                   needs numpy and OpenCV
kaliburforge_app/   KaliburForge's window                                adds tkinter
workers/            the painting helper: runs the models                 runs in the maker's own Python
tools/              command-line tools                                   tests/   the checks
```

## The engine (`kalibur2d`)

A rig is one sheet of part pictures and `rig.json` (`docs/RIG_FORMAT.md`). Opening one:

1. `rig.py` reads and checks it. `mesh.py` lays a net of triangles over each part, only where the part is drawn.
2. `engine.py` works out, once, how every point of every net is carried: its shares of the three bones, how far
   it rides the head's turn, which sway swings it, and where the eyes, lids, mouth and jaw are.
3. For each picture, `engine.py` moves the points: her face (lids, irises, brows, mouth), her head's turn
   (`moves.turn`), what rides (ears), the bones (`moves.blend`), then what sways (two springs per sway, and a
   slow wind). `life.py` supplies the life of its own: breathing, blinks, a nod as she talks, the mouth from the
   voice, and the reactions.
4. `draw.py` draws the moved nets: on the graphics card through OpenGL (`gl.py`, our own small binding, on a
   thread of its own, read back as a picture), or by the processor (OpenCV) when the card cannot be used. Both
   give the same picture; a check holds them to it.

**The head's turn** is our own "fishbowl": inside an oval round her head, each point slides sideways as if
painted on a ball that turns, and the slide falls to nothing at the oval's edge. Her outline therefore stays
where it was drawn while her features turn within it. It is why a turn is kept to 10 degrees: past that, a flat
drawing would need a second view.

**What drives her** is a board of named dials (`dials.py`): `look_x`, `voice`, `speaking`, `turn_x` and so on.
Anything may write a dial, with a priority; the highest wins, and a writer that goes quiet is forgotten. The
mouse, the microphone, hotkeys, moods and other programs are all just writers of dials.

**A frame** is a numpy array, blue-green-red-alpha, with colour already multiplied by alpha (`frames.py`).

## KaliburOfKuda's program (`kalibur2d_app`)

`app.py` runs a steady picture rate on the window toolkit's timer (`frameloop.py`): read the inputs, move the
avatar on, draw, hand the frame to each output. Rigs open on a thread of their own (`loader.py`) so the window
never freezes. Inputs (`inputs/`): mouse, pretend voice, microphone with vowels, global hotkeys, other
programs over a local socket (`docs/REMOTE_CONTROL.md`). Outputs (`outputs/`): a window on a plain colour for
OBS's Window Capture, a see-through window, and Spout2. Settings are in `data/settings.json`.

## The maker (`kaliburforge`)

`forge.py` takes a character's job through its steps; `jobs.py` keeps the job's folder and everything that
happened in it; `pipeline.py` is the finishing as one call:

| Step | File | The plain way | The model's way |
|---|---|---|---|
| job sheet | `secretary.py` | the description cut into phrases | the secretary writes tags, looking at the sketch |
| drawing | `painter.py` | none: give a finished picture | the drawing model, held to the sketch by the sketch model |
| cut out | `cutout.py` | the background's colour flooded in from the top corners | the cut-out model settles patches ringed by her |
| find | `features.py` | eyes by their lashes, skin by its colour, mouth and brows as level strokes, hair by its tones | the secretary points; what it says is checked against what is seen |
| split | `layers.py` | who has which pixel; what parts hide filled by spreading colour inward | the drawing model repaints what her hair hides of her body |
| mouths | `mouths.py` | five open mouths drawn in her own colours | |
| movement | `rigger.py` | bones, shares, sways and the eyes' lids from where things were found | |
| pack | `packer.py` | one sheet, `rig.json`, a preview, `CREDITS.txt` | |

**The models run outside the programs.** The secretary is run by llama-server (`llama.py` starts it on this
computer only, asks it over a local socket, and stops it). The drawing and cut-out models need PyTorch and
other big libraries, so they run in a helper, `workers/paint_worker.py`, started with the maker's own Python
(`painter.py`); requests and answers pass as single lines of JSON, pictures as files. Neither KaliburOfKuda
nor KaliburForge ever loads a model library itself, and a check keeps it so. Models that share a graphics card
take turns (`forge.py`).

**The rules for every character** are kept in `secretary.py`, on every job sheet whoever wrote it
(`docs/ART_RULES.md`).

## The checks (`tests`)

`run_tests.py` runs each group in a process of its own and writes `logs/test_report.txt`. Nothing needs a
model, a graphics card, a microphone or a screen: the made-up test critter (`tests/support/critter.py`) is
drawn by code; a stand-in answers as llama-server does and another as the painting helper does; a stand-in
window toolkit is used where there is no screen. `tests/test_clean_room.py` checks the rules about what may
be shared.
