# KaliburForge: making a character

KaliburForge takes one drawing of a character and makes a rig KaliburOfKuda 2D can run. Start it with
**Start KaliburForge.bat**, or with **Make a character...** in KaliburOfKuda.

It works with no AI model at all: every step that a model can do has a plain way of our own behind it, and the
notes after each step say which way was used. The models make three things better or possible: a job sheet
written from your description, a drawing made from your sketch, and a finer cut-out with what her hair hides
repainted.

## The five steps and the two gates

```
your sketch or drawing + your description
        |
 1  THE SECRETARY writes the job sheet            (plain way: your description cut into phrases)
        |
 2  THE BRAIN draws her from the job sheet        (skipped for a picture marked "already finished")
        |
    GATE 1: you look at her drawing ----- send back with a note --> the sheet is mended, she is drawn again
        |  approve
 3  THE FINISHING: cut out, found, split into parts, what parts hide painted in, open mouths drawn,
    movement worked out                           (plain ways for all of it; models make it finer)
        |
    GATE 2: you try her out in KaliburOfKuda ----- send back with a change --> her rig is made again
        |  approve
 4  PACKED: her rig goes to rigs\<her name>\, with everything KaliburOfKuda needs
```

Nothing is thrown away on the way. Every drawing is kept in her job's folder; a rig made again sets the one
before it aside under a name that says when; a picture given a second time keeps the first beside it.

## In the window

