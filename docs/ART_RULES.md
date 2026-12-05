# The rules for every character

These hold for every character made with KaliburForge or shared with KaliburOfKuda 2D: the made-up test
critter, the default character, and anything you share.

One thing is refused for everyone: KaliburForge will not make a character who is, or reads as, a minor
(rule 1). That check is built in, no setting turns it off, and its base list of words is sealed: if the list
is edited, KaliburForge does not run until the list is put back as it was shipped.

Beyond that, what you draw is yours to decide: the project's owner does not want to be the one censoring other
people's art. While the default character was being made, a wider list of barred tags was in place so that
she would be an adult and not sexualized, as she is. The owner took that wider list out once she was done; the
no-minors check stayed.

1. **No minors.** KaliburForge does not make characters who are, or read as, minors. Tags that say so are left
   out of every job sheet, whoever wrote them, and said.
2. **AI disclosure.** Anything made from AI-generated art says so. A rig made from art made with Grok (xAI)
   carries the lines "AI-generated character art." and "Concept art made with Grok by xAI." in its
   `CREDITS.txt`, and KaliburForge adds the name of every model it used on her itself (and marks her art as
   AI-generated whenever its drawing model drew or repainted any of it, whatever was ticked). Those lines go
   wherever the character is shown or shared.
3. **Your art stays yours.** Characters live in `rigs\`, drawings in `BaseArt\`, work in `jobs\`: none of it is
   in what is shared. The one exception is the single default character, in `default\`, shared on purpose with
   her credit beside her.

## Who is responsible for what

This says, in plain words, where the programs' part ends and yours begins. It covers KaliburForge (which
makes a character), KaliburOfKuda (which shows her) and PostHawk (which can put her on a stream).

**What the programs take on**

- **KaliburForge will not help make a character who is a minor.** This is the one thing it refuses, and it
  refuses it for everyone. It is built in so that the program cannot be used to make sexual pictures of
  children. Rule 1 and the list below it are how.
- **It says what is AI-generated**, and names the models that drew her, in her credits (rule 2).
- **It keeps your art on your own computer.** Your pictures, jobs and characters are not sent anywhere and are
  not in what is shared (rule 3).
- **KaliburOfKuda and PostHawk show the character they are given.** They do not make characters and do not
  judge them.

**What is yours**

- **The right to every picture you bring in.** Your own drawing, or one you have leave to use. The programs
  do not ask where a picture came from, and could not check the answer.
- **Real people.** If a picture is of a real person, or a character is made to look like one, that is yours to
  answer for: that it is you, or that you have that person's say-so.
- **Other people's characters.** The same goes for a character someone else owns.
- **What a drawing shows.** A list of words cannot see a picture. At gate 1 you are the one who looks at the
  drawing and decides whether a rig is made from it.
- **The models you use and the places you share.** Each AI model has its own licence, and each streaming site
  its own rules. Keeping to them is yours.
- **What you share.** A character you share goes out with her credits beside her.
- **A changed copy.** The licence lets anyone change this code. A changed copy is the work of whoever changed
  it, and what it makes is theirs to answer for.

**Why the line is drawn there**

The programs cannot know who you are, whose picture you have, or what you have leave to do, so they do not
pretend to judge it. What they can do is refuse to take part in one thing whoever is asking, and that is what
rule 1 is.

This page is plain words, not legal advice. The terms themselves are in `LICENSE`.

## How the program keeps them

- `kaliburforge/secretary.py` holds the lists. `ALWAYS` goes into every prompt for the drawing
  model; `NEVER` goes into every list of what it must not draw; `BARRED` (`MINORS`, the words for minors, and `UNWANTED`, other words kept out, such as "feet") is checked against every tag, whoever
  wrote it (the secretary, the plain way, or you by hand), and what is barred is left out and said.
- A word for a minor is caught at the start of any word of a tag, and also when it is written to slip past:
  with `_`, `-` or `.` between its words or letters, with its letters spaced out, with digits standing in
  for letters ("ch1ld", "1oli"), or with wide letters or look-alike letters from another alphabet. An age under
  18 is caught too, in figures or in words ("12yo", "age nine", "5th grade", "under 18", "she is 15", a bare
  "15", "born in" a year less than 18 years back); an age of 18 or over is let through.
- A few words in Japanese and Chinese writing, and in Spanish, French and Italian, are on the list. Other
  languages are not covered: add the words you know.
- What the list cannot do: it reads words, not pictures. A character described only by how she looks, with no
  word for an age, is not caught by it. `NEVER` tells the drawing model not to draw one all the same, and gate 1
  is where a person looks at the drawing before a rig is made from it.
- The list errs toward leaving out. "school uniform" is let through, "high school" and younger schools are
  not. A word left out by mistake can be said another way.
- **The base list is sealed.** `MINORS`, `MINORS_WHOLE`, `MINORS_ANYWHERE`, the age (`ADULT`, 18) and the
  minors' words the drawing model is always told not to draw (`NEVER_MINORS`) have a SHA-256 seal (`SEAL`,
  `check_seal` in `kaliburforge/secretary.py`). Before a tag is judged, a prompt is written or a job is
  started, the seal is checked, and so is that the checker still refuses every word on the list. If a word
  was changed, added or taken out, KaliburForge says so and does not run until `secretary.py` is put back
  as it came. Words of your own go in `ALSO_REFUSED`, which is not sealed: add to it freely.
- **What the seal cannot do.** The program is open code: someone who rewrites the check itself, or the seal
  with it, has made a different program and answers for it. The seal stops the list being shortened quietly
  or by mistake; it does not make the program tamper-proof, and nothing could.
- `kaliburforge/pipeline.py` writes the credit line into every rig's `CREDITS.txt` and `rig.json`.
- `tests/test_models.py` and `tests/test_forge_window.py` check both.

A rule in code is a floor, not a judge: it cannot see a picture. What a drawing shows is checked by you at
gate 1, before a rig is made from it.
