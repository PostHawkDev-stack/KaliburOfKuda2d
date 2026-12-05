# Build log

Each version: what was built, what was proven, and what was not. Newest first.

## 0.1.0a28 (2026-12-05): Makiyama on the project's page

- **Asked for by the owner.** The outside look had said a stranger sees no picture of what the engine does.
  She sent the clip she had used to announce the project (13 seconds, Makiyama on black, moved by "Test
  talking", KaliburOfKuda's own test, so no voice of anyone's; its frames were looked at: nothing but her), then
  made a GIF of it herself and sent that: 315 by 450, 45 pictures, 3 seconds, about 3.2 MB.
- **Added:** `docs/makiyama.gif`, her file byte for byte (it was searched for notes inside it: none but the
  mark that makes it loop). The README shows it under the first description, with a line saying who she is,
  how she is being moved, and that her art is AI-generated, pointing at her `CREDITS.txt`.
- **The rule on shared pictures** was "only the default character's own files". It now names this one file
  too, and nothing else: `tests/test_clean_room.py`, `PROVENANCE.md`.
- **Checks:** 1 new (it is a plain GIF, under 5 MB, nothing written inside it, and the README says who she
  is where it shows her). 212 checks.
- **Not seen:** the page on GitHub with it (3.2 MB loads with the page).

**Proven** (build workspace): all 212 checks pass with the stand-ins on Python 3.13; on Python 3.12 (no
numpy) 124 ran and 88 were skipped.
**The file as it first reached her computer was not her file.** The way files are sent from the build
workspace wrote a signed Content Credentials note into the GIF on the way (about 6,000 bytes after its
header, saying the assistant provided the file; the pictures after it unchanged). The read-back comparison
showed it (3,246,090 bytes against 3,240,294), and the new check would have failed on it (it found "xmp"
inside). She copied her own GIF over it. Read back after that: byte for byte hers.
**Seen on the owner's computer** (2026-12-05, 05:32, Python 3.12.1, the real window toolkit): every group
passes, "210 checks ran, and 2 were skipped", 212 in all; the clean-room group has its 11 checks.
**For the next GitHub update:** the same will happen to this one file when the published copy is written,
so she copies her own GIF there too, and it is compared before she commits.

## 0.1.0a27 (2026-12-04): the base no-minors list is sealed

- **Asked for by the owner.** The outside look had pointed at one sentence in `docs/ART_RULES.md`, which told
  of a wider filter being taken out before it told what is still refused. A rewording was put to her that
  said the check "cannot be switched off"; she answered that this does not hold, "as all someone would have
  to do is edit the files", and asked whether it could be made to mend itself. Told plainly that open code
  cannot be made tamper-proof, and offered a list that repairs itself, she chose instead (her words): "a tag
  hash check so if the base list no minors gets edited it wont run unless resotred".
- **Built:** `kaliburforge/secretary.py` has `SEAL`, the SHA-256 of the base list as shipped (`MINORS`,
  `MINORS_WHOLE`, `MINORS_ANYWHERE`, the age `ADULT`, and `NEVER_MINORS`, the minors' words the drawing model
  is always told not to draw), and `check_seal()`. It is asked before any tag is judged (`minor`, `barred`),
  before a job sheet or a prompt is written (`tidy_sheet`, so `plain_sheet`, `job_sheet`, `mend`,
  `prompt_of`), when a maker is made (`Forge`), and before KaliburForge's window opens. When the list is not
  as shipped it says so in plain words, with what to do, and nothing runs; put back, it runs again.
- **More than the hash,** since a whole list that is no longer used would pass a hash: the check also tries
  every word of the base list, and an age under 18, against the checker itself, and an adult's age and an
  everyday tag the other way; and it looks that the minors' words are still in `NEVER`.
- **Words of one's own** used to be added to `MINORS` ("add to it freely"). That would now break the seal, so
  they go in the new `ALSO_REFUSED`, which is checked like `MINORS` and is not sealed. (It was first
  delivered under another name; the owner asked for a better one the same evening, and it was renamed
  before anything was run.) `UNWANTED` is as it was.
- **What it cannot do, said in the rules page and the README:** someone who rewrites the check, or writes a
  new seal over the old one, has made a different program. The seal stops the list being shortened quietly
  or by mistake. A second copy of the seal is in the checks, so "Run the tests.bat" fails when the list and
  seal were changed together; that too can be edited.
- **The sentence itself** now leads with what is refused, then that the rest is the maker's to decide, then
  the wider list taken out, "the no-minors check stayed".
- **Checks:** 5 new (`tests/test_models.py`, `Seal`): the seal as shipped and the work going on; eight kinds
  of edit to the base list, each refused by every way in and running again once put back; a whole list no
  longer kept (five ways); the real `secretary.py` copied and edited by hand (a word in `ALSO_REFUSED` kept
  and running, a base word taken out and refused); no maker made and no window opened. 211 checks.
- **Not changed:** what the list holds. Every tag refused or let through before is so now (the about 200
  spellings and the 45 everyday tags of 0.1.0a19 and a24 pass unedited).

**Proven** (build workspace): all 211 checks pass with the stand-ins on Python 3.13; on Python 3.11, 3.12
and 3.14 (no numpy) every group passes or skips ("123 checks ran, and 88 were skipped").
**Seen on the owner's computer** (2026-12-04, 19:16, Python 3.12.1, the real window toolkit): every group
passes, "209 checks ran, and 2 were skipped", 211 in all; the models' group has its 24 checks.
**A real job with the seal in place, the same evening:** she put a new character through KaliburForge from
her own picture, with the real models: the secretary wrote the job sheet, gate 1 approved, her rig made
three times (twice sent back with her own marks for ears, eyes, irises and mouth), tried out in
KaliburOfKuda, gate 2 approved, packed into `rigs`. "She went through without issue" (her words). So the
seal does not get in the way of ordinary work.
**The real file edited, by her (19:21):** she changed one word of `MINORS` in her own
`kaliburforge\secretary.py` for another and started KaliburForge. It did not open: a box titled "KaliburForge
will not start" gave the words as written (her screenshot). She put the untouched file back and it "booted
up without issue". Her file was then read: byte for byte the delivered one. **Not tried on her computer:** a
word added, the age moved, a word of her own in `ALSO_REFUSED` (all held by the checks only).

## 0.1.0a26 (2026-12-04): two loose ends from the outside look

- **Asked for by the owner:** the two things still open from having the project looked over as a stranger
  would see it.
- **Which Python.** The README said "Python 3.11 or newer" and the seven .bat files say "Install Python 3.12"
  when they find none. Both were true (the programs need 3.11 or newer, `MIN_PYTHON` in `start_kalibur.py`;
  3.12 is the one to install if installing now), but side by side they read as a disagreement. The README's
  first step now says both in one place: any of 3.11 to 3.14 runs it, take 3.12 if you are installing one.
  The .bat files are unchanged.
- **A group that failed where it should have skipped.** On a Python with no numpy,
  `tests/test_forge.py` failed: its second set of checks (`Harder`) drew its test picture before asking
  whether numpy was there. It now asks first, as the other sets in that file always did.
- **Checks:** one new check (`tests/test_launcher.py`). It runs each group that draws (nine of them) in a
  Python that has numpy and OpenCV hidden from it, and fails unless the group ends well and says what it
  skipped. Tried against the file as it was: it fails, naming `test_forge.py`.

- **What the new check then found on the owner's computer** (her run of 2026-12-04, 03:24, Python 3.12.1;
  her report was read). It failed, and rightly: with numpy hidden, `test_engine.py` had every one of its 7
  checks skipped and ended with code 5 and "NO TESTS RAN (skipped=7)". Python 3.12.1 leaves skipped checks
  out of its count (the same habit met in 0.1.0a25), finds none and says so with code 5; the Pythons in
  the build workspace (3.11, 3.12.3, 3.13, 3.14) end such a group with code 0, so it was not seen
  there. `run_tests.py` took any code but 0 as a failure, so on a computer with Python 3.12.1 and no numpy
  it would have called every drawing group FAILED. Not hers (her checks run in a Python that has numpy),
  but a stranger's first run could have been.
