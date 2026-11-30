# Rig2D: what is in a rig's folder

A rig is a folder with four files:

| File | What it is |
|---|---|
| `rig.json` | everything about the character but her pictures (this page) |
| `sheet.png` | all her parts' pictures on one sheet, see-through between them |
| `preview.png` | her parts laid together at rest, for looking at |
| `CREDITS.txt` | who her art is by, and the models KaliburForge used on her; AI-generated art says so here |

KaliburForge writes rigs; `kalibur2d/rig.py` reads and checks them, and says in plain words what is wrong with
one that cannot be used. `rig.json` is plain text and can be changed by hand.

Every place and length is in **canvas pixels**: the drawing's own pixels, x to the right and y down from the
top left of the canvas. The canvas is the drawing with a little room added at the sides and top, so hair has
somewhere to swing.

```
{"format": "Rig2D", "version": 1, "name": "Her name", "canvas": [w, h], "sheet": "sheet.png",
 "head": {...}, "body": {...}, "parts": [...], "eyes": [...], "brows": [...], "mouth": {...},
 "sways": [...], "credits": ["..."]}
```

## head and body: three bones

| Field | Meaning |
|---|---|
| `head.pivot` | where her head turns and tilts from: a little above her chin |
| `head.width` | how wide her face is |
| `head.centre`, `head.size` | the middle and half-sizes of the oval her head's turn works inside |
| `body.collar` | where her neck meets her clothes |
| `body.base` | the middle of the canvas's bottom edge: her chest leans and breathes from here |

The three bones are her chest (from `body.base`), her neck (from `body.collar`) and her head (from
`head.pivot`). Each part says how they carry it.

## parts

Each part is one picture, cut from the sheet and laid on the canvas. They are drawn in `order`, lowest first.

| Field | Meaning |
|---|---|
| `name` | its name: `body`, `face`, `hair`, `ear_l`, `white_l`, `iris_l`, `lid_l`, `lash_l`, `mouth`, `mouth_a` ... |
| `order` | when it is drawn |
| `from` | its place on the sheet: x, y, width, height |
| `at` | where its top left goes on the canvas |
| `carry` | how the bones carry it: `head` (all of it with her head), `body` (all of it with her chest), `neck` (head above her chin, chest below her collar, passing smoothly between), `hang` (her head's at the top, more and more her chest's on the way down: long hair) |
| `shell` | how far it rides her head's turn: 0 not at all, 1 as her face does, a little over 1 for what stands off her face (hair) |
| `depth` | a small extra shift with the turn, for what sits in front of or behind her face |
| `cell` | the size of the squares its picture is bent with |
| `sway` | the name of the sway that swings it, if one does |
| `ride` | a place it is fixed to and turns with as a whole (an ear rides its root) |
| `role` | `face` for parts that take part in her jaw's drop |

## eyes

One entry for each eye, `side` `"l"` (the left of the picture) or `"r"`.

| Field | Meaning |
|---|---|
| `white`, `iris`, `lid`, `lash` | the names of its four parts |
| `span` | the first and last x of its opening |
| `top` | the y of the opening's upper edge, sampled evenly across the span |
| `close` | the y its lid comes down to at each of those samples |
| `reach` | how far its iris can move: across, and up and down |

The white and iris are drawn first; her face has a hole over them. The lid is a patch of her skin in the
opening's shape: open, it lies flat and hidden under her lash; it grows down from `top` to `close` as she
blinks, and her lash rides its lower edge.

## brows, mouth, sways

`brows`: for each brow that could be lifted off her face, its `part`, how far it can `lift`, and its `side`.

`mouth`: `closed` names the part with her closed mouth; `shapes` names one part for each vowel (`a`, `i`, `u`,
`e`, `o`), each an open mouth drawn by KaliburForge in her colours. `line` is the y of her lips and `centre`
the x of their middle. As she talks, the closed mouth gives way to one open mouth at a time (above the share
of loudness `open_at`), and what is on her face below `line` drops by up to `jaw` pixels.

`sways`: each is a pair of springs, one hung from the other. `from` is the y where what it swings is fixed and
`to` where it is freest (an ear's `to` is above its `from`); `reach` is how far the free end may go; `quick`
how fast it follows (higher is stiffer); `settle` how soon it comes to rest (0 never, 1 at once).

`credits`: the lines of her `CREDITS.txt`, carried in the rig as well.