**THE CHARACTER.** Type her name and press **Open**: this starts her job (or opens it again, where you left
it). Describe her in short phrases with commas ("long wavy light brown hair, grey eyes, lynx ears, white
embroidered blouse"). **Choose a sketch or drawing...** takes a copy of your picture; your own file is left
as it is. Switch on **This picture is already finished** to make her rig from the picture as it is, with no
drawing model. Say whether her art is AI-generated, who or what made her sketch or concept art ("Concept art by": an artist, or a tool
such as Grok by xAI) and who brought it in (you): that becomes her credit. The models KaliburForge uses on her
(the secretary, the drawing model, the sketch model, the cut-out model) are added to her credit by themselves.

**1 JOB SHEET.** **Write the job sheet** has the secretary read your description and look at your sketch, and
write short tags for the drawing model. The tags are shown; change them and press **Keep my changes**. The
rules for every character are kept whoever wrote the tags (`docs/ART_RULES.md`).

**2 GATE 1.** **Draw her** makes a drawing. **Draw another** tries again with the same sheet. If something is
wrong, write what in the box ("longer hair, no hat") and press **Send back with this note**: the secretary
mends the sheet and she is drawn again, starting from the last drawing so what was right is kept. **Approve
this drawing** passes the gate.

**3 GATE 2.** **Make her rig** does the finishing. The picture then shows what was found: green and yellow
dots along each eye's opening, a blue box round each iris, a pink box round her mouth. **Try her out** opens
her in KaliburOfKuda as a try-out: nothing you change there is kept, and the rig you had open before is still
the one it remembers. Close it before you try her again. If something is wrong, send her back with a change:

- **Draw boxes round her parts (zooms in)...**: a window with her drawing in it, for when three presses are
  not fine enough. Choose a part (left eye, right eye, left iris, right iris, mouth, left ear, right ear) and
  drag a box round it; a
  box drawn again takes the place of the one before, and **Clear this box** takes one away. The mouse wheel
  zooms in and out where the pointer is (or use **Zoom in**, **Zoom out**, **Whole picture**), and dragging
  with the right button moves the picture. It opens with the boxes the finder saw last time, drawn
  thin; the ones you draw are thick. Only your own boxes are sent back: what you leave alone is left to the
  finder. Everything you draw is taken as you drew it. An **eye** is the whole eye, from the top of her
  lash to her lower lid: its opening is made as wide as your box and as low as its bottom (its top stays the
  underside of her lash). An **iris** is the coloured round inside the eye: it becomes the round that fits
  your box. In the picture of what was found, an iris is the blue box and an eye's opening the yellow line.
  Her eyes go together and so do her ears; an iris can be drawn alone.
  **Make her rig with these boxes** makes her again; **Forget my marks** lets them go.
- **Point out her eyes and mouth...**: press on the eye on the left of the picture, the eye on the right, then
  the middle of her mouth. Her rig is made again from your marks. **Forget my marks** goes back to the finder's
  own.
- **Her hair and ears swing**: Still, Less, As made, More.
- Or go back a gate: draw her again, approve another drawing, make the rig from that.

**Approve: put her in rigs** passes the gate: she is copied to `rigs\<her name>\`.

**SET UP.** **Check what is here** lists every model and program the maker can use and whether it is there.
**Choose llama-server...** points at the program that runs the secretary. Three switches turn the secretary,
the drawing model and the finishing models off without removing them.

**The default character.** Double-click **Make the default character.bat**, choose one of your packed characters
and the name she is shared under. She is copied to `default\<her name>\` and is opened by KaliburOfKuda when no
rig has been chosen. Everything in that folder is shared with the program (her pictures and her `CREDITS.txt`);
your own copy in `rigs\` is not touched, a character with no credits is turned down, and a default character
already there is moved to `rigs\`.

From a command line, a finished drawing can be made into a rig in one go:

```
python tools/make_character.py PICTURE --name "Her name" --made-with "Grok by xAI" --by You [--plain]
```

## What a drawing needs

The plain ways read a drawing by its lines and colours, so the drawing has to be clear about them:

- one character, facing you, head upright or nearly, from the head to at least the chest;
- one plain background colour, nothing else in the picture, 1000 pixels or more on the shorter side;
- eyes open, with thick dark upper lashes; both eyes clear of hair;
- mouth closed; arms down and away from the face;
- hair in tones that differ from her skin (hair the colour of skin in shadow is the hardest case).

What KaliburForge finds is written to `jobs\<her name>\work\`: `1_cut_out.png` (her, off her background),
`2_found.jpg` (what was found, marked on her), `3_parts.png` (her parts), `4_together.png` (her parts laid back
together: this should look like the drawing), `marks.json` and `notes.txt`.

## The models, and where they go

None of these come with KaliburForge. `TESTED_ON.md` lists the ones it was built with; others of the same kind
should work in the same folders.

| Folder | What goes there | Built with |
|---|---|---|
| `models\secretary\` | a vision-and-language model as a `.gguf` file, and its vision file (`mmproj-...gguf`) | Qwen3-VL 8B Instruct, Q4_K_M, with its F16 vision file |
| `models\brain\` | the drawing model: one SDXL-family `.safetensors` file | Animagine XL 4.0 (the "opt" file) |
| `models\brain\config\` | the drawing model's small settings files | fetched by **Set up the maker.bat** |
| `models\sketch\` | a sketch-following model for SDXL: `config.json` and `diffusion_pytorch_model.safetensors` | xinsir's anime-painter |
| `models\cutout\` | the cut-out model: `config.json` and `model.safetensors` | SAM 2.1 (hiera large) |

And two programs:

- **llama-server**, part of llama.cpp, runs the secretary. Download a build for your graphics card from the
  llama.cpp project, then point at `llama-server.exe` with **Choose llama-server...**. KaliburForge starts it on
  this computer only (127.0.0.1), with a key made up afresh each time; nothing goes to the internet.
- **The maker's Python**, `python\maker\`, runs the drawing and cut-out models. **Set up the maker.bat** makes
  it: a Python of its own inside this folder with PyTorch and the model libraries (several GB of downloads,
  about 6 GB on the disk; it asks first), and fetches the two models' small settings files. Nothing else on
  the computer is changed.
  **Check the maker.bat** then tries each model once and writes `logs\maker_check.txt`.

## Which graphics card does what

KaliburForge asks NVIDIA's `nvidia-smi` which cards there are and picks:

- the **drawing model** on the card with the most memory;
- the **secretary** on the same card: the two take turns, each let go of before the other starts;
- the **finishing models** on a card that is quick at half precision ("fp16"), another than the drawing
  model's when there is one.

Cards of NVIDIA's GTX 10 and Quadro P lines are not quick at half precision, so models run at full precision
on them and take about twice the memory: a 24 GB card of that kind holds the drawing model; a 12 GB RTX card
holds it at half precision. Each pick can be set by hand in `data\forge.json` (`card_secretary`, `card_brain`,
`card_finish`: a card's number, `"auto"`, or `"none"` for the processor), where the drawing's size, steps and
style words are kept too, and how tightly a drawing is held to your sketch (`sketch_hold`, 0 to 1) and for
what share of its steps (`sketch_until`).

## When something goes wrong

- **"Her eyes could not be found"**: the finder looks for two dark upper lashes side by side, thick ones first and
  then finer and paler ones. Press **Point out her eyes and mouth...** and show it where they are (eyes that
  were pointed out are looked for harder), or give a drawing with clearer lashes.
- **A model fails** (not set up, out of memory, a library changed): the step falls back to the plain way and
  the notes say so; the reason is in `logs\forge.log`, `logs\forge_secretary.log` or `logs\forge_painter.log`.
- **Out of memory on the graphics card**: close what else uses it, or move that model to the other card in
  `data\forge.json`.
- **Known limits of the plain ways** are listed in `docs/ROADMAP.md`.