- **Mended:** `run_tests.py` has `went_well(code, out)`: code 0, or code 5 with "NO TESTS RAN (skipped=N)",
  N at least 1, is a group that ended well. Code 5 with nothing skipped (an empty group) is still a failure.
  The new check judges the nine groups the same way, and one more check holds `went_well` to those cases
  with the words her Python printed. 206 checks.

**Proven** (build workspace): all 206 checks pass with the stand-ins on Python 3.13; on Python 3.11, 3.12
and 3.14, which have no numpy, every group passes or skips ("118 checks ran, and 88 were skipped").
**Not proven in the workspace:** the code 5 ending itself, as no Python here does it; it is held by her
report's own words.
**Seen on the owner's computer** (2026-12-04, 03:32, Python 3.12.1, the real window toolkit): every group
passes, "204 checks ran, and 2 were skipped", 206 in all. The group that had failed four minutes earlier
("finding a Python that has what KaliburOfKuda needs") passes with its 13 checks. Inferred, not read: that
`test_engine.py` ended with code 5 again and was taken as skipped whole (a passing check prints nothing of
what it saw; nothing else changed between the two runs).

## 0.1.0a25 (2026-12-03): the painting helper cannot go online

- **Asked for by the owner:** she had both projects looked over the way a stranger would see them, and asked
  for the one place it found where the painting helper might go online to be closed.
- **What was found, checked against the file first:** `workers/paint_worker.py` opened the drawing model with
  "local files only" when its settings folder (`models\brain\config`) was there, and without it when the
  folder was missing. Without it, the library is free to fetch the settings it lacks from Hugging Face.
- **How much of a hole it was:** the Forge already starts the helper with both model libraries told to stay
  offline (`kaliburforge/painter.py`), so through the Forge no download is known to have happened, and none
  is in the owner's logs that were read. The helper itself did not insist: started any other way, with that
  folder missing, it could have fetched.
- **Closed three ways:** the drawing model is opened with "local files only" whether or not the settings
  folder is there; the helper tells both libraries to stay offline itself, before either is loaded, whoever
  started it; and the Forge goes on telling them as before. With the folder missing the helper now says, as
  it did through the Forge, that the settings files are needed and that "Set up the maker.bat" fetches them.
  That set-up step, which the owner starts herself and which asks before each download, is still the only
  thing in the project that downloads.
- **Checks:** one new check (`tests/test_models.py`). It reads the helper's own text and fails if any model is
  opened without "local files only" (there are five such places), then runs the real helper with stand-in
  libraries that write down how they were asked: started with nothing set, with and without the settings
  folder, it asks offline both times. It fails on the helper as it was.
- **The count on the owner's computer, looked into** (her run of 2026-12-03, 17:12: "199 checks ran, and 2
  were skipped", 201 in all, where the build workspace counted 202). Her report was read: the group
  "the see-through window and Spout2" lists 11 checks by name, one of them skipped, and then says "Ran 10
  tests". So nothing is missing on Windows: all 202 were there, and the Python the checks ran in (3.12.1)
  leaves skipped checks out of its "Ran" line, which `run_tests.py` then subtracts the skipped ones from a
  second time. *Seen in the report; that it is that Python version's doing is inferred* (PostHawk's checks,
  run with Python 3.15 on the same computer, add up). The true figures for that run: 200 ran, 2 skipped.
