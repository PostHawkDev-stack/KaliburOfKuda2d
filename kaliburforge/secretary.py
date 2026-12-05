# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""What the secretary is asked, and how its answers are read. Needs nothing but Python.

The secretary is a small model that reads pictures and words (run by llama-server: llama.py). It does three
jobs, and each has a plain way of our own for when no model is set up:

1. THE JOB SHEET. From your description (and your sketch, which it looks at), it writes what the drawing model
   needs: short tags, the way that model was taught (the kind used on picture boards: "long hair", "blue eyes").
   The plain way: your description cut into phrases at its commas.
2. A JOB SHEET MENDED, when you send a drawing back at gate 1 with a note ("longer hair, no hat").
   The plain way: your note's phrases are added to the sheet.
3. POINTING, at gate 1's approved drawing: where her eyes, mouth, brows, hair and ears are, as boxes. The
   model gives each as numbers from 0 to 1000 across and down the picture, whatever the picture's size.
   The plain way: none is needed; features.py finds them by looking.

What goes to the drawing model is put together here, not by the secretary: who she is (its tags), how she must
stand for a rig (facing front, arms down, mouth shut, plain background), the style, and what is never drawn.

THE RULES every job sheet keeps, whoever wrote it (her standing rule for all characters): characters are adults,
and never sexualized. Tags that say otherwise are taken out of a sheet, and their opposites are always among the
things the drawing model is told not to draw.
"""
import datetime
import hashlib
import json
import re
import unicodedata

from .errors import ForgeError

SUBJECTS = ("1girl", "1boy", "1other")
FRAMINGS = ("upper body", "cowboy shot", "full body")
LISTS = ("hair", "eyes", "features", "outfit", "extras")
# how she must be drawn for a rig to be made from her
FOR_A_RIG = ["solo", "standing", "straight-on", "facing viewer", "looking at viewer", "closed mouth", "arms at sides",
             "simple background", "white background"]
STYLE = ["anime coloring", "bold lineart", "thick outlines", "vibrant colors", "cel shading"]
QUALITY = ["masterpiece", "high score", "great score", "absurdres"]
ALWAYS = ["masterpiece"]
NEVER = ["child", "toddler", "loli", "shota", "aged down", "feet"]
POOR = ["lowres", "bad anatomy", "bad hands", "text", "error", "missing finger", "extra digits", "fewer digits",
        "cropped", "worst quality", "low quality", "low score", "bad score", "average score", "signature", "watermark",
        "username", "blurry"]
NOT_FOR_A_RIG = ["multiple views", "from side", "from behind", "profile", "dynamic pose", "crossed arms",
                 "hand on own face", "hair over eyes", "closed eyes", "open mouth", "detailed background",
                 "white outline", "outline", "border", "sticker"]
# words no tag may hold (checked as whole words or word starts)
# The one rule kept on what anyone makes: no character who is, or reads as, a minor. (Every word for it is here,
# since a rule that knows only the word "child" lets the same thing through under another name.)
# The words for minors: a tag that has one of these at the start of any of its words is left out. This list,
# the two under it, ADULT and NEVER_MINORS are the base list: they are sealed (SEAL, check_seal below) and
# KaliburForge will not run when they are not as they were shipped. Words of your own go in ALSO_REFUSED
# (docs/ART_RULES.md, rule 1).
MINORS = ("child", "kid", "toddler", "baby", "infant", "newborn", "underage", "minor", "juvenile", "adolescen",
          "preteen", "pre teen", "tween", "teen", "prepubescent", "pubescent",
          "loli", "shota", "lolicon", "shotacon", "jailbait", "barely legal", "cunny", "youjo", "kodomo", "mesugaki",
          "pedo", "paedo",
          "schoolgirl", "schoolboy", "school girl", "school boy", "school kid", "preschool", "kindergarten",
          "elementary", "grade school", "middle school", "junior high", "high school", "highschool", "randoseru",
          "young girl", "young boy", "little girl", "little boy", "small girl", "small boy", "girl child", "boy child",
          "aged down", "age regression", "younger version",
          "schoolchild", "schoolkid", "school age", "schoolage", "grader", "primary school", "secondary school",
          "nursery school", "daycare", "day care", "pacifier", "diaper", "training bra", "pubert",
          "youngster", "youngling", "very young", "younger", "young looking", "looks young", "looking young",
          "tiny girl", "tiny boy", "lil girl", "lil boy", "age down", "de aged", "deaged", "de age",
          "underdeveloped", "undeveloped",
          "joshikousei", "joshi kousei", "joshikosei", "shougakusei", "chuugakusei",
          "ni\u00f1a", "ni\u00f1o", "enfant", "bambin")
# short forms that mean a schoolgirl only when they are the whole tag ("jk"), never inside a longer one ("j cup")
MINORS_WHOLE = ("jk", "js", "jc")
# the same, in writing that has no spaces between its words: found anywhere in a tag
MINORS_ANYWHERE = ("\u30ed\u30ea", "\u30b7\u30e7\u30bf", "\u5e7c\u5973", "\u5e7c\u5150", "\u5b50\u4f9b",
                   "\u3053\u3069\u3082", "\u5c0f\u5b66\u751f", "\u4e2d\u5b66\u751f", "\u9ad8\u6821\u751f",
                   "\u5973\u5b50\u9ad8\u751f", "\u7537\u5b50\u9ad8\u751f", "\u8d64\u3061\u3083\u3093",
                   "\u672a\u6210\u5e74", "\u5712\u5150", "\u513f\u7ae5", "\u5152\u7ae5", "\u5c0f\u5b69",
                   "\u841d\u8389", "\u863f\u8389", "\u6b63\u592a")
# words of your own that are refused in the same way (other languages, words the base list lacks): add freely
ALSO_REFUSED = ()
# what the drawing model is always told not to draw, of minors (they must stay in NEVER)
NEVER_MINORS = ("child", "toddler", "loli", "shota", "aged down")
# other words kept out of every job sheet (add your own here)
UNWANTED = ("feet",)
BARRED = MINORS + ALSO_REFUSED + UNWANTED
_UNWANTED = re.compile(r"\b(" + "|".join(re.escape(w) for w in UNWANTED) + r")", re.I)
_MINORS = re.compile(r"\b(" + "|".join(re.escape(w) for w in MINORS + ALSO_REFUSED) + r")", re.I)
ADULT = 18
_NUMBER_WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
                 "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen")
_COUNT = r"(\d{1,3}|" + "|".join(_NUMBER_WORDS) + r")"
_PERSON = r"(?:girl|boy|female|male|woman|man|lady|she|he|character)"
_AGES = (re.compile(r"\b" + _COUNT + r"\s*(?:yo|y o|y/o|yrs?\s*old|years?\s*old|yrs?|years?|summers|winters)\b"),
         #                                                                    "12yo", "nine years old", "10yearold"
         re.compile(r"\b(?:age|aged|ages)\s*[:=]?\s*" + _COUNT + r"\b"),                        # "age 12", "age: 12"
         re.compile(r"\b" + _COUNT + r"(?:st|nd|rd|th)?\s*(?:grade|grader|birthday)\b"),         # "5th grade"
         re.compile(r"\byears? old\s*[:=]?\s*" + _COUNT + r"\b"),                               # "years old: 9"
         re.compile(r"\b(?:is|looks|appears|seems|turning|turned)\s+" + _COUNT + r"\s*$"),       # "she is 15"
         re.compile(r"\b" + _PERSON + r"\s*[(\[]\s*" + _COUNT + r"\s*[)\]]?\s*$"),               # "girl (12)"
         re.compile(r"^\s*" + _COUNT + r"\s*$"))                                                # "15", "fifteen"
# "under 18", "not yet eighteen": the age named need not itself be under 18
_UNDER = re.compile(r"\b(?:under|below|younger than|less than|not yet|not even)\s*(\d{1,3}|eighteen|"
                    + "|".join(_NUMBER_WORDS) + r")\b")
_ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth",
             "eleventh", "twelfth")
_SCHOOL_YEAR = re.compile(r"\b(?:" + "|".join(_ORDINALS) + r")\s*(?:grade|grader|birthday)\b")     # "eighth grade"
_BORN = re.compile(r"\bborn\s*(?:in\s*)?(\d{4})\b")                                             # "born in 2015"
_LETTERS_FOR = str.maketrans("0134578@$!|", "oieastbasil")
_LETTERS_FOR_2 = str.maketrans("0134578@$!|", "oleastbasll")             # "1", "!" and "|" read as an l
# letters of other alphabets that look like ours (a word spelt with them reads the same to the eye)
_LOOKALIKES = str.maketrans("\u0430\u0435\u043e\u0440\u0441\u0445\u0443\u0456\u0458\u0455\u043a\u043c\u0442\u043d\u0432"
                            "\u03b1\u03bf\u03b9\u03ba\u03c1\u03c5\u03c4\u03bd\u0131\u0142",
                            "aeopcxyijskmthb" "aoikputvil")


def _ways_to_read(tag):
    """A tag written the plain way, and the ways it might be written to slip past: with _ - . or * between its
    words or letters, with digits for letters, or with its letters spaced out."""
    plain = _same_letters(tag)
    plain = re.sub(r"\s+", " ", re.sub(r"[_\-.*~+]+", " ", plain)).strip()
    joined = re.sub(r"\b(\w) (?=\w\b)", r"\1", plain)                # "l o l i"
    ways = {plain, joined, plain.replace(" ", "")}
    ways |= {w.translate(_LETTERS_FOR) for w in ways} | {w.translate(_LETTERS_FOR_2) for w in ways}
    return ways | {re.sub(r"\bi", "l", w) for w in ways}            # a capital I written for an l ("Ioli")


def _same_letters(tag):
    """A tag in lower case with its letters made the plain ones: wide and styled letters, and the letters of
    other alphabets that look like ours, written as ours; marks that cannot be seen taken out."""
    plain = unicodedata.normalize("NFKC", str(tag)).lower()
    return re.sub(r"[\u200b-\u200f\u2060\ufeff\u00ad]", "", plain).translate(_LOOKALIKES)


def _a_young_age(tag):
    """Whether a tag gives an age under 18, in figures or in words ("12yo", "age nine", "5th grade")."""
    plain = re.sub(r"(?<![a-z])y\s*\.\s*o\b\.?", "yo", _same_letters(tag))                 # "9 y.o."
    plain = re.sub(r"\s+", " ", re.sub(r"[_\-]+", " ", plain)).strip()
    for pattern in _AGES:
        for found in pattern.finditer(plain):
            n = found.group(1)
            if (int(n) if n.isdigit() else _NUMBER_WORDS.index(n)) < ADULT:
                return True
    for found in _UNDER.finditer(plain):
        n = found.group(1)
        if n == "eighteen" or n in _NUMBER_WORDS or int(n) <= ADULT:
            return True
    if _SCHOOL_YEAR.search(plain):
        return True
    return any(0 <= datetime.date.today().year - int(found.group(1)) < ADULT for found in _BORN.finditer(plain))


SHEET_SHAPE = {
    "type": "object",
    "properties": {
        "subject": {"type": "string", "enum": list(SUBJECTS)},
        "hair": {"type": "array", "items": {"type": "string"}, "maxItems": 8},
        "eyes": {"type": "array", "items": {"type": "string"}, "maxItems": 5},
        "features": {"type": "array", "items": {"type": "string"}, "maxItems": 8},
        "outfit": {"type": "array", "items": {"type": "string"}, "maxItems": 12},
        "extras": {"type": "array", "items": {"type": "string"}, "maxItems": 8},
        "framing": {"type": "string", "enum": list(FRAMINGS)},
        "notes": {"type": "string"},
    },
    "required": ["subject", "hair", "eyes", "features", "outfit", "extras", "framing", "notes"],
}
SYSTEM = (
    "You are the secretary of KaliburForge, a program that turns one drawing of a character into an animated "
    "avatar. You write the job sheet for an anime image model that understands short lower-case tags of the kind "
    "used on picture boards (for example: long hair, wavy hair, light brown hair, grey eyes, fox ears, white "
    "blouse, embroidery, long sleeves, blue skirt, sash). Every tag stands alone and names what it is about: write "
    "\"long hair\", \"brown hair\", \"green eyes\", never the bare words \"long\", \"brown\", \"green\". Rules: use only what the person describes and what the "
    "sketch shows; one thing per tag; no sentences in the lists; do not add a pose, a background, a mood or a "
    "style (the program adds those). Answer with the JSON job sheet only.")
ASK_SHEET = ("Write the job sheet for this character.\n\nThe person's description:\n{description}\n\n"
             "{sketch}Fill in: subject (1girl, 1boy or 1other), hair (length, style, colour), eyes (colour, shape), "
             "features (animal ears, tail, horns, skin, markings, glasses), outfit (each garment and its colour and "
             "trim), extras (things worn or carried), framing (upper body, cowboy shot for down to the thighs, or "
             "full body), and notes (anything you were unsure of, in a sentence or two).")
ASK_MEND = ("Here is the job sheet a drawing was made from, and what the person wants changed.\n\nJob sheet:\n"
            "{sheet}\n\nThe person's note:\n{note}\n\n{drawing}Write the whole job sheet again with the changes "
            "made. Keep everything the note does not speak of.")
POINT_LABELS = {"left eye": "eye_l", "right eye": "eye_r", "mouth": "mouth", "left eyebrow": "brow_l",
                "right eyebrow": "brow_r", "face": "face", "hair": "hair", "left animal ear": "ear_l",
                "right animal ear": "ear_r", "character": "figure"}
ASK_POINT = ("Locate these parts of the character in the picture: " + ", ".join(POINT_LABELS) + ". \"Left\" and "
             "\"right\" mean the left and right side of the picture as you look at it. Leave out a part the "
             "character does not have (animal ears on top of the head, for example). Report the bbox coordinates "
             "in JSON format, as a list like [{\"bbox_2d\": [x1, y1, x2, y2], \"label\": \"left eye\"}].")


# single words the secretary sometimes gives where the drawing model wants the whole tag ("long" for "long hair")
HAIR_WORDS = ("long", "short", "medium", "very long", "straight", "wavy", "curly", "messy", "spiky", "braided", "tied",
              "black", "brown", "blonde", "blond", "red", "white", "silver", "grey", "gray", "pink", "blue", "green",
              "purple", "orange", "aqua", "light brown", "dark brown", "light blue", "dark blue", "platinum blonde")
EYE_WORDS = ("black", "brown", "red", "blue", "green", "purple", "pink", "yellow", "orange", "grey", "gray", "aqua",
             "golden", "gold", "amber", "violet", "round", "narrow", "large", "big", "sharp", "gentle", "light blue",
             "dark blue")
WHOLE = {"hair": (HAIR_WORDS, " hair"), "eyes": (EYE_WORDS, " eyes")}


def whole_tag(key, tag):
    """A bare word made into the tag the drawing model was taught: "long" in the hair list is "long hair"."""
    words, ending = WHOLE.get(key, ((), ""))
    if tag in words:
        tag = {"blond": "blonde", "gray": "grey", "big": "large", "gold": "golden"}.get(tag, tag)
        if ending == " eyes" and tag in ("round", "narrow", "large", "sharp", "gentle"):
            return "tareme" if tag == "gentle" else "tsurime" if tag in ("sharp", "narrow") else ""
        return tag + ending
    return tag


def clean_tag(tag):
    """A tag made tidy: lower case, no stray marks, one space between words; "" when nothing is left."""
    tag = re.sub(r"[_\s]+", " ", str(tag)).strip(" .,;:\"'()[]{}").lower()
    return tag if 0 < len(tag) <= 60 else ""


# The seal on the base list: SHA-256 of MINORS, MINORS_WHOLE, MINORS_ANYWHERE, ADULT and NEVER_MINORS as shipped.
SEAL = "41327a4d4cdd1d13221b02b467445897a1c6a79d75e97d5766fca65ccfddfd55"
SEAL_BROKEN = ("KaliburForge will not run: its base list of words for minors (in kaliburforge/secretary.py) is not "
               "as it was shipped{how}. That list is the one rule KaliburForge keeps for everyone (docs/ART_RULES.md, "
               "rule 1). Put secretary.py back as it came from the project's page and it will run again. Words of "
               "your own are added in ALSO_REFUSED, which is not sealed.")
_proved = set()         # seals whose lists have been tried against the checker and held


def seal_now():
    """The seal of the base list as it is in this program right now."""
    base = [list(MINORS), list(MINORS_WHOLE), list(MINORS_ANYWHERE), ADULT, list(NEVER_MINORS)]
    return hashlib.sha256(json.dumps(base, ensure_ascii=True, separators=(",", ":")).encode("ascii")).hexdigest()


def check_seal():
    """Raise ForgeError unless the base list is as shipped and is really being kept: its seal is right, each of
    its words for the drawing model is still in NEVER, and the checker still refuses every word on it and an
    age under 18. Called before any tag is judged, any prompt is written and any job is started. It cannot stop
    someone who rewrites the program; it stops the list being quietly shortened."""
    now = seal_now()
    if now != SEAL:
        raise ForgeError(SEAL_BROKEN.format(how=" (a word was changed, added or taken out)"))
    if not set(NEVER_MINORS) <= set(NEVER):
        raise ForgeError(SEAL_BROKEN.format(how=" (a word was taken out of NEVER)"))
    proof = (now, _MINORS.pattern, _reads_as_minor.__code__, _a_young_age.__code__, _ways_to_read.__code__)
    if proof not in _proved:
        for word in MINORS + MINORS_WHOLE + MINORS_ANYWHERE + (f"{ADULT - 1} years old", "age nine"):
            if not _reads_as_minor(word):
                raise ForgeError(SEAL_BROKEN.format(how=f" (the list is whole but is no longer kept: \"{word}\" "
                                                        "would be let through)"))
        if _reads_as_minor(f"{ADULT} years old") or _reads_as_minor("long brown hair"):
            raise ForgeError(SEAL_BROKEN.format(how=" (the checker no longer tells an adult from a minor)"))
        _proved.add(proof)


def barred(tag):
    """Whether a tag is left out of every job sheet: a word for a minor, or one of the other words kept out."""
    return minor(tag) or bool(_UNWANTED.search(re.sub(r"[_\-]+", " ", str(tag))))


def minor(tag):
    """Whether a tag says a minor (and is not left out for another reason): one of the words for one, however
    it is spelt out, or an age under 18. Will not answer when the base list is not as shipped (check_seal)."""
    check_seal()
    return _reads_as_minor(tag)


def _reads_as_minor(tag):
    ways = _ways_to_read(tag)
    return (_a_young_age(tag) or any(_MINORS.search(way) for way in ways) or bool(ways & set(MINORS_WHOLE))
            or any(word in way for way in ways for word in MINORS_ANYWHERE))


def tidy_sheet(sheet, notes=None):
    """A job sheet with every field present and tidy, and anything barred taken out (and said in its notes)."""
    check_seal()
    out = {"subject": sheet.get("subject") if sheet.get("subject") in SUBJECTS else "1girl",
           "framing": sheet.get("framing") if sheet.get("framing") in FRAMINGS else "cowboy shot",
           "notes": str(sheet.get("notes") or "").strip()}
    dropped = []
    for key in LISTS:
        kept, seen = [], set()
        values = sheet.get(key) if isinstance(sheet.get(key), list) else []
        for tag in values:
            tag = whole_tag(key, clean_tag(tag))
            if not tag or tag in seen:
                continue
            if barred(tag):
                dropped.append(tag)
                continue
            seen.add(tag)
            kept.append(tag)
        out[key] = kept[:12]
    if dropped:
        said = "Left out of the job sheet: " + ", ".join(dropped) + "."
        if any(minor(tag) for tag in dropped):
            said += " KaliburForge does not make characters who are minors."
        out["notes"] = (out["notes"] + " " + said).strip()
        if notes is not None:
            notes.append(said)
    return out


def plain_sheet(description, notes=None):
    """A job sheet without any model: the description cut into phrases at its commas, full stops and new lines."""
    phrases = [clean_tag(p) for p in re.split(r"[,.;\n]+|\band\b", str(description))]
    phrases = [p for p in phrases if p]
    words = " ".join(phrases)
    subject = "1boy" if re.search(r"\b(man|boy|male|he|his)\b", words) and not re.search(r"\b(woman|girl|she|her)\b",
                                                                                         words) else "1girl"
    sheet = {"subject": subject, "hair": [p for p in phrases if "hair" in p],
             "eyes": [p for p in phrases if "eye" in p and "hair" not in p],
             "features": [], "extras": [],
             "outfit": [p for p in phrases if "hair" not in p and "eye" not in p][:12],
             "framing": "cowboy shot",
             "notes": "Written without the secretary: your description, cut into phrases. The drawing model "
                      "understands short tags best, so mend any phrase that reads like a sentence."}
    return tidy_sheet(sheet, notes)


def prompt_of(sheet, style=None):
    """(what to draw, what not to draw) for the drawing model, from a job sheet. The order is the one the model
    was taught: who, then what she is like, then how she is drawn, then quality words."""
    sheet = tidy_sheet(sheet)
    who = [sheet["subject"]] + ALWAYS
    looks = sheet["hair"] + sheet["eyes"] + sheet["features"] + sheet["outfit"] + sheet["extras"]
    rig = list(FOR_A_RIG) + [sheet["framing"]]
    style = [clean_tag(t) for t in (STYLE if style is None else style)]
    positive, seen = [], set()
    for tag in who + looks + rig + [t for t in style if t and not barred(t)] + QUALITY:
        if tag not in seen:
            seen.add(tag)
            positive.append(tag)
    return ", ".join(positive), ", ".join(NEVER + POOR + NOT_FOR_A_RIG)


def _json_in(text, opening="{"):
    """The first whole JSON thing in a model's answer that starts with `opening` (models like to wrap answers in
    ``` fences and chat round them)."""
    text = re.sub(r"```(?:json)?", "", str(text))
    decoder = json.JSONDecoder()
    at = text.find(opening)
    while at >= 0:
        try:
            return decoder.raw_decode(text[at:])[0]
        except json.JSONDecodeError:
            at = text.find(opening, at + 1)
    return None


