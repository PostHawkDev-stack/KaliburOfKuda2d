# KaliburOfKuda 2D

A free 2D avatar engine for streamers, with its own maker.

- **KaliburOfKuda 2D** is the engine and its program: it opens a character (a "rig"), moves her, and hands her
  picture to OBS, or to any other program that reads Spout2 or captures a window. She looks where the mouse goes, blinks, breathes, talks with your
  microphone (her mouth takes the shape of the vowels it hears), turns her head up to 10 degrees, and her hair
  and ears sway.
- **KaliburForge** is the maker: it takes **one drawing** of a character, facing front, and makes the rig. It
  cuts her out, finds her eyes, mouth, face and hair, splits her into parts, paints in what the parts hide,
  draws her open mouths, and works out how she moves. You decide at two gates: once on her drawing, once on her
  rig.

![Makiyama, the default character, blinking and talking in KaliburOfKuda 2D](docs/makiyama.gif)

*Makiyama, the default character, moving in KaliburOfKuda 2D with "Test talking" pressed (no microphone, no
sound). She was made from one drawing by KaliburForge. AI-generated character art: her
`default/Makiyama/CREDITS.txt` says how she was made.*

Everything here is our own code under the MIT licence (see `LICENSE` and `PROVENANCE.md`): a free alternative
to commercial avatar programs such as Live2D, made from nothing of theirs.

This is version **0.1.0a28**, an early build. `docs/BUILD_LOG.md` says what has been proven and what has not.

## What comes with it, and what does not

| Comes with it | Does not come with it |
|---|---|
| The engine (`kalibur2d`) and its program (`kalibur2d_app`) | Any AI model |
| KaliburForge (`kaliburforge`, `kaliburforge_app`) | Any model library (PyTorch and the rest) |
| The checks (`tests`: 212 of them) | Anyone's art, except the one default character (`default\`), who carries her own credits |

KaliburForge works **without any AI model**: give it a finished drawing and its own ways make the rig. Three
kinds of model can be added to do more (write a job sheet from your description, draw her from your sketch,
cut her out and paint under her hair more finely). You download those yourself; `TESTED_ON.md` lists the ones
it was built with and the computer they ran on, and `THIRD_PARTY.md` whose they are.

## Starting (Windows)