- **The summary mended** (asked for by the owner the same evening: "change the summary counting to reflect
  whats happening so there isnt a discrepancy"). `run_tests.py` now also counts the checks a group lists one
  by one (`count_checks`): when they come to the "Ran" number plus the skipped ones, that number had left the
  skipped ones out, and they are added back. Each group's count and the total are then the same under every
  Python. One new check (`tests/test_launcher.py`), with both kinds of "Ran" line. 204 checks now.
- **Found on the way, not mended then (mended in 0.1.0a26):** on a Python with no numpy, the group "KaliburForge's own ways"
  (`tests/test_forge.py`) fails where it should say it was skipped: its second set of checks (`Harder`)
  draws its test picture before asking whether numpy is there. Seen in the build workspace on Python 3.11,
  3.12 and 3.14, which have no numpy; never on the owner's computer, where the checks run in a Python that
  has it. The other 23 groups pass or skip as they should there.

**Proven** (build workspace): all 204 checks pass with the stand-ins on Python 3.13.
**Seen on the owner's computer** (2026-12-04, 02:57, Python 3.12.1, the real window toolkit): every group
passes, "202 checks ran, and 2 were skipped", 204 in all, as the README says; the see-through window and Spout2
now reads "11 checks (1 skipped)" where it read 10, and the two new checks are among those that ran.
**Not proven**: no real model was run, so that a real library obeys "local files only" as its documents say
is taken from those documents.

## 0.1.0a24 (2026-11-30): the last look before publishing

- **Asked for by the owner:** the four things still open on her list before publishing: the licences looked
  up again, the credits read once more, the no-minors rule tried, and this README's claims checked.
- **Licences looked up again** (2026-11-30), each against its maker's own page or its page on pypi.org or
  huggingface.co: numpy, OpenCV, soundcard, SpoutGL, OBS Studio and its Spout2 plugin, llama.cpp, PyTorch and
  torchvision, diffusers and its companions, Pillow, and the four models. All are as `THIRD_PARTY.md` had
  them. Made more exact there: OpenCV's package (its build scripts are MIT, and its ready-built files carry
  FFmpeg under the LGPL), SpoutGL (3-clause), Pillow (the name of its licence changed with its version 11),
  OBS (version 2 or later). **Not looked up:** the terms of the graphics driver and of NVIDIA's tools, and the
  PSF and Tcl/Tk licences, which are given as known.
- **The no-minors rule was tried** with about two hundred spellings. What got through, and is now caught
  (`kaliburforge/secretary.py`): a `1` written for an l ("chi1d", "1oli") and a capital I for an l; wide
  letters and look-alike letters from other alphabets; an age said without "years old" (a bare "15" or
  "fifteen", "she is 15", "girl (12)", "under 18", "age: 12", "9 y.o.", "10yearold", "eighth grade", "born
  in" a year less than 18 years back); and words that were not on the list (among them "schoolchild",
  "primary school", "daycare", "puberty", "youngster", "very young", "de-aged", and a few in Japanese,
  Chinese, Spanish, French and Italian). Words were only added: none was taken off.
- **Left as they were, on purpose:** words an adult character can carry, which the checks already said must
  pass ("school uniform", "serafuku", "petite", "chibi", "youthful", "student", "young woman"). Whether any
  of them should be barred is the owner's to say.
- **What the rule cannot do is now written down** (`docs/ART_RULES.md`, and a line in README): it reads words,
  not pictures. A character described only by how she looks is not caught by it.
- **Known and kept:** the list errs toward leaving out, so "lolita fashion", "baby blue dress" and "kidney"
  are left out too (they start with a barred word). This was so before.
- **README's claims, checked against the code:** the 10-degree turn (`kalibur2d/moves.py`), the vowel mouths
  and the 202 checks (run), working without any model, and the rig set aside (`kaliburforge/forge.py`) hold.
  Three said more than is so and were made exact: her picture goes to programs that read Spout2 or capture a
  window, not to "any other program"; the checks fail if a private folder is missing from `.gitignore`, not
  "if anything of theirs is about to be shared"; and the programs delete nothing, but settings, job records
  and logs are written anew in place, so "never written over" was too much. The smallest drawing taken (400
  pixels) is now said beside the best (1000).
- **Credits read:** the default character's `CREDITS.txt` says her art is AI-generated, names the tool her
  concept art was made with and every model KaliburForge used on her. One thing for the owner: it writes the
  tool's maker as "xAi"; the company writes "xAI". Her file was not changed.

**Proven** (build workspace): all 202 checks pass with the stand-ins on Python 3.13; the checks of the rule
(`tests/test_models.py`) also pass on 3.11, 3.12 and 3.14, which have no numpy here for the rest.
**Not proven**: not run on the owner's computer; the rule was tried on words, never on a drawing model.

## 0.1.0a23 (2026-11-30): the research notes

- **Asked for by the owner:** the research notes, "going from what we built in HanaFolder which was the first
  version to the PostHawk version then the standalone KaliburOFKuda where we attempted to get 2.5d/3d working
  and then ultimately took the experience and made KaliburOfKuda2d". She connected the first app's folder so
  that the first rig could be read as it was built.
- **New `docs/DEV_NOTES.md`:** the road in one table; each of the five earlier tries (what it was, what went
  wrong, why it was left, what it handed on); what the road taught; this version's own problems and fixes,
  sorted by subject, each with how sure it is; what is still open.
