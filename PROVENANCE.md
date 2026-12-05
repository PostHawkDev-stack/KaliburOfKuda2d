# Where every file comes from

KaliburOfKuda 2D is a clean-room project: every line in it was written for KaliburOfKuda and is given under
the MIT licence (`LICENSE`).

## What that means here

- **Nothing of another avatar program is in it.** No code, file format, name of a setting, sample or document
  of Live2D Cubism, Inochi2D or any other avatar program was read, used or followed to write it. The rig
  format (Rig2D), the head's turn, the way eyes blink and mouths open, and the way a drawing is split into
  parts are our own, worked out in this project. `tests/test_clean_room.py` keeps their words out of the code.
- **No code was taken from anywhere.** Not from a library, a question-and-answer site, a paste or another
  project. Where a library is used, it is called the way its own documents show, and only its public calls.
- **No model and no model library is shared, and no art but the one default character** (her own files, and
  one short moving picture of her for the README, `docs/makiyama.gif`)**.** `THIRD_PARTY.md`
  lists what the programs use that is someone else's; each of those is installed or downloaded by the person
  using it. The default character (`default/<her name>/`, once the owner has put her there) is the owner's own,
  shared on purpose, with her `CREDITS.txt` beside her saying how she was made.
- **This is a new project, not a continuation.** KaliburOfKuda V5 (3D) was closed. Only the files listed below
  as carried over came with it, each named and each our own code from the earlier versions; nothing else of
  V3, V4 or V5 is here, and none of their rigs or art.

## What was read while writing it

Read for facts, never for code:

- The owner's own earlier maker (called Ishtar Forge) was looked at to see how she already starts llama-server
  and which programs are on her computer. Nothing of it was copied; its settings and keys were not read.
- Each model's own page, for how it is meant to be asked: Qwen3-VL (pointing at things in a picture gives
  boxes in numbers from 0 to 1000), Animagine XL 4.0 (its tags, their order and its settings), xinsir's
  anime-painter (what a sketch must look like), SAM 2.1 (boxes in, masks out).
- The documents of llama.cpp's server, of diffusers (opening a single model file with its settings beside it),
  of transformers (the SAM 2 classes) and of PyTorch (which build still runs on older NVIDIA cards).

## The owner's standing rules, kept by the checks

- Every code file begins with the line saying whose it is.
- The rules for every character (`docs/ART_RULES.md`): no minors; AI-made art says so.
- What is hers (`rigs`, `jobs`, `models`, `BaseArt`, `data`, `logs`, `python`) is never shared, and nothing the
  programs make is deleted or written over.

## Every shared file