1. Have Python 3.11 or newer (https://www.python.org/downloads/, tick "Add python.exe to PATH"). Any of 3.11 to
   3.14 runs it; if you are installing one now, take 3.12, which is the one the .bat files name when they find
   no Python and the one the maker's own set-up likes best. It needs numpy
   and OpenCV: `python -m pip install numpy opencv-python-headless`. For the microphone add `soundcard`; for
   Spout2 add `SpoutGL`.
2. Double-click **Run the tests.bat**. It checks everything on your computer and says in plain words how it
   went. (The .bat files look for a Python that has what is needed; you do not have to pick one.)
3. Double-click **Start KaliburOfKuda.bat**. With no rig chosen yet it opens the default character, Makiyama
   (`default\Makiyama\`; her `CREDITS.txt` says how she was made). **Make the test critter.bat** writes a
   second, made-up character drawn by code to `rigs\test-critter`, to try **Choose rig folder...** with.
4. To show her in OBS, see "Showing her in OBS" below.
5. To make your own character, double-click **Start KaliburForge.bat** (or press **Make a character...** in
   KaliburOfKuda). `docs/FORGE.md` walks through it.

On other systems: `python3 run_tests.py`, `python3 -m kalibur2d_app`, `python3 -m kaliburforge_app`. The
see-through window, Spout2 and global hotkeys are Windows only.

## Showing her in OBS

Three ways, all in KaliburOfKuda's window:

- **Spout2** (best: her edges stay soft and nothing has to be keyed out). OBS does not read Spout2 by itself;
  it needs the free Spout2 plugin for OBS by Off World Live. On that project's GitHub page open **Releases**
  (not the green "Code" button, which gives the plugin's source code and installs nothing), take the release
  made for your version of OBS, and run its installer with OBS closed. Then switch **Send** on under SPOUT2 in
  KaliburOfKuda, and in OBS add a source of the kind **Spout2 Capture**, choose the sender **KaliburOfKuda**,
  and set **Composite mode** to **Premultiplied Alpha**. If the source stays empty on a computer with two
  graphics cards, make OBS run on the card your screen is plugged into (Windows Settings, System, Display,
  Graphics). Needs `SpoutGL` in the program's Python (step 1).
- **The output window**: add a Window Capture of "KaliburOfKuda output" and a Chroma Key filter set to the
  background colour.
- **The see-through window**: only the avatar, over your desktop, for a Display Capture or just to have her
  there.

## Showing her in PostHawk

PostHawk (https://github.com/PostHawkDev-stack/PostHawk) is a free AI streamer program by the same author. It can show a
KaliburOfKuda character on a stream and move her with the show: her mouth with the AI's voice, a thinking look
while it works on a reply, and her moods and emotes from what it says. Put the two folders side by side and
press **Open KaliburOfKuda** on PostHawk's Studio page; PostHawk's own guide has the rest. KaliburOfKuda needs
nothing of PostHawk's and runs without it.

## What a drawing needs

KaliburForge reads one picture, best at 1000 pixels or more on its shorter side (under 400 it is turned down):

- one character, **facing you**, head upright or nearly, from the head down to at least the chest;
- on **one plain colour** (white is best), with nothing else in the picture;
- eyes open, with **clear, dark upper lashes** (it finds her eyes by them);
- mouth closed, arms down, no hair or hand across her eyes or mouth.

Heavier line art and flat, bright colours (the look of manga and of games drawn that way) are read best.

## The rules for every character

These are built into KaliburForge and hold for anything made or shared with it (`docs/ART_RULES.md`):

- **No minors.** Tags for characters who are, or read as, minors are taken out of every job sheet. Its base
  list of words is sealed: if that list is edited, KaliburForge does not run until it is put back. (It reads
  words, not pictures, and it is open code: `docs/ART_RULES.md` says what that can and cannot do.) Beyond that,
  what you make is yours to decide. (The default character is an adult and is not sexualized.)
- **The rest is yours to answer for:** the right to every picture you bring in, real people's likenesses,
  other people's characters, and what a finished drawing shows. `docs/ART_RULES.md` says where the programs'
  part ends and yours begins.
- **AI-made art says so.** Each rig carries a `CREDITS.txt`: "AI-generated character art." where it is, who or
  what made her concept art, who brought it in, and, written by KaliburForge itself, every model it used on her.
  Keep that file with the character wherever she goes.

## What is yours and is never shared

`rigs\`, `jobs\`, `models\`, `BaseArt\`, `data\`, `logs\` and `python\` hold your characters, your art, your
models, your settings and your logs. They are listed in `.gitignore`, and the checks fail if one of them
is missing from that list. The programs delete none of it: a rig made again sets the one before it aside under
a name that says when. (Settings, job records and logs are kept up to date in place.)

## Reading on

| | |
|---|---|
| `docs/FORGE.md` | making a character, step by step; the models and where they go |
| `docs/ARCHITECTURE.md` | how the engine and the Forge are built |
| `docs/RIG_FORMAT.md` | Rig2D: what is in a rig's folder |
| `docs/REMOTE_CONTROL.md` | driving the avatar from another program |
| `docs/ART_RULES.md` | the rules for every character |
| `docs/ROADMAP.md` | what comes next, and what is known to be wrong |
| `docs/BUILD_LOG.md` | each version: what was built, what was proven |
| `docs/DEV_NOTES.md` | the research notes: the road from the first rig to this one, and each problem with its cause and fix |
| `TESTED_ON.md` | the hardware and models it was built with |
| `THIRD_PARTY.md` | what it uses that is someone else's, and their licences |
| `PROVENANCE.md` | where every file comes from |