- **Read for it:** the first rig's files and README (read only; nothing in that folder was changed), PostHawk's
  build log (steps 55, 56 and 65), the build logs and roadmaps of V3, V4 and V5, and this log and roadmap.
  Nothing of the earlier versions was run again, and the page says so.
- README lists the new page; `PROVENANCE.md` has its line. Nothing in the programs changed.

**Proven** (build workspace): all checks pass with the stand-ins. **Not proven**: not run on the owner's
computer.

## 0.1.0a22 (2026-11-29): where PostHawk lives

- The repository was made by the owner, private for now: https://github.com/PostHawkDev-stack/KaliburOfKuda2d.
  Its first commit was read back from her computer: 127 files, each the same as the build, byte for byte, with
  nothing of her own in it (no `data`, `logs`, `rigs`, `jobs` or `models`).
- README has a new part, "Showing her in PostHawk", with PostHawk's address (https://github.com/PostHawkDev-stack/PostHawk).
  Nothing in the programs changed.

## 0.1.0a21 (2026-11-29): ready for git, and the day's runs written down

- **New `.gitattributes`:** one rule, `* -text`, which tells git to keep every file exactly as it is. GitHub
  Desktop makes one of its own that lets git change line endings; the `.bat` files need Windows line endings,
  and every file here was checked byte for byte, so nothing should be changed on the way in or out.
  `PROVENANCE.md` lists it.
- Nothing in the programs changed.

**Proven on the owner's computer** (2026-11-29, the ship-ready copy, Python 3.12.1, the real window toolkit):
all checks pass with 0.1.0a18 (07:02), with 0.1.0a20 (08:40) and again with 0.1.0a20 (21:00): 199 ran, 2 skipped
as meant for other systems. PostHawk, set up from its release zip in a new folder that day, showed a character
through to a live stream.

## 0.1.0a20 (2026-11-29): who is responsible for what

- **Decided by the owner:** the programs do not try to stop pictures of real people or of other people's
  characters. Whether someone is that person, has their say-so, or owns a character cannot be known by a
  program, and a list of names would never be whole. What the programs are built against is being used to make
  sexual pictures of children; the rest is trusted to the person using them.
- `docs/ART_RULES.md` has a new part, "Who is responsible for what": what the programs take on, what is the
  user's, and why the line is there. Nothing in the programs changed.

**Proven** (build workspace): all checks pass with the stand-ins.

## 0.1.0a19 (2026-11-29): the no-minors filter made harder to get past

- **Asked for by the owner**, with a list of words to add; she left making it sturdier to me.
- `kaliburforge/secretary.py`:
  - `MINORS` has her words and more of the same kind: more words for the young, the slang for sexualised
    minors, schools up to and including high school, and a few of the drawing model's own tags.
  - A tag is now read several ways before it is judged (`_ways_to_read`): plain, with `_ - . * ~ +` taken as
    spaces, with spaced-out letters joined, with its spaces taken out, and each of those with digits read as the
    letters they stand in for. Hidden zero-width characters are taken out first.
  - An age under 18 is caught (`_a_young_age`): "12yo", "12 y/o", "9-year-old", "age 12", "aged nine",
    "seventeen year old", "5th grader". 18 and over is let through.
  - `NEVER` (what the drawing model must not draw) gains "loli" and "shota", two tags that model knows.
- **Checks** (`tests/test_models.py`): 45 tags that must be left out, as minors, and 45 everyday tags that must
  not be (among them "18 years old", "petite", "school uniform", "college student", "chibi", "lollipop").

**Proven** (build workspace): all checks pass with the stand-ins. **Not proven**: not run on the owner's
computer. A filter of words cannot see a picture: gate 1 is still where a drawing is judged.

**Proven on the owner's computer with 0.1.0a18** (2026-11-29, 07:02): all checks, 199 ran, 2 skipped as meant
for other systems, all passing.

## 0.1.0a18 (2026-11-28): the records only

Nothing in the programs changed. What was proven with 0.1.0a17 is written down.

**Proven on the owner's computer with 0.1.0a17** (Windows, Python 3.12.1, the real window toolkit):

- All checks: 199 ran, 2 skipped as meant for other systems, all passing. This is the first run of the
  marking window's checks on a real window toolkit.
- A new character with fine brown lashes on a small head with a lot of hair, drawn by the drawing model, went
  through both gates. The marking window was used on a real screen: zooming, and boxes drawn round her eyes,
  irises and mouth. In the owner's words it "works perfectly now".

**Not proven**: the marking window's ear boxes on a real character; an install on a fresh computer.

## 0.1.0a17 (2026-11-28): eyes, irises and mouths drawn by hand are used as drawn

- **What went wrong** (the owner's computer, the marking window's first use). Three things:
  1. She drew boxes round her character's irises, because the picture of what was found shows an iris as a
     blue box and both were wrong (pale irises that fade toward the bottom were found at half their height).
     The window only had "eye", and an eye's box was only somewhere to look, so her rig came back the same.
  2. A mouth box drawn by hand spoilt her hair. The code that takes a mouth box kept its numbers under the
     same names as the place her hair's colours are sampled from, so her hair was sampled at her mouth, its
     colours "could not be told apart", and her face and hair were split wrongly (smears when she looked
     about). The same slip was already in 0.1.0a1 for a mouth pointed out where no line is seen.
  3. The window sent back every box on show, the finder's own included, as if she had drawn them all.
  She took it for the secretary undoing her boxes; the secretary had no part in it.