| File | Where it comes from |
|---|---|
| `.gitattributes` | Written new for KaliburOfKuda 2D (0.1.0a21): tells git to keep every file byte for byte. |
| `.gitignore` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `Check the maker.bat` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `LICENSE` | The MIT licence's own text, with our copyright line. Carried over from V5. |
| `Make the default character.bat` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `Make the test critter.bat` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `PROVENANCE.md` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `README.md` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `Run the tests.bat` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `Set up the maker.bat` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `Start KaliburForge.bat` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `Start KaliburOfKuda.bat` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `TESTED_ON.md` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `THIRD_PARTY.md` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `docs/ARCHITECTURE.md` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `docs/ART_RULES.md` | The rules from V5, rewritten for this project. |
| `docs/BUILD_LOG.md` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `docs/DEV_NOTES.md` | Written new for KaliburOfKuda 2D (0.1.0a23), from the build logs of this and the earlier versions. |
| `docs/FORGE.md` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `docs/REMOTE_CONTROL.md` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code (written for V3). |
| `docs/makiyama.gif` | The default character moving in KaliburOfKuda 2D: recorded and made into a GIF by the owner on her own computer (2026-12-05), shared on purpose for the README (0.1.0a28). Not code. Her art is AI-generated; `default/Makiyama/CREDITS.txt` says how she was made. |
| `docs/RIG_FORMAT.md` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `docs/ROADMAP.md` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kalibur2d/__init__.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kalibur2d/avatar.py` | Written new for KaliburOfKuda 2D (0.1.0a1) (the avatar's shape, dials in and pictures out, follows V5's own). |
| `kalibur2d/dials.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d/draw.py` | Written new for KaliburOfKuda 2D (0.1.0a1): our own drawing of bent pictures, on the graphics card and by the processor. |
| `kalibur2d/engine.py` | Written new for KaliburOfKuda 2D (0.1.0a1): our own engine for Rig2D. |
| `kalibur2d/errors.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d/frames.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d/gl.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code (our own OpenGL binding, written for V4); blending calls and constants added for 2D. |
| `kalibur2d/imaging.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kalibur2d/life.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code (its motion first written for V3). |
| `kalibur2d/mesh.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kalibur2d/moods.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; a docstring line changed. |
| `kalibur2d/moves.py` | Written new for KaliburOfKuda 2D (0.1.0a1): the head's turn is our own formula, worked out here. |
| `kalibur2d/rig.py` | Written new for KaliburOfKuda 2D (0.1.0a1): Rig2D is our own format. |
| `kalibur2d/speech.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d/springs.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code (first written for the owner's PostHawk, our own code). |
| `kalibur2d/vowels.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code (written for V3). |
| `kalibur2d_app/__init__.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; its description rewritten. |
| `kalibur2d_app/__main__.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/app.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; the 3D and art-kit parts taken out, the Forge's button, the graphics-card switch and the default character added. |
| `kalibur2d_app/control_window.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; the same changes as app.py. |
| `kalibur2d_app/display.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/frameloop.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/inputs/__init__.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; its description rewritten. |
| `kalibur2d_app/inputs/hotkeys.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/inputs/microphone.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/inputs/mouse.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/inputs/pretend_voice.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/inputs/remote.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/loader.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; a docstring line changed. |
| `kalibur2d_app/logbook.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/main.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/outputs/__init__.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; its description rewritten. |
| `kalibur2d_app/outputs/seethrough.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/outputs/spout.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; its description shortened. |
| `kalibur2d_app/outputs/win32.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/outputs/window.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/paths.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; jobs, models, the default character and the Forge's files added. |
| `kalibur2d_app/screen.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kalibur2d_app/settings.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; one setting renamed. |
| `kalibur2d_app/theme.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `kaliburforge/__init__.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge/cards.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge/cutout.py` | Written new for KaliburOfKuda 2D (0.1.0a1): our own method. |
| `kaliburforge/errors.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge/features.py` | Written new for KaliburOfKuda 2D (0.1.0a1): our own methods, worked out on the owner's test drawing and the made-up critter. |
| `kaliburforge/forge.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge/jobs.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge/layers.py` | Written new for KaliburOfKuda 2D (0.1.0a1): our own methods. |
| `kaliburforge/llama.py` | Written new for KaliburOfKuda 2D (0.1.0a1). It starts llama-server and talks to it the documented way; none of llama.cpp is in it. |
| `kaliburforge/mouths.py` | Written new for KaliburOfKuda 2D (0.1.0a1): the open mouths are drawn by our own code. |
| `kaliburforge/packer.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge/painter.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge/pipeline.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge/rigger.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge/secretary.py` | Written new for KaliburOfKuda 2D (0.1.0a1): our own words to the model, and our own reading of its answers. |
| `kaliburforge/setup.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge_app/__init__.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge_app/__main__.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge_app/main.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `kaliburforge_app/marker.py` | Written new for KaliburOfKuda 2D (0.1.0a16). |
| `kaliburforge_app/window.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `run_tests.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; its list of groups rewritten for this project. |
| `start_kalibur.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; the jobs it starts rewritten (the Forge, the maker's tools). |
| `tests/support/__init__.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/support/critter.py` | Written new for KaliburOfKuda 2D (0.1.0a1): the made-up test character, drawn by this code. |
| `tests/support/fakeoutputs.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/support/fakesound.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/support/faketk/tkinter/__init__.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code (a stand-in window toolkit, first written for the owner's PostHawk, our own code). |
| `tests/support/stand_in_llama.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tests/support/stand_in_painter.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tests/test_clean_room.py` | Written new for KaliburOfKuda 2D (0.1.0a1) (the rules are V5's, checked by new code). |
| `tests/test_dials.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_engine.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tests/test_forge.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tests/test_forge_window.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tests/test_frameloop.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_frames.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_hotkeys.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_inputs.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_launcher.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; the check of the jobs it starts rewritten. |
| `tests/test_loader.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_maker_tools.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tests/test_microphone.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_models.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tests/test_moods.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_moves.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tests/test_outputs.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_remote.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_rig.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tests/test_settings.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; one setting's name changed. |
| `tests/test_speech.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_springs.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code. |
| `tests/test_vowels.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; the check of the mouth's pictures written anew for Rig2D. |
| `tests/test_windows.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code; the 3D and art-kit checks taken out, the default character's check added. |
| `tools/check_maker.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tools/kalibur_remote.py` | Carried over from KaliburOfKuda V5 (5.0.0a15), our own code (written for V3). |
| `tools/make_character.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tools/make_default.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tools/make_test_rig.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `tools/set_up_maker.py` | Written new for KaliburOfKuda 2D (0.1.0a1). |
| `workers/paint_worker.py` | Written new for KaliburOfKuda 2D (0.1.0a1). It calls PyTorch, diffusers and transformers the way their own documents show; none of their code is in it. |