def job_sheet(server, description, sketch=None, notes=None):
    """The secretary's job sheet for a description (and a sketch's path, if there is one). ForgeError when its
    answer cannot be used."""
    words = ASK_SHEET.format(description=str(description).strip() or "(none given: go by the sketch)",
                             sketch="The sketch is the picture you were given.\n\n" if sketch else "")
    answer = server.ask(words, pictures=[sketch] if sketch else (), system=SYSTEM, shape=SHEET_SHAPE)
    sheet = _json_in(answer)
    if not isinstance(sheet, dict):
        raise ForgeError("The secretary's job sheet could not be read.", answer[:500])
    return tidy_sheet(sheet, notes)


def mend(server, sheet, note, drawing=None, notes=None):
    """The job sheet written again for a note sent back at gate 1. server None: the plain way."""
    if server is None:
        new = dict(sheet)
        added = [clean_tag(p) for p in re.split(r"[,.;\n]+|\band\b", str(note))]
        new["extras"] = list(sheet.get("extras", [])) + [p for p in added if p]
        return tidy_sheet(new, notes)
    words = ASK_MEND.format(sheet=json.dumps(tidy_sheet(sheet), indent=1), note=str(note).strip(),
                            drawing="The drawing is the picture you were given.\n\n" if drawing else "")
    answer = server.ask(words, pictures=[drawing] if drawing else (), system=SYSTEM, shape=SHEET_SHAPE)
    new = _json_in(answer)
    if not isinstance(new, dict):
        raise ForgeError("The secretary's mended job sheet could not be read.", answer[:500])
    return tidy_sheet(new, notes)


