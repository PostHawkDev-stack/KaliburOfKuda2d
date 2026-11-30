# What comes next

## Where it stands

Proven on the computer in `TESTED_ON.md`: every check; each model step; a character taken from a line sketch
through the secretary, the drawing model, both gates (with a send-back at each) and into `rigs\`; her mouth
following a microphone; her picture in OBS over Spout2. `docs/BUILD_LOG.md` has each version's account.

## The default character

One default character comes with the program, in `default\Makiyama\`, and is opened when no rig has been chosen
yet. She was made like any other: through both gates, approved by the project's owner, then copied from `rigs\`
with her `CREDITS.txt` by **Make the default character.bat**. The made-up test critter
(`Make the test critter.bat`) is a second character to try things with.

## Known to be wrong or missing

The plain ways (no model):

- Brows drawn over her hair are not lifted off, so they do not move.
- With her eyes shut, a faint dotted arc can show above an eye, and lower lashes can leave a small mark under
  it.
- A patch of the background wholly ringed by her (between an arm and her side) that a line joins to her clothes
  stays solid without the cut-out model.
- Hair the colour of skin in shadow is the hardest case for telling hair from neck.
- Her eyes are found by their upper lashes; eyes with thin or pale lashes need pointing out by hand.
- Only one view is used, so her head turns 10 degrees at most, and there are no arms or hands to move.

The engine:

- A mood shows in how she moves and in her smile, brows and lids; other expressions are not drawn yet.
- No blush, tears or other marks that come and go.

The programs:

- KaliburForge's settings (cards, drawing size, style words) are changed in `data\forge.json`, not yet in the
  window.
- Gate 2's changes are her eyes and mouth by hand and how far she sways; her hair's and ears' outlines cannot
  yet be mended by hand.

## Later

- Expressions as parts of their own (a second mouth set, eye shapes), drawn by the drawing model from the
  approved drawing.
- A second view for wider turns, when the drawing model can keep a character the same across views.
- A ready-to-run download with Python inside it.