- **Mended**:
  - `features.py`: the mouth's numbers have names of their own. An **iris** that was drawn is the round that
    fits its box (`_round_in`), and no more of it is lifted behind her lash than her lash hides. An **eye**
    that was drawn has its opening made as wide as its box and as low as its bottom, its top left where the
    underside of her lash was read (`_opening_as_drawn`); a box much narrower than the eye that was read
    there (an iris boxed as an eye) changes nothing and says so.
  - The marking window has **Left iris** and **Right iris**, and says which is which. Boxes that are hers are
    drawn thick; what the finder saw is drawn thin and is left to the finder unless she draws it again (or it
    is needed to make a pair with one she drew).
- **Tried and taken out**: reading a paler lash as lash inside the eye. It read her eyes narrower.
- **Checks**: an eye, an iris and a mouth as drawn; an iris alone; an iris outside her eye; an iris boxed as
  an eye; her hair's sampling place untouched by a mouth box, drawn or pointed out; only her own boxes sent.

**Proven** (build workspace): all checks pass with the stand-ins. On the owner's real drawing and her own
computer's cut-out of it, with the iris and mouth boxes she drew and eye boxes of mine, her rig was drawn here
at rest, half blinking, eyes shut, looking both ways and mouth open: both eyes shut fully, her irises are whole,
her mouth opens, and nothing smears. **Not proven**: not run on her computer; the marking window is still
untried on a real screen by me (she has used 0.1.0a16's).

## 0.1.0a16 (2026-11-28): a marking window that zooms

- **Asked for by the owner**: a way to zoom in on her drawing and draw boxes round her eyes, mouth and ears,
  for fine control when the finder gets a part wrong.
- **New** `kaliburforge_app/marker.py`: the marking window. A part is chosen and a box dragged round it; the
  wheel zooms where the pointer is (up to 12 screen pixels for one of her drawing's), the right button moves
  the picture, and boxes are kept in her drawing's own pixels. It opens with what the finder saw last time
  (`work/marks.json`) or her own marks. Opened from gate 2 with **Draw boxes round her parts (zooms in)...**.
- `kaliburforge/forge.py`: `boxes_from` tidies the boxes (eyes together, ears together, left is the picture's
  left); `send_rig_back(boxes=...)` keeps them in the job's `tweaks` with `drawn`, the names drawn as boxes.
  Marks by hand now reach the cut-out model too (they were added after it had been asked).
- `kaliburforge/features.py`, `pipeline.py`: `sure`, the hints a person drew. A mouth that was drawn is used as
  drawn; ears that were drawn are the finder's ears (or the cut-out model's) kept to the boxes, or all of her
  inside a box above her eye line where none was seen. Eyes that were drawn are looked for inside the boxes;
  their openings are still measured from the drawing, not taken from the box.
- The window's "Left out" message gives the reason about minors only when a word for a minor was left out
  (it said so for "feet" too).
- **Checks**: 4 new (boxes tidied and used as drawn, ears kept to their boxes, the window's sums for zooming
  and for where a box is drawn), and the window's walk through both gates now draws a mouth box zoomed in.

**Proven** (build workspace): all checks pass with the stand-in window toolkit. The owner's real drawing was
shown through the window's own drawing code, whole and zoomed, with boxes in place, and a rig was made from
boxes for all five parts. **Not proven**: the marking window has never been opened on a real screen: the
wheel, the right-button drag and how fast it redraws while dragging are untried.

## 0.1.0a15 (2026-11-28): fine, pale lashes are found

- **What went wrong** (the owner's computer, a new character drawn by the drawing model): "Her eyes could not be
  found", and pointing her eyes out by hand did not help. She has a small head and a lot of long hair, and
  fine brown lashes. How thick a lash must be was worked out from how wide the whole figure is, so her wide
  hair asked for a thicker lash than she has; one lash was also paler than a line of the drawing is taken to
  be. Eyes pointed out by hand were looked for by the very same rule, so the marks changed nothing.
- **Mended** (`kaliburforge/features.py`): when the usual way finds no pair of lashes, the finder looks again
  for finer and then paler ones, four steps in all. Eyes that were pointed out are looked for the same way,
  both eyes by the same step, until two lashes about as wide as each other are found. A drawing the usual way
  already read is read exactly as before, since the usual way is still tried first. The message for eyes that
  cannot be found no longer sends people to the secretary; it says to point them out.
- **Checks**: a new group of 4 in `tests/test_forge.py` (fine brown lashes on a wide figure: not seen the usual
  way, found by looking again, found when pointed out, and a drawing with no eyes still says so).

**Proven** (build workspace): all 198 checks pass with the stand-ins. Her real drawing and the cut-out her own
computer made of it were brought here: a rig is made from them both with and without marks by hand.
**Not proven**: not yet run on the owner's computer; her rig has not been looked at in motion. Her left eye's
opening is found a little narrow, which may show when she blinks.

## 0.1.0a14 (2026-11-28): "feet" kept out, and a hand edit mended

- `kaliburforge/secretary.py`: "feet" is now in `NEVER` (what the drawing model must not draw) and in a new list
  `UNWANTED` (words taken out of every job sheet). The words for minors are in `MINORS`; `BARRED` is both lists.
  The note about minors is now only written when a word for a minor was taken out.
- Why: a hand edit in the owner's testing folder left a stray quote mark on one line, so KaliburForge could not
  start, and had taken the words for minors out. The hand-edited file was kept in the owner's discard folder.
  The ship-ready copy never held it.

**Proven** (build workspace): all checks pass with the stand-ins, with 6 new lines of checking in the job
sheet's group. **Not proven**: not yet run on the owner's computer.

**Proven on the owner's computer with 0.1.0a13** (not written down before): all checks in the ship-ready copy
(191 ran, 2 skipped as meant for other systems), and the default character shown inside PostHawk over Spout2
with her moods set by the AI's own words.

## 0.1.0a13 (2026-11-28): the pass before sharing

**Proven on the owner's computer with 0.1.0a12**: all checks with the default character in place (191 ran, 2
skipped as meant for other systems); her mouth following the microphone; repainting; and Spout2 into OBS Studio
33.0.3. Spout2 had not worked in an earlier try because the plugin's source code had been downloaded instead of
its installer; the README now says which to take.

**Read through as a newcomer would, and put right**: the README (it still said the default character was to
come, and sent a newcomer to the test critter first; it now has a part on showing her in OBS), the roadmap (it
still said the model side was unproven), `THIRD_PARTY.md` (OBS and its Spout2 plugin named; what the drawing
model's licence says of pictures made with it, in its makers' words; the default character's art named),
`TESTED_ON.md` (the rows above).

**Checked**: every file in the folder that is not the owner's own is in `PROVENANCE.md`, and nothing else is.
All 194 checks pass here on a folder put together the way it is shared: the listed files and
`default\Makiyama\` as it is on the owner's computer, nothing else.

**No code changed** in this version, only the version's number.

## 0.1.0a12 (2026-11-28): the window checks no longer mind a default character

**Proven on the owner's computer with 0.1.0a11**: `Make the default character.bat` worked (Makiyama is in
`default\Makiyama\`), and 23 of the 24 groups of checks passed, the clean-room group with her folder in place.

**The one that failed, and why**: three checks in the window group expected "no rig yet" in a made-up home, and
found Makiyama, because the default character is looked for beside the program wherever the home is. The
program was right and the checks were wrong: they had only ever run with no default character. They now look
for her inside their made-up home. Run here both with a copy of her default character in place and without.

**Not proven**: this version's checks on her computer.

## 0.1.0a11 (2026-11-28): the owner's pruned filter mended, and her drawing model named

**Done by the owner by hand, on her computer** (taken into this version as she wrote it): with the default
character finished, she pruned the tag filter in `kaliburforge/secretary.py` down to the one rule she kept,
no children, and took the old rule's words out of the window, the checks and `docs/ART_RULES.md`.

**A fault in that edit, mended**: `BARRED = ("child")` is one word, not a list of one, so the program read it
letter by letter and left out every tag with a word starting with c, h, i, l or d ("long hair", "cat ears",
"dress"). It is a list again.

**Put back, on purpose, and said to the owner**: the other words for the same thing (toddler, loli, shota,
underage, preteen, teen, kid, baby, schoolgirl, schoolboy, young or little girl or boy, aged down). Her rule
is kept whole: KaliburForge does not make characters who are, or read as, minors. Nothing else is filtered.
The checks, README, ART_RULES and PROVENANCE now say what the program does.

**Her credits**: a character drawn before model names were written down now takes the drawing model's name
from the repainting part (the same model does both, as the owner confirmed for hers). Credits that already
name it are not touched. `Make the default character.bat` mends the old wording as it copies her.

**Proven here**: all 194 checks pass. **Not proven**: 0.1.0a10's and this version's steps on her computer.

## 0.1.0a10 (2026-11-28): the default character's step

**Proven on the owner's computer with 0.1.0a9**: all checks pass (191 ran, 2 skipped as meant for other systems,
real window toolkit). Her character was packed with the new credits (the secretary, the cut-out model and the
repainting model named by KaliburForge itself) and "works well" in KaliburOfKuda. The owner has named her the
default character.

**Built**: `Make the default character.bat` (`tools/make_default.py`). It lists the characters in `rigs`, asks
which one and under what name she is shared, shows the credits that will go out with her, and copies her to
`default\<her name>\`: her rig, her sheet, her preview and her `CREDITS.txt`, with her name set and a line added
that the models named are not part of KaliburOfKuda (`THIRD_PARTY.md` names each and its licence). Her own copy
in `rigs` is not touched; a character with no credits is turned down; a default character already there is
moved to `rigs`, never deleted. `PROVENANCE.md` now says the default character is the one piece of art shared.

**Proven here**: all 194 checks pass (24 groups; the new step is checked inside the maker's tools group). Tried
on a copy of the owner's real rig in a scratch folder: her four files came out whole, her sheet byte for byte.
**Not proven**: the step has not run on the owner's computer.

**Known**: her credits say a drawing model was used without its name (she was drawn before 0.1.0a9 wrote names
down). The same model's file is named in the repainting part of that line.

## 0.1.0a9 (2026-11-28): her credits name the models, and the day's faults are now checks

**Proven on the owner's computer with 0.1.0a8**: "she looks perfect now" in her words, on black and on white. A
gate 1 send-back with a note was also run by her on the real models, and the drawing came back changed as asked.

**Asked for by the owner, built**

- **Her credits.** `CREDITS.txt` (and the lines inside `rig.json`) now say, in this order: "AI-generated
  character art." where it is; who or what made her concept art; who brought it to KaliburForge; and a line
  KaliburForge writes itself naming every model it used on her (the secretary, the drawing model, the sketch
  model, the cut-out model, repainting), or saying that none was used. The two boxes in the window are now
  "Concept art by" and "brought in by". If the drawing model drew or repainted any of her, her art is marked
  AI-generated whatever was ticked. A character drawn by an older version says a drawing model was used without
  its name, since the name was not written down then.
- **Five checks from the faults she found** (on a harder made-up test drawing: pale blue-grey background, a
  white edge all round, pale irises, white fur in the ears, a trim across the shirt in the hair's colour with a
  lock over it): the white edge is cut away; ear fur and pale skin are kept; pale irises are found in both eyes
  at their own size; the trim stays on her shirt while the locks over it are hair; brows are lifted only when
  both sit alike.

**Faults the new checks found, mended**

- A pale iris was taken to be the whole opening of the eye (the eye's own dark edge was counted in). When the
  iris found runs the whole width of the eye, it is now looked for again clear of that edge. (A first try kept
  clear of the edge always; looked at close up on her drawing it left a dark line on the white of her eye, so it
  was not sent.)
- Background ringed in between her neck and a lock of hair was kept as part of her body when outlines ran
  together into a thick line beside it, and a white edge that pools where two of her edges meet was not taken
  for a rim. Both mended. Her drawing and the first Makiyama come out the same, part for part, pixel for pixel,
  as with 0.1.0a8 (all 14 parts of each compared here).

**Proven here**: all 194 checks pass (24 groups), with the stand-in window toolkit. **Not proven**: 0.1.0a9 has not run on the
owner's computer; the credits line has not been seen on a character made there with the real models.

**Not changed, on purpose**: the tag filter stays as it is until the default character is done (the owner's
word). Brows hidden under a fringe still do not move.

## 0.1.0a8 (2026-11-28): holes that 0.1.0a7 made

**A fault of 0.1.0a7's own making, seen by the owner and mended**: clearing the pale rim where her locks close it
in also cleared the white fur inside her ears and the pale skin between the locks of her fringe: they are pale
and colourless too. A pale piece is now cleared only when it lies against the background itself (or against
nothing) and is truly narrow, as a rim is. Found again here, and looked at on black for her drawing and the first
Makiyama: ears and forehead whole, the halo still gone.

A lesson kept: a rule that removes things is to be looked at on every test drawing, close up, before it is sent.

## 0.1.0a7 (2026-11-28): the pale rim round her

**Proven on the owner's computer with 0.1.0a6**: the pattern on her blouse stays with her blouse; "almost
perfect" in her words.

**Fault she saw, mended**: on a black background a white halo showed round her hair. The drawing model had left
a white edge round her, as round a sticker, and it is not the background's colour, so it was kept as hers. A
pale, colourless, thin rim lying against the background is now taken off with the background (a white sleeve is
pale too, but broad, and stays); where her locks close the rim in, it is cleared as a gap. The drawing model is
also told not to draw an outline or border round her. Looked at here on black, at rest and in mid-swing, for
her drawing and for the first Makiyama.

## 0.1.0a6 (2026-11-28): the trim on her blouse, and pale spots in her hair

**Proven on the owner's computer with 0.1.0a5**: both her eyes look about now, and most folds of her blouse stay
with her blouse.

**Faults she saw, mended** (found again here on her approved drawing, and looked at in mid-swing)

- The pattern across her blouse still swung with her hair. Below her chin, hair hangs: what is nowhere tall, and
  either lies wide across her or is thin and lies among a trim's own colours, is now let go, back to her clothes.
- Pale spots stayed behind among her locks when her hair swung. Three causes: the shine inside a lock was left
  out of her hair (small pale places inside hair are hair now, unless they show the background); gaps showing the
  background, joined to her clothes by a thread, were taken for body (cleared now); and other bits of body out
  among her locks (given to her hair now).

**Still wrong**: at a hard swing, a little of the plain fill behind her hair can show past her arms; a few thin
lines of the trim's edge are still hair's. Seen here without the cut-out model; with it, not yet seen.

## 0.1.0a5 (2026-11-28): her first rig from a drawn character

**Proven on the owner's computer with 0.1.0a4**: the character drawn from her sketch was made into a rig with the
models in use, and ran in KaliburOfKuda's see-through window. She moves and looks right.

**Faults she saw, both mended** (found again here on her approved drawing, and looked at after the change)

- One eye did not look about. Her irises are pale grey, nearer the white of her eyes than their own pupils, so
  the finder took one pupil's shadow for an iris and found none in the other eye. A pale iris is now told from
  the white by being a little darker than it, when the usual way gives nothing iris-like.
- Folds and outlines of her blouse were taken into her hair's picture and swung with it. Only what is broad
  somewhere now counts as hair (a lock is broad, a crease is thin), and only lines of no colour or of her
  hair's own hue join it. Where the cut-out model's hair agrees with ours, it trims ours.

**Still wrong**: the trim across her blouse is the colour of her hair, and some of it is still taken for hair
where her locks cross it (without the cut-out model; with it, not yet seen).

## 0.1.0a4 (2026-11-28): the first real sketch

**Proven on the owner's computer with 0.1.0a3**: a character drawn from the owner's own line sketch and
description, through the secretary and the drawing model, to gate 1. The drawing was good: it kept to her lines
and had none of the stray colour the test critter's crude sketch gave. So that fault was the sketch's.

**Mended**: making her rig, the finder took the crease of one eyelid for a brow (her true brow was under her
hair). Two brows are now lifted only when they sit alike over their eyes, each clear of its lash and both about
as high; otherwise they stay where they are drawn.

## 0.1.0a3 (2026-11-28): the second run of the models

**Proven on the owner's computer with 0.1.0a2**: every step of the longer check ran. The secretary now gives
whole tags. The drawing is an anime figure on white, no longer flat blocks.

**Still wrong, seen in that run's pictures**

- The drawing has stray shards of bright colour in her hair, and her shirt came out teal, not blue. Not yet
  understood; the test critter's sketch is very crude, so a real sketch is the next thing to try.
- Drawing again kept her the same but did not add what was asked for (a red scarf).
- Repainting painted rubbish. Cause found: the hidden patch was handed to the drawing model at about 300 pixels
  across, far below the size it draws at. **Mended**: a small place is now made bigger (up to four times) before
  it is repainted and brought back down after. Not yet run again.

**Also changed**: `Check the maker.bat` opens the folder of pictures when it is done.

## 0.1.0a2 (2026-11-28): the models' first run, and what it showed

**Proven on the owner's computer with 0.1.0a1** (Windows, Python 3.12, real window toolkit, both graphics cards)

- All the checks pass: 186 ran, 2 skipped as meant for other systems.
- `Set up the maker.bat` built `python\maker` and installed PyTorch 2.14.1 (cu126) and the model libraries.
- `Check the maker.bat`: every step worked on the first run. The painting helper found both cards (full
  precision on the Quadro P6000, half on the RTX 3060); the secretary wrote a job sheet and pointed at the test
  critter's eyes and mouth to within a few pixels; the drawing model drew, held to the sketch; the cut-out
  model cut her out.

**What that run showed, and what was changed**

- The drawing was held to the sketch line for line and came out as flat blocks of colour. A sketch is now held
  at 0.6 and only for the first 0.6 of the steps, after which she is drawn freely (`sketch_hold` and
  `sketch_until` in `data\forge.json`; new names, so the old setting kept there is not carried on).
- The secretary gave bare words ("long", "brown", "green") where the drawing model wants whole tags. It is now
  told so plainly, and bare words in its hair and eye lists are made whole whoever wrote them.
- `Check the maker.bat` now also draws again from its last drawing (what gate 1's send-back does) and repaints
  a hidden patch on the finishing card: the two model steps the first check did not reach. It draws at 768 x
  1088 in 24 steps, keeps each run's pictures in a folder of its own, and says what the drawing model was told.
- The drawing's progress now says which step it is on.

**Not proven**: the two new steps of the check, and whether the looser hold gives a good drawing. Both need the
next run on the owner's computer. No character has yet gone from a real sketch through both gates with models.

## 0.1.0a1 (2026-11-28): the first build

A new project. KaliburOfKuda V5 (3D) was closed as too uncanny; this is a 2D engine from the ground up, with
its own maker and a fresh program, and only the files `PROVENANCE.md` names carried over.

**Built**

- The engine (`kalibur2d`): the Rig2D format; a net of triangles per part; three bones (chest, neck, head) with
  shares by rule; our own head turn that keeps her outline and is held to 10 degrees; eyes with whites, irises
  that look, and lids that close to her lash line; a closed mouth and five drawn vowel mouths, one leading at a
  time, with a small jaw drop; hair and ears that sway on two chained springs each; drawing on the graphics
  card through our own OpenGL binding, or by the processor, to the same picture.
- KaliburOfKuda's program (`kalibur2d_app`): the control window, the three outputs (window, see-through
  window, Spout2), the inputs (mouse, pretend voice, microphone with vowels, hotkeys, other programs), carried
  from V5 and fitted to the new engine; a button that opens KaliburForge; a default character opened when no
  rig is chosen (none is shipped yet).
- KaliburForge (`kaliburforge`, `kaliburforge_app`): jobs kept in folders; the job sheet (the secretary's, or a
  plain one); drawing with the brain (held to a sketch; drawn again from the last drawing when sent back);
  gate 1; the finishing by our own ways (cut out, eyes by their lashes, face by skin colour, mouth and brows as
  strokes, hair by tones, neck kept from hair, parts split, hidden places filled, five mouths drawn, movement
  worked out, sheet packed); gate 2 with two ways to send a rig back (her eyes and mouth pointed out by hand,
  how far she sways); packing into `rigs\`. Card choice from `nvidia-smi`; models that share a card take turns.
- The model side: llama-server started, asked and stopped (`llama.py`); the painting helper
  (`workers/paint_worker.py`) for the drawing model, the sketch model, repainting and the cut-out model, run in
  a Python of its own (`python\maker`), set up by `tools/set_up_maker.py` and tried by `tools/check_maker.py`.
- The rules for every character, kept in code on every job sheet; the credit line written into every rig.
- 24 groups of checks (189 checks), and the records (`README.md`, `PROVENANCE.md`, `THIRD_PARTY.md`, `TESTED_ON.md`, `docs`).

**Proven** (in the build workspace: Linux, Python 3.13, software drawing)

- All 189 checks pass (24 groups), with the stand-in window toolkit (there is no screen there). Under Python 3.11
  and 3.12 without numpy or OpenCV, the 115 that need neither pass and the rest say why they were skipped.
- A real drawing (1152 x 1728, AI-generated with Grok by xAI, the owner's test character) was made into a rig by
  the plain ways in about 2.5 seconds, opened in under a second, and drawn at about 12 to 15 ms a picture at
  1080 pixels tall. Looked at in every pose: at rest she is her drawing; looking four ways, turning, tilting,
  blinking, winking, and the five mouths all read right.
- A whole job through both gates with stand-ins for the secretary and the painting helper, and through
  KaliburForge's window with a finished picture.

**Not proven**

- Nothing has run on the owner's computer yet: not the checks under Windows with a real screen, not the
  programs' windows, not drawing on a real graphics card.
- No real model has been run. `llama.py`, `painter.py` and `workers/paint_worker.py` are written against each
  library's documented use and checked with stand-ins only. Expect mending after `Check the maker.bat`.

**Mended on the way** (found by looking at the real drawing, or by the checks)

- Her neck, where it shows beside her chin, was taken for hair (hair the colour of shaded skin), which left a
  pale line under her chin when her mouth opened. The neck is now searched for from above her chin's lowest
  point, and below her mouth her face owns its own outline.
- Two drawings made in the same second took one file name, so the second replaced the first. Names are now
  never reused.
- The helpers' pipes were left open when a helper was stopped.

**Known to be wrong**: see `docs/ROADMAP.md`.