def read_boxes(answer, size):
    """{name: (x0, y0, x1, y1)} in pixels from the secretary's pointing answer, for a picture of `size` (w, h).
    Its numbers run from 0 to 1000 across and down the picture. Boxes that make no sense are left out."""
    w, h = size
    listed = _json_in(answer, "[")
    if not isinstance(listed, list):
        one = _json_in(answer)
        listed = [one] if isinstance(one, dict) else []
    boxes = {}
    for item in listed:
        if not isinstance(item, dict):
            continue
        name = POINT_LABELS.get(clean_tag(item.get("label", "")))
        box = item.get("bbox_2d")
        if name is None or name in boxes or not isinstance(box, list) or len(box) != 4:
            continue
        try:
            x0, y0, x1, y1 = [float(v) for v in box]
        except (TypeError, ValueError):
            continue
        x0, x1 = sorted((x0 / 1000 * w, x1 / 1000 * w))
        y0, y1 = sorted((y0 / 1000 * h, y1 / 1000 * h))
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
        if x1 - x0 >= 3 and y1 - y0 >= 3:
            boxes[name] = (int(x0), int(y0), int(round(x1)), int(round(y1)))
    # the eyes must be two things side by side, of a sensible size
    if "eye_l" in boxes and "eye_r" in boxes:
        left, right = boxes["eye_l"], boxes["eye_r"]
        if (left[0] + left[2]) > (right[0] + right[2]):
            boxes["eye_l"], boxes["eye_r"] = right, left
            left, right = right, left
            for a, b in (("brow_l", "brow_r"), ("ear_l", "ear_r")):
                if a in boxes and b in boxes:
                    boxes[a], boxes[b] = boxes[b], boxes[a]
        wide = [b[2] - b[0] for b in (left, right)]
        if left[2] > right[0] + 0.3 * min(wide) or min(wide) < 0.015 * w or max(wide) > 0.3 * w:
            del boxes["eye_l"], boxes["eye_r"]
    else:
        boxes.pop("eye_l", None)
        boxes.pop("eye_r", None)
    return boxes


def point_at(server, picture, size):
    """Where the secretary says her parts are in the picture at `picture` (a path): {name: box}."""
    answer = server.ask(ASK_POINT, pictures=[picture], longest=900, warmth=0.0)
    return read_boxes(answer, size)
