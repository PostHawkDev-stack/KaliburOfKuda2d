# Research notes: the road to KaliburOfKuda 2D

KaliburOfKuda 2D is the fifth try at one idea: a character that moves, made from a drawing, with nothing of
anyone else's avatar program in it. This page tells the road in order: what each try was, what went wrong with
it, why it was left, and what it handed on. Then it lists the problems met while building KaliburOfKuda 2D
itself, each with its cause and its fix. `docs/BUILD_LOG.md` has this version's steps one by one; this page is
the same work sorted by subject.

## On this page

1. [Where these notes come from](#1-where-these-notes-come-from)
2. [The road in one table](#2-the-road-in-one-table)
3. [First: one flat sheet, for one character](#3-first-one-flat-sheet-for-one-character)
4. [Second: inside PostHawk, for anyone's picture](#4-second-inside-posthawk-for-anyones-picture)
5. [Third: a program of its own, in layers](#5-third-a-program-of-its-own-in-layers)
6. [Fourth: bones, art kits, and the turn to 3D](#6-fourth-bones-art-kits-and-the-turn-to-3d)
7. [Fifth: the 3D body, and why it was closed](#7-fifth-the-3d-body-and-why-it-was-closed)
8. [What the road taught](#8-what-the-road-taught)
9. [Building KaliburOfKuda 2D: problems and fixes](#9-building-kaliburofkuda-2d-problems-and-fixes)
10. [Still open](#10-still-open)
11. [What we would tell the next builder](#11-what-we-would-tell-the-next-builder)

## 1. Where these notes come from

- **Who built it.** Every version was built by the project's owner together with an AI assistant (Claude). The
  assistant wrote the code, the checks and the guides in a build environment. The owner made the decisions,
  drew or commissioned the art, ran everything on her own Windows computer, and reported back in plain words
  and pictures.
- **What was read for this page** (2026-11-30): the first rig's own files and its README, as they still are
  in the owner's first app; the build log of the app it was built into next (PostHawk); the build logs and
  roadmaps of the three stand-alone versions that followed; and this version's own build log and roadmap.
- **None of the earlier versions is in this folder.** `PROVENANCE.md` names the few files that were carried
  over, each our own code. The earlier folders stay on the owner's computer as they were left.
- **How sure each part is.** Sections 3 to 7 are told from each version's own records, written at the time.
  Nothing in them was run again for this page. Section 9 uses the same words as the build log:
  **proven on the owner's computer**, **proven in the build workspace only**, or **not proven**.
- **One computer.** Everything called proven was seen on the one computer in `TESTED_ON.md`.

## 2. The road in one table

| | What it was | When | How far it got | Why it was left |
|---|---|---|---|---|
| 1 | One flat sheet, warped: a rig for one character, inside the owner's desktop companion app | about 2026-11-11 | She breathed, blinked, swayed and talked | Every number was placed by hand for that one picture |
| 2 | The same idea made general, as a layer inside PostHawk, with a click-to-build rig maker | 2026-11-20 | Seen working on stream with the first character | A stand-in: the rig work outgrew a streaming app |
| 3 | A program of its own (V3): characters in layers, pose keys, a rig builder, a first "2.5D" turn | 2026-11-23 to 11-27 | Six characters; a turn of 15 degrees with no seams | "Too many micro issues", and pivots that were not what she had pictured |
| 4 | V4: bones and cages, a kit of pictures per character; then a 3D body | 2026-11-27 | One character from a kit; then the same character live in 3D | Flat pieces cannot wrap round a head; the 3D work moved to a new clean room |
| 5 | V5: the 3D body with hair, clothes and a painted face | 2026-11-27 to 11-28 | All of it working and quick | "Too uncanny": a lifelike body under a drawn face |
| 6 | KaliburOfKuda 2D: one drawing in, a 2D rig out, with a maker of its own | 2026-11-28 on | A default character, shown on a live stream through PostHawk | This is the one that is kept |

## 3. First: one flat sheet, for one character

*The owner's desktop companion app, about 2026-11-11 (the dates on its files).*

- **What it was.** The character's drawing was treated as a rubber sheet. Each part that moves (head, face,
  two sides of hair, wings, antennae, ear tufts) had a soft map saying how much of each pixel belongs to it,
  and a simple move: turn about a point, shift, stretch. Every frame all the moves were added into one field
  and the picture was bent once. Blinks and mouth shapes were small patches, three steps each, pasted in
  before the bend so that they rode with the head.
- **Two looks, one rig.** She had a sketch and a coloured drawing of the same pose. Both shared the rig, and
  she faded from sketch to colour while she spoke.
- **The mouth followed loudness.** The voice then was an online one that sent MP3 sound. Loudness was read
  straight from the numbers each MP3 frame carries, with no decoder, in well under a millisecond a sentence.
- **What its own README said was wrong with it:**
  - it is one flat sheet, not layers, so pushed hard its edges "start to look rubbery";
  - the closed eyes and open mouths were made from the art by image processing, good for a quick blink, not
    for holding as an expression;
  - the mouth knew loudness only, no vowels;
  - the regions were placed by hand for that exact picture. A new picture meant new numbers.
- **What it handed on:** soft weights, one bend per frame, patches that ride with the head, parts that trail
  and sway, and the rule that the rig must fall back to a still picture and say why when it cannot start.

## 4. Second: inside PostHawk, for anyone's picture

*PostHawk's build log, steps 55, 56 and 65 (2026-11-20 to 11-26).*

- **Asked for:** the rig from the companion app, built into PostHawk's Studio in time for a stream, as a
  feature for everyone's art and not for one character.
- **What had to change.** The first rig had six numbers that only fitted its character (a shoulder line, a
  chest band, how far a wing reaches and so on) and a fixed list of parts. Both moved into the rig's own data.
  The new format took a picture, optional eyes-closed, mouth-open and speaking pictures, and any number of
  parts, each with an outline, a pivot and a kind (head, face, hair, dangly bit, wing).
- **Kept honest by one check:** the first character's rig still loaded as it was, and at rest drew exactly the
  picture her own code had drawn, pixel for pixel.
- **A rig maker by clicking** followed the same night: outline a part point by point, click its pivot, set how
  springy it is, and watch the Studio's preview pick up each save.
- **Seen working:** the first character in the Studio's live scene, with a rehearsed donation. The rig maker
  itself was never confirmed on the owner's computer.
- **Why it was taken out again** (step 65). Rigging grew into work of its own: more formats, a builder, test
  characters. A streaming app was the wrong home for it, and every rig change meant a PostHawk delivery. The
  owner's choice: KaliburOfKuda runs as its own program, and PostHawk only shows its picture (over Spout2) and
  tells it what the show is doing. That is still how the two work together.
- **What it handed on:** the split between the engine and the program that shows it; reactions driven from
  outside (thinking, curious, happy); and a made-up test character drawn by the checks themselves, so that no
  real art is ever needed to check the engine.

## 5. Third: a program of its own, in layers

*KaliburOfKuda V3, 2026-11-23 to 11-27, closed at 3.0.0a33.*

- **The first ask** set the rule every later version kept: build it in stages, and use no proprietary code as
  a source: "it should all be unique code and math to our engine".
- **Built, stage by stage:** a program with a control window; the microphone; a see-through window and Spout2
  out; moods, hotkeys and control from other programs; then **layered rigs**: pieces drawn in order, shown or
  hidden by dials, moved by pivot links and bent by grids; pose keys; swing chains for hair and ears; mouth
  shapes from the vowels in the voice; and a rig builder window.
- **Problem: a character cut from one flat picture needs guesswork.** Everything hidden has to be painted in:
  skin under the hair, hair behind the head, the neck under the jaw. Every join between pieces that move
  differently can show. The answer then was to ask an image service for each piece drawn whole (the face with
  no hair, the hair alone, a bald base), and have the builder place them.
- **Problem: every new character broke the builder somewhere new.** Each of these was met and mended, one
  character at a time:
  - darker skin, and a neck in shadow, were not read as skin;
  - a bald head with wide ears put the eyes at the mouth;
  - a high collar left only a strip of neck to measure;
  - a brown iris on brown skin was lost against the brow's shade;
  - a hair clip drawn with the ears was placed as if it were an ear.
- **Problem: turning the head opened gaps.** A first "2.5D" step answered it: a **seam checker** that draws
  the rig looking every way and names each spot that turns see-through; a **round turn** in which the face
  rides the front of a ball-shaped head and its outline stays put; a neck held by the head above and the body
  below; and **hidden art** painted behind the head and neck so that a turn uncovers skin in shadow and not a
  hole. The last character built came out with no seams found.
- **Why it was closed.** In the owner's words: "the way we are doing it isnt cutting it there are too many
  micro issues and the pivot system isnt quite what i envisioned". Each character was a day of small mends.
- **What it handed on:** the program itself (control window, outputs, inputs, moods, hotkeys, remote control,
  vowels) is the part of this folder that `PROVENANCE.md` lists as carried over; the seam checker's habit of
  looking at every pose before sending anything; and the lesson that art made piece by piece never lines up
  by itself.

## 6. Fourth: bones, art kits, and the turn to 3D

*KaliburOfKuda V4, 2026-11-27, closed at 4.0.1a10.*

- **The new plan:** in place of pivots, "a hybrid skeletal-cage model": 2D bones with smooth weights that
  drive control cages. New characters only, adults only, and a new test critter made fresh.
- **Art kits.** A character was to come as a kit: one picture for each part, asked of an image service with
  prompts the guide gave. The first one made this way ran on the owner's computer, and she "cant find anything
  wroung with it". She also began keeping the pictures as generated in a folder of their own, as the record of
  what was made against what the rig holds. That habit is this project's `BaseArt` folder and its credits.
- **Then the real limit showed.** The owner put it this way: 2D and 2.5D are "going to make alot of issues
  with wrapping unless we can ge tto the sids and rear". A flat front view has no sides. The plan for angle
  kits was dropped and the work turned to a real 3D body.
- **The 3D turn:** a smooth doll-like adult mannequin as the base; a "workshop" that runs a 3D modelling
  program hidden, with a human-body add-on, to make a body and shape it to her turnaround drawing; our own
  reader for the body's file; a 3D engine behind the same contract as the 2D one; and a face whose eyes and
  mouth are painted on and move as a 2D face's do.
- **A rule had to be written for it.** The modelling program and its add-on are under the GPL. The rule that
  came out of that, and still holds here: nothing under the GPL is part of KaliburOfKuda or loaded by it; such
  tools may only be outside tools that a person runs to make a character.
- **Seen on the owner's computer:** the body fitted her drawing's outline to within about 3 pixels in 960, and
  she blinked and talked live. One fault was logged and left: the moving mouth was painted lower than the
  mouth already on the body.
- **What it handed on:** bones with weights (this version's chest, neck and head); a test critter drawn by
  code; the art rules (adults only, AI-made art says so); and the record of generated art beside the rig.

## 7. Fifth: the 3D body, and why it was closed

*KaliburOfKuda V5, 2026-11-27 to 11-28, closed at 5.0.0a15.*

- **A new clean room.** V5 began when the owner changed which AI model did the building. V4's shared files
  were carried over whole into a new folder, each with its line of provenance, and nothing else.
- **Built and confirmed on her computer:** a face with lids, a smile and a blush of its own; eyes that look
  round; hair from asset packs, fitted and swinging; clothes fitted, layered, lifted off her skin and swaying;
  and sharper eyes laid on from a close-up drawing. It was quick: under a millisecond a picture at 720 high.
- **And still it looked wrong.** After the sharper eyes she "still looks well fishbowl esque". The honest
  answer given then: sharper eyes could not mend it, because the trouble is the head's shape and its shading.
  A body made by a human-body tool is a lifelike one. Its head had been grown to her drawing's outline round a
  lifelike face, and drawn eyes on that face read as uncanny however sharp they are. Softer shading helped the
  shadows, not the shape.
- **Why it was closed.** Her words: "this 3d/2.5d isnt working its just too uncanny i say we take a step back
  and start entirely fresh". Mending it would have meant refitting her head and adding brows, with no promise
  that a lifelike base ever reads as her drawing does.
- **How sure:** the pipeline worked as built, and that was seen. That a 3D body can never read as a drawing is
  not proven: it is what this body, made this way, showed.

## 8. What the road taught

- **Start from the drawing people already have.** Kits of many pictures never lined up, and a 3D body was not
  her drawing. One finished drawing, facing front, is what an artist can give. Everything else is the maker's
  work.
- **Know what one view can do, and stop there.** One front view has no sides. So the head here turns 10
  degrees and no further, by a turn of our own that keeps her outline. A small turn that is always right
  beats a wide one that sometimes tears.
- **Paint what is hidden once, when the rig is made.** Skin under hair and hair behind the head are worked out
  by the maker and kept in the rig. Nothing is guessed while she moves.
- **Weights from what lies nearest; loose parts hung from where they are fixed.** Bones with shares, and hair
  and ears on chained springs that trail and settle, came through every version.
- **A person decides, twice.** Five versions of "the builder guesses, then is mended for the next character"
  became two gates: one on her drawing, one on her rig, with a way to send each back.
- **Draw every pose and look at it before sending anything.** The seam checker began this. A rule that removes
  things is looked at on every test drawing, close up.
- **Keep what was generated beside what was made from it,** and write the credit into the rig itself.
- **Fresh folder, named files only.** Each restart carried over only files that were named one by one. That
  is why this folder can say where every file comes from.

## 9. Building KaliburOfKuda 2D: problems and fixes

Version numbers are this project's (`docs/BUILD_LOG.md`). All of these are from 2026-11-28 and 11-29.

### The models' first runs

- **The drawing came out as flat blocks of colour** (0.1.0a2). *Cause:* it was held to the sketch line for
  line, for every step. *Fix:* the sketch is held more loosely, and only for the first part of the steps.
  *How sure:* proven on the owner's computer: the next run gave an anime figure.
- **The job sheet had bare words** ("long", "brown") where the drawing model wants whole tags (0.1.0a2).
  *Fix:* the secretary is told so plainly, and bare words are made whole whoever wrote them. Proven on the
  owner's computer.
- **Stray shards of colour in the hair** (0.1.0a3). *First thought:* a fault in the drawing step. *What it
  was:* the test critter's sketch is very crude. A real line sketch from the owner drew cleanly (0.1.0a4).
  The fault was the sketch's.
- **Repainting a hidden patch painted rubbish** (0.1.0a3). *Cause:* the patch was handed over at about 300
  pixels across, far below the size the model draws at. *Fix:* a small place is made bigger before it is
  repainted and brought back down after. Proven on the owner's computer (0.1.0a12).

### Finding her eyes

- **A crease of an eyelid was taken for a brow** (0.1.0a4). *Fix:* two brows are lifted only when they sit
  alike over their eyes; otherwise they stay as drawn.
- **One eye did not look about** (0.1.0a5). *Cause:* her irises are pale grey, nearer the white of her eye
  than her pupils, so one pupil's shadow was taken for an iris and none was found in the other eye. *Fix:* a
  pale iris is told from the white by being a little darker than it. Proven on the owner's computer.
- **A pale iris was taken for the whole opening of the eye** (0.1.0a9). *Fix:* when the iris found runs the
  whole width of the eye, it is looked for again clear of the eye's dark edge. *A first try* kept clear of
  that edge always; looked at close up it left a dark line on the white of her eye, so it was not sent.
- **"Her eyes could not be found"** on a character with a small head, a lot of hair and fine brown lashes
  (0.1.0a15). *Cause:* how thick a lash must be was worked out from how wide the whole figure is, so wide hair
  asked for a thicker lash than she has. Eyes pointed out by hand were looked for by the very same rule, so
  pointing changed nothing. *Fix:* when the usual way finds no pair, the finder looks again for finer and then
  paler lashes. Proven on the owner's computer with 0.1.0a17.

### Telling hair from everything else

- **Her neck beside her chin was taken for hair** (0.1.0a1): hair the colour of shaded skin. *Fix:* the neck
  is looked for from above her chin's lowest point.
- **Folds of her blouse swung with her hair** (0.1.0a5). *Fix:* only what is broad somewhere counts as hair (a
  lock is broad, a crease is thin), and only lines of no colour or of her hair's own hue join it.
- **The trim on her blouse, the colour of her hair, still swung with it** (0.1.0a6). *Fix:* below her chin,
  what is nowhere tall and lies wide across her is let go, back to her clothes. Proven on the owner's
  computer: "almost perfect".
- **Pale spots stayed behind among her locks** (0.1.0a6). Three causes, each mended: the shine inside a lock
  was left out of her hair; gaps showing the background were taken for body; and bits of body lay out among
  the locks.

### The pale rim, and the holes its fix made

- **A white halo round her on a black background** (0.1.0a7). *Cause:* the drawing model leaves a white edge
  round a figure, as round a sticker. It is not the background's colour, so it was kept as hers. *Fix:* a
  pale, colourless, thin rim against the background is taken off with it.
- **That fix made holes** (0.1.0a8): it also cleared the white fur inside her ears and the pale skin between
  the locks of her fringe. They are pale and colourless too. *Fix:* a pale piece is cleared only when it lies
  against the background itself and is truly narrow. Proven on the owner's computer: "she looks perfect now".
- **Kept as a rule:** anything that removes pixels is looked at on every test drawing, close up, before it is
  sent. The faults of that day became five checks on a harder made-up drawing (0.1.0a9).

### Marking her parts by hand

- **Asked for** (0.1.0a16): a window that zooms, to draw boxes round her eyes, mouth and ears when the finder
  gets one wrong.
- **Its first use went wrong three ways** (0.1.0a17):
  - she boxed her irises, because the preview shows an iris as a box. The window only knew "eye";
  - a mouth box spoilt her hair. The mouth's numbers had been kept under the same names as the place her
    hair's colours are sampled from, so her hair was sampled at her mouth. The same slip had been there since
    the first build;
  - the window sent back every box on show, the finder's own included, as if she had drawn them all.
- **Fix:** the mouth's numbers have names of their own; the window has irises as well as eyes; her boxes are
  drawn thick and the finder's thin, and only hers are sent. *Tried and taken out:* reading a paler lash as
  lash inside the eye, which read her eyes narrower.
- **How sure:** proven on the owner's computer: it "works perfectly now". Ear boxes on a real character are
  not proven.

### The rules, and a hand edit

- **A list of one word is not a list** (0.1.0a11). The owner pruned the tag filter by hand down to one rule.
  Written the way she wrote it, the one word was read letter by letter, and every tag with a word starting
  with one of its letters was left out ("long hair", "cat ears", "dress"). It is a list again, and the other
  words for the same thing were put back, on purpose, and said to her.
- **A stray quote mark** from another hand edit stopped KaliburForge from starting (0.1.0a14). The edited
  file was kept in her discard folder, never deleted.
- **The no-minors filter was made harder to get past** (0.1.0a19): a tag is read several ways before it is
  judged, and an age under 18 is caught however it is written. Checked with 45 tags that must be left out and
  45 everyday ones that must not be. *How sure:* proven in the build workspace only. A filter of words cannot
  see a picture: the first gate is still where a drawing is judged.
- **Decided by the owner** (0.1.0a20): the programs do not try to stop pictures of real people or of other
  people's characters, because a program cannot know who is asking. What they are built against is sexual
  pictures of children.

### The checks and the tools

- **Three window checks failed once a default character existed** (0.1.0a12). They expected "no rig yet" and
  found her. The program was right and the checks were wrong: they had only ever run without one.
- **Spout2 did not reach OBS at first** (0.1.0a13). The plugin's source code had been downloaded in place of
  its installer. The README now says which to take.
- **Two drawings made in the same second took one file name** (0.1.0a1). Names are never reused now.
- **Line endings and git** (0.1.0a21): `.gitattributes` keeps every file byte for byte, because the `.bat`
  files need Windows line endings.

## 10. Still open

`docs/ROADMAP.md` has the full list. The ones that matter most:

| What | Where it stands |
|---|---|
| Brows drawn over her hair | Not lifted off, so they do not move. |
| Eyes with thin or pale lashes | Found by looking again since 0.1.0a15; some still need pointing out by hand. |
| Hair the colour of skin in shadow | The hardest case for telling hair from neck. |
| Her hair's and ears' outlines | Cannot yet be mended by hand at the second gate. |
| A wider turn, arms and hands | Not there. One view gives 10 degrees and no limbs to move. |
| Expressions beyond her mood | A mood shows in how she moves and in her smile, brows and lids. Nothing else is drawn yet. |
| The marking window's ear boxes | Not tried on a real character. |
| The no-minors filter of 0.1.0a19 | Not run on the owner's computer. |
| The seal on the base no-minors list (0.1.0a27) | It stops the list being edited quietly; it cannot stop someone who rewrites the check or the seal. Said in `docs/ART_RULES.md`. |
| A fresh computer | Nobody but the owner has installed it. |
| Whether a 3D body can read as a drawing | Not answered. One way of making one did not (section 7). |

## 11. What we would tell the next builder

1. Decide what the artist hands over before anything else. Every restart here was, underneath, a change of
   that answer: a sheet with hand-placed numbers, pieces, a kit, a turnaround, and at last one drawing.
2. A fault found on one character is a check on a made-up one before the day is out.
3. When a fix removes something, look for what else matches the same rule. The halo and the ear fur were the
   same pale pixels.
4. When pointing something out by hand changes nothing, the hand's marks are going through the same rule that
   failed. Give them a road of their own.
5. Stop a road when the result does not look right, even though every step works. Two of the five were closed
   with every check passing.
6. Write down why each road was left while it is fresh. This page could be written because each folder's last
   entry says so.
