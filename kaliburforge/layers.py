# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""A drawing split into the parts a rig is made of, with what each part hides of the others painted in. Needs
numpy and OpenCV.

The parts, from the back to the front (the order they are drawn in):

    body          her neck, clothes and arms: everything below her jaw that is not hair
    ear_l, ear_r  ears on top of her head, when she has them (their roots carried on down behind her hair)
    white_l/_r    each eye's white, a little bigger than the eye's opening, with nothing of the iris in it
    iris_l/_r     each iris, made whole where the lash hid its top
    face          her face's skin, with a hole where each eye opens, and her lashes, brows and mouth taken off
    lid_l/_r      each eyelid: her skin's colour in the shape of the eye's opening (the engine squashes it flat)
    lash_l/_r     each upper lash
    brow_l/_r     each brow, when they were found
    mouth         her closed mouth's line
    hair          her hair, and whatever else of her head is left over (hair clips, her own ears)

What a part hides is painted in two ways:
- our own plain way: colour spread inward from what is seen round the hidden place, smoothly (a pyramid of
  averages: each hidden pixel takes the average of the seen pixels nearest to it, at whatever scale has any).
  Hidden places only ever show as a thin sliver beside a part that has moved, and for flat, cel-painted art a
  smooth spread reads rightly there.
- the painting model's way, when there is one (painter.py): it repaints her body where her hair covered it,
  so folds and trim carry on under the hair.
Which was used is said in the notes.
"""
import numpy as np

from . import features

EAR_ROOT = 0.22         # an ear on top of her head is carried on down this many eye-distances behind her hair
UNDER_HAIR = 0.14       # her face's skin runs on this far under her hair
BODY_MARGIN = 0.06      # her body runs on this far under her hair, beyond where it is seen


def _cv2():
    import cv2
    return cv2


def spread(colour, known):
    """`colour` (H x W x 3 floats) with every pixel that is not `known` given the average of the known pixels
    nearest to it. Known pixels keep their colour."""
    cv2 = _cv2()
    h, w = known.shape
    if not known.any():
        return colour.copy()
    levels = [(colour.astype(np.float32) * known[..., None], known.astype(np.float32))]
    while max(levels[-1][1].shape) > 1:
        c, k = levels[-1]
        size = (max((c.shape[1] + 1) // 2, 1), max((c.shape[0] + 1) // 2, 1))
        levels.append((cv2.resize(c, size, interpolation=cv2.INTER_AREA).reshape(size[1], size[0], 3),
                       cv2.resize(k, size, interpolation=cv2.INTER_AREA).reshape(size[1], size[0])))
    c, k = levels[-1]
    filled = c / np.maximum(k[..., None], 1e-6)
    for c, k in reversed(levels[:-1]):
        up = cv2.resize(filled, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR).reshape(c.shape)
        share = np.clip(k * 4.0, 0.0, 1.0)[..., None]           # where a quarter or more is known, trust it
        filled = np.where(k[..., None] > 1e-6, c / np.maximum(k[..., None], 1e-6), up) * share + up * (1 - share)
    return np.where(known[..., None], colour, filled).astype(np.float32)


def _grow(mask, into, steps):
    """`mask` grown step by step through pixels of `into` (a line of the drawing beside a part joins the part)."""
    cv2 = _cv2()
    mask = mask.copy()
    for _ in range(steps):
        mask |= (cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & into
    return mask


def _filled(mask):
    """`mask` with its holes filled in."""
    cv2 = _cv2()
    h, w = mask.shape
    padded = np.zeros((h + 2, w + 2), np.uint8)
    padded[1:-1, 1:-1] = mask
    outside = padded.copy()
    cv2.floodFill(outside, None, (0, 0), 2)
    return (outside != 2)[1:-1, 1:-1]


def _soft(mask, blur=0.8):
    """A mask as 0 to 255 with its edge softened over about a pixel."""
    cv2 = _cv2()
    return np.clip(cv2.GaussianBlur(mask.astype(np.float32), (0, 0), blur) * 255.0, 0, 255)


def _part(colour, alpha, pad=3):
    """(BGRA picture cut to what is drawn, [x, y] of its top left), or None when nothing is."""
    ys, xs = np.nonzero(alpha > 2)
    if not len(ys):
        return None
    h, w = alpha.shape
    x0, y0 = max(int(xs.min()) - pad, 0), max(int(ys.min()) - pad, 0)
    x1, y1 = min(int(xs.max()) + 1 + pad, w), min(int(ys.max()) + 1 + pad, h)
    picture = np.dstack([np.clip(colour[y0:y1, x0:x1], 0, 255), alpha[y0:y1, x0:x1]]).astype(np.uint8)
    return picture, [x0, y0]


def hair_mask(lab, solid, marks, extra, keep_out=None):
    """Her hair: what has her hair's tones (and the lines between its locks) and joins up with the hair above her
    eyes. keep_out: pixels that are known to be something else (her neck's skin and the lines round it)."""
    cv2 = _cv2()
    tones = extra["hair_labs"]
    if not tones:
        return np.zeros_like(solid)
    if keep_out is not None:
        solid = solid & ~keep_out
    like = np.zeros_like(solid)
    for tone in tones:
        like |= features.near(lab, tone) < features.HAIR_NEAR
        # hair in shadow keeps its hue and loses lightness: the same hue, a good deal darker, is hair too
        hue = np.hypot(lab[..., 1] - tone[1], lab[..., 2] - tone[2])
        like |= (hue < 7.0) & (lab[..., 0] > tone[0] - 70) & (lab[..., 0] < tone[0] + 15) & (lab[..., 0] > features.INK)
    like &= solid & (features.near(lab, extra["skin_lab"]) > features.SKIN_NEAR)
    ink = (lab[..., 0] < features.INK + 20) & solid
    apart = marks.face["apart"]
    k = max(int(apart / 28), 2) * 2 + 1
    joined = cv2.morphologyEx((like | ink).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)) > 0
    joined &= solid
    # lines count as hair only where hair is close by on both sides: open away thin runs of line alone
    core = cv2.morphologyEx(like.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)) > 0
    core = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    # a lock of hair is broad; a crease or an outline of her clothes that happens to have hair's tone is thin.
    # Only what is broad somewhere counts: the thin is kept just where it lies right against the broad
    broad = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_OPEN,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k + 2, k + 2))) > 0
    core &= cv2.dilate(broad.astype(np.uint8), np.ones((k, k), np.uint8)) > 0
    hx0, hy0, hx1, hy1 = extra["hair_seed"]
    count, labels = cv2.connectedComponents((core & solid).astype(np.uint8), connectivity=8)
    seeds = np.unique(labels[hy0:hy1, hx0:hx1])
    seeds = seeds[seeds > 0]
    if not len(seeds):
        return np.zeros_like(solid)
    sizes = np.bincount(labels.ravel(), minlength=count)
    keep = [i for i in seeds if sizes[i] > 0.0005 * solid.sum()]
    hair = np.isin(labels, keep)
    # hair's other pieces: ones the lines cut off from the rest but that lie against it
    near_hair = cv2.dilate(hair.astype(np.uint8), np.ones((2 * k + 1, 2 * k + 1), np.uint8)) > 0
    touching = np.unique(labels[near_hair & (labels > 0)])
    hair = np.isin(labels, touching) & (labels > 0)
    # the lines between her locks are hair's too, but only lines of no colour or of her hair's own hue: a dark blue
    # or red line beside a lock is her clothes' (embroidery, a ribbon), not her hair's
    grey = np.hypot(lab[..., 1] - 128.0, lab[..., 2] - 128.0) < 14.0
    for tone in tones:
        grey |= np.hypot(lab[..., 1] - tone[1], lab[..., 2] - tone[2]) < 10.0
    hair = _grow(hair, ink & joined & grey, max(k // 2, 2))
    # a pale, plain pixel that has none of her hair's tones is not hair (background or clothes between locks)
    far = np.full(solid.shape, np.inf, np.float32)
    for tone in tones:
        far = np.minimum(far, features.near(lab, tone))
    return hair & ~((far > 1.6 * features.HAIR_NEAR) & (lab[..., 0] > features.INK + 60))


def _hair_tidied(hair, lab, solid, apart, chin_y, back):
    """Her hair's mask put right in two ways the tones alone cannot settle.

    Below her chin, hair hangs: every lock is long from top to bottom somewhere. A band lying across her (a trim
    or a belt in her hair's colour) is not, so what is nowhere tall, and is thin or lies wide across her, is let go, back to her clothes.
    And the small pale places inside her hair (the shine on a lock) are hair, not holes: left out, they would stay
    behind as spots when her hair swings. A gap that shows the background through her hair is no such place."""
    cv2 = _cv2()
    h, w = hair.shape
    if not hair.any():
        return hair
    tall = max(int(0.22 * apart), 7)
    stands = cv2.morphologyEx(hair.astype(np.uint8), cv2.MORPH_OPEN, np.ones((tall, 1), np.uint8))
    reach = max(int(apart / 20), 3) * 2 + 1
    hangs = hair & (cv2.dilate(stands, np.ones((reach, reach), np.uint8)) > 0)
    below = np.zeros((h, w), bool)
    below[int(chin_y):, :] = True
    lying = (hair & below & ~hangs).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(lying, connectivity=8)
    k = max(int(apart / 28), 2) * 2 + 3
    broad = cv2.morphologyEx(lying, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    # a curl's turn lies too, and can be thin; but a trim's stripes lie among the trim's own colours (the blue and
    # orange of embroidery), which her hair and plain cloth never are
    tone = np.median(lab[hair][:, 1:3], axis=0)
    coloured = (np.hypot(lab[..., 1] - tone[0], lab[..., 2] - tone[1]) > 25.0) & solid & ~hair
    for i in range(1, count):
        piece = labels == i
        wide_and_flat = stats[i][2] > 0.6 * apart and stats[i][2] > 2.5 * stats[i][3]
        thin = not (piece & (broad > 0)).any()
        if thin and not wide_and_flat:
            x, y, pw, ph = stats[i][:4]
            pad = max(int(apart / 12), 6)
            box = (slice(max(y - pad, 0), y + ph + pad), slice(max(x - pad, 0), x + pw + pad))
            thin = coloured[box].sum() > 0.08 * (ph + 2 * pad) * (pw + 2 * pad)
        if wide_and_flat or thin:
            hair = hair & ~piece
    holes = _filled(hair) & ~hair & solid
    if holes.any():
        like_back = np.zeros((h, w), bool)
        if back is not None:
            like_back = np.sqrt(((lab - features.lab_colour(back)) ** 2).sum(axis=2)) < 12
        count, labels, stats, _ = cv2.connectedComponentsWithStats(holes.astype(np.uint8), connectivity=8)
        most = (0.35 * apart) ** 2
        for i in range(1, count):
            if stats[i][4] <= most:
                piece = labels == i
                if (piece & like_back).sum() < 0.5 * stats[i][4]:
                    hair = hair | piece
    return hair


def split(figure, marks, extra, back=None, painter=None, cut_model=None, notes=None):
    """{name: (BGRA picture, [x, y])} for a cut-out figure and its marks (features.find). back: the background's
    colour (B, G, R), to take away patches of it ringed by her hair. painter: painter.Painter, to repaint what her
    hair hides of her body (None: our own plain spread). cut_model: masks from the cut-out model by name
    ("hair", "ears"), used where our own way finds nothing. notes: a list that plain-word notes are added to."""
    cv2 = _cv2()
    notes = notes if notes is not None else []
    cut_model = cut_model or {}
    h, w = figure.shape[:2]
    colour = figure[..., :3].astype(np.float32)
    alpha = figure[..., 3].astype(np.float32)
    solid = alpha > 128
    lab = extra["lab"]
    face_marks = marks.face
    apart, axis = face_marks["apart"], face_marks["axis"]
    chin_x, chin_y = face_marks["chin"]
    ink = (lab[..., 0] < features.INK + 20) & solid
    thick = max(int(apart / 60), 2)
    parts = {}

    # ---- who has which pixel ---------------------------------------------------------------------------------
    eyes = extra["eyes"]
    opening = {s: e["opening"] for s, e in eyes.items()}
    lash = {}
    for s, e in eyes.items():
        # a lash's fine hairs are its own too: its line followed outward a little way, but never down into the
        # eye's opening nor off along a lock of hair
        x0, x1 = marks.eyes[s]["span"]
        lx0, ly0, lx1, ly1 = marks.eyes[s]["lash"]
        reach = max(int(0.14 * (lx1 - lx0)), 3)
        room = _box_mask((h, w), lx0 - reach // 2, ly0 - reach, lx1 + reach // 2, ly1 + reach // 2) & ~e["opening"]
        first = np.where(e["opening"].any(axis=0), np.argmax(e["opening"], axis=0), h)
        room &= np.arange(h)[:, None] <= first[None, :]
        lash[s] = _grow(e["lash"], ink & room, reach)
    eye_any = np.zeros((h, w), bool)
    for s in eyes:
        eye_any |= opening[s] | lash[s]
    ears = [m & solid for m in (extra.get("ears") or cut_model.get("ears") or [])]   # our own first; the model's
    ear_any = np.zeros((h, w), bool)
    for m in ears:
        ear_any |= m
    neck_skin = extra.get("neck", np.zeros((h, w), bool)) & solid
    round_neck = cv2.dilate(neck_skin.astype(np.uint8), np.ones((2 * thick + 3,) * 2, np.uint8)) > 0
    hair = hair_mask(lab, solid, marks, extra, keep_out=round_neck)
    if hair.sum() < 0.01 * solid.sum() and cut_model.get("hair") is not None:
        hair = cut_model["hair"] & solid                    # her hair's tones could not be read: the model's say
        notes.append("Her hair was found by the cut-out model (its colours could not be told apart).")
    elif cut_model.get("hair") is not None and hair.any():
        # the cut-out model's say trims ours: where it agrees with most of what we found and is no bigger, what we
        # called hair well outside its hair (a trim or a fold of her clothes in her hair's colour) is let go
        theirs = cut_model["hair"] & solid
        if (theirs & hair).sum() > 0.6 * hair.sum() and theirs.sum() < 1.5 * hair.sum():
            reach = max(int(apart / 14), 5) * 2 + 1
            trimmed = hair & (cv2.dilate(theirs.astype(np.uint8), np.ones((reach, reach), np.uint8)) > 0)
            if trimmed.sum() < hair.sum():
                notes.append("The cut-out model trimmed what was taken for her hair.")
            hair = trimmed
    hair = _hair_tidied(hair, lab, solid, apart, chin_y, back)
    hair &= ~eye_any & ~ear_any & ~round_neck
    face = extra["face"].copy()
    for s in eyes:
        face |= opening[s] | (lash[s] & _box_mask((h, w), marks.eyes[s]["span"][0], 0, marks.eyes[s]["span"][1], h))
    face = _filled(face) & solid & ~hair
    face = _grow(face, ink & ~hair, thick + 1)              # her face's outline is her face's
    face &= ~ear_any
    # below her mouth her face is in front of all that is round it, so there its outline is her face's whatever
    # colour it has: the soft pixels between her skin and the line, then the line itself. (Her chin's line then
    # moves with her chin when her mouth opens, and no sliver of it is left behind in her hair's picture.)
    low = np.zeros((h, w), bool)
    low[int(marks.mouth[3]) if marks.mouth else int(chin_y - 0.3 * apart):, :] = True
    edge = (cv2.dilate(face.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & solid & low & ~ear_any
    lower = _grow(face | edge, ink & low & ~ear_any, thick + 2)
    face |= lower & low
    hair &= ~face
    rest = solid & ~face & ~hair & ~ear_any
    # her body: what is left that joins up with what is below her collar
    count, labels = cv2.connectedComponents(rest.astype(np.uint8), connectivity=8)
    below = np.zeros((h, w), bool)
    below[int(min(marks.collar[1] + 0.3 * apart, h - 1)):, :] = True
    joined = np.unique(labels[below & rest])
    body = np.isin(labels, joined[joined > 0])
    neck = np.unique(labels[int(chin_y) + thick:int(chin_y) + thick + max(int(0.1 * apart), 3),
                            max(int(chin_x - 0.1 * apart), 0):int(chin_x + 0.1 * apart)])
    body |= np.isin(labels, neck[neck > 0])
    if neck_skin.any():
        ids = np.unique(labels[neck_skin & rest])
        body |= np.isin(labels, ids[ids > 0])
    loose = rest & ~body
    # patches of the background ringed by her are not her: loose ones anywhere, and ones beside her neck (above
    # her collar, with her hair along their edge) even when a line joins them to her clothes
    if back is not None:
        back_lab = features.lab_colour(back)
        like_back = (np.sqrt(((lab - back_lab) ** 2).sum(axis=2)) < 12) & rest & ~ink
        # and the pale rim a drawing model leaves round a figure, where her locks close it in
        # (only where it lies against the background itself or against nothing: pale skin between the locks of
        # her fringe and the white fur of an ear are pale too, and are hers)
        pale = ((lab[..., 0] > 232) & (np.hypot(lab[..., 1] - 128.0, lab[..., 2] - 128.0) < 9.0) & rest & ~ink)
        beside = cv2.dilate((like_back | ~solid).astype(np.uint8), np.ones((2 * thick + 3,) * 2, np.uint8)) > 0
        count_p, labels_p = cv2.connectedComponents(pale.astype(np.uint8), connectivity=8)
        rim_ids = np.unique(labels_p[beside & pale])
        size = 2 * max(int(0.007 * min(h, w)), 4) + 1           # and only where it is thin, as a rim is
        broad = cv2.morphologyEx(pale.astype(np.uint8), cv2.MORPH_OPEN,
                                 cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))) > 0
        # (thin nearly all the way along: a rim pools where two of her edges meet, and a little of it is broad
        # there, while a patch of fur or skin is broad through most of itself)
        all_p = np.bincount(labels_p.ravel(), minlength=count_p)
        broad_p = np.bincount(labels_p[broad], minlength=count_p)
        rim_ids = np.array([i for i in rim_ids if i > 0 and broad_p[i] <= 0.15 * all_p[i]], dtype=np.int64)
        like_back |= np.isin(labels_p, rim_ids)

        def patches_gone():
            """Make see-through the patches of background that are loose, or beside her neck with hair along them."""
            count2, labels2, stats, centres = cv2.connectedComponentsWithStats(like_back.astype(np.uint8), connectivity=8)
            gone = 0
            for i in range(1, count2):
                if stats[i][4] < 12:
                    continue
                piece = labels2 == i
                if not (piece & loose).any():
                    if centres[i][1] > marks.collar[1] or stats[i][1] + stats[i][3] > marks.collar[1] + 0.6 * apart:
                        continue
                    # her hair lies along it: a good share of what is round it, or (past outlines that run
                    # together into a thick line) beside it for most of its height
                    ring = (cv2.dilate(piece.astype(np.uint8), np.ones((2 * thick + 5,) * 2, np.uint8)) > 0) & ~piece
                    if (ring & hair).sum() < 0.25 * ring.sum():
                        beside_hair = cv2.dilate(hair.astype(np.uint8), np.ones((1, 8 * thick + 7), np.uint8)) > 0
                        rows_all = piece.any(axis=1)
                        if (piece & beside_hair).any(axis=1).sum() < 0.6 * rows_all.sum():
                            continue
                piece = (cv2.dilate(piece.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & rest
                loose[piece], body[piece], solid[piece] = False, False, False
                alpha[piece] = 0
                gone += 1
            return gone

        gone = patches_gone()
    # bits taken for her body that hang off it by a thread, out among her locks: the body proper is what stays in
    # one piece when thin joins are worn away. A bit mostly ringed by hair is hair's (it swings with it), or, if it
    # is the background's colour, a gap in her hair: left as body, it would stay behind as a pale spot
    worn = cv2.erode(body.astype(np.uint8), np.ones((2 * thick + 3,) * 2, np.uint8))
    count3, labels3, stats3, _ = cv2.connectedComponentsWithStats(worn, connectivity=8)
    if count3 > 1:
        main = labels3 == 1 + int(np.argmax(stats3[1:, 4]))
        proper = body & (cv2.dilate(main.astype(np.uint8), np.ones((4 * thick + 7,) * 2, np.uint8)) > 0)
        count4, labels4, stats4, _ = cv2.connectedComponentsWithStats((body & ~proper).astype(np.uint8), connectivity=8)
        cleared = 0
        for i in range(1, count4):
            piece = labels4 == i
            ring = (cv2.dilate(piece.astype(np.uint8), np.ones((2 * thick + 5,) * 2, np.uint8)) > 0) & ~piece
            if (ring & hair).sum() < 0.5 * ring.sum():
                continue
            body[piece] = False
            if back is not None and (piece & like_back).sum() > 0.5 * stats4[i][4]:
                solid[piece] = False
                alpha[piece] = 0
                cleared += 1
            else:
                hair[piece] = True
        if cleared:
            notes.append(f"{cleared} more gap{'s' if cleared != 1 else ''} in her hair {'were' if cleared != 1 else 'was'} "
                         "made see-through.")
    if back is not None:
        if gone:
            notes.append(f"{gone} patch{'es' if gone != 1 else ''} of the background showing through her hair "
                         f"{'were' if gone != 1 else 'was'} made see-through.")
    hair |= loose                                           # hair clips, her own ears: they go with her head

    # ---- her body, with what her head and hair hide of it painted in ------------------------------------------
    rows = np.arange(h)
    seen_rows = body.any(axis=1)
    left = np.where(seen_rows, np.argmax(body, axis=1), w).astype(np.float64)
    right = np.where(seen_rows, w - np.argmax(body[:, ::-1], axis=1), 0).astype(np.float64)
    reach = max(int(0.12 * apart), 3)
    for values, pick in ((left, np.minimum), (right, np.maximum)):          # the widest seen nearby
        for shift in range(1, reach + 1):
            values[:-shift] = pick(values[:-shift], values[shift:])
            values[shift:] = pick(values[shift:], values[:-shift])
    margin = BODY_MARGIN * apart
    cols = np.arange(w)[None, :]
    zone = (cols >= (left - margin)[:, None]) & (cols < (right + margin)[:, None]) & seen_rows[:, None]
    # her neck runs on up behind her jaw
    neck_rows = slice(int(chin_y) + thick, min(int(chin_y) + thick + max(int(0.08 * apart), 3), h))
    neck_cols = np.nonzero(body[neck_rows].any(axis=0))[0]
    if len(neck_cols):
        n0, n1 = int(neck_cols.min()), int(neck_cols.max()) + 1
        middle = neck_cols[np.abs(neck_cols - chin_x) < 0.6 * apart]
        if len(middle):
            n0, n1 = int(middle.min()), int(middle.max()) + 1
        zone[max(int(chin_y - 0.35 * apart), 0):int(chin_y) + thick, n0:n1] = True
    hidden = zone & ~body & (hair | face | ear_any)
    body_colour = spread(colour, body)
    if painter is not None and hidden.any():
        try:
            repainted = painter.repaint(np.clip(body_colour, 0, 255).astype(np.uint8), hidden)
            body_colour = np.where(hidden[..., None], repainted.astype(np.float32), body_colour)
            notes.append("What her hair hides of her body was repainted by the painting model.")
        except Exception as e:                              # the model could not: our own plain way stands
            notes.append(f"The painting model could not repaint under her hair ({e}); it was filled in plainly.")
    else:
        notes.append("What her hair hides of her body was filled in plainly (no painting model was used).")
    parts["body"] = _part(body_colour, np.maximum(np.where(body, alpha, 0), _soft(hidden) * (hidden | body)))

    # ---- the ears on top of her head --------------------------------------------------------------------------
    for name, mask in zip(("ear_l", "ear_r"), ears if len(ears) == 2 else []):
        ys, xs = np.nonzero(mask)
        root = int(EAR_ROOT * apart)
        ear_colour = spread(colour, mask)
        bottoms = np.where(mask.any(axis=0), h - np.argmax(mask[::-1], axis=0), 0)
        grown = mask.copy()
        for x in range(int(xs.min()), int(xs.max()) + 1):
            if bottoms[x]:
                grown[bottoms[x]:min(bottoms[x] + root, h), x] = True
        grown &= mask | hair | face                         # the root only where something covers it
        parts[name] = _part(ear_colour, np.where(mask, alpha, _soft(grown) * grown))

    # ---- her eyes -------------------------------------------------------------------------------------------
    skin_seen = extra["face"] & ~ink
    for s in eyes:
        hole = opening[s]
        iris = eyes[s]["iris"] if eyes[s]["iris"] is not None else np.zeros((h, w), bool)
        big = cv2.dilate(hole.astype(np.uint8), np.ones((2 * thick + 3,) * 2, np.uint8)) > 0
        box = _around(big, 6, (h, w))
        cut = (slice(box[1], box[3]), slice(box[0], box[2]))
        # the lower lid's line lies along the opening's bottom: it stays in the white's picture, as drawn, and
        # is no part of the iris, so it neither moves with the iris nor breaks when the iris moves off it
        last = np.where(hole.any(axis=0), h - np.argmax(hole[::-1], axis=0), 0)
        band = (np.arange(h)[:, None] >= (last - max(thick + 2, 4))[None, :]) & hole & ink
        core = iris & ~band
        white_known = (hole & ~iris & ~ink)[cut]
        if white_known.sum() < 12:                          # an eye that is all iris: a white is made up
            white_colour = np.full(colour[cut].shape, 245.0, np.float32)
        else:
            white_colour = spread(colour[cut], white_known)
        white_colour = np.where((hole & ~core)[cut][..., None], colour[cut], white_colour)
        whole = np.zeros((h, w, 3), np.float32)
        whole[cut] = white_colour
        parts[f"white_{s}"] = _part(whole, _soft(big))
        if core.any():
            ys, xs = np.nonzero(core)
            lift = max(int(0.3 * (ys.max() - ys.min() + 1)), 3)
            tall = core.copy()
            tops = np.where(core.any(axis=0), np.argmax(core, axis=0), -1)
            for x in range(int(xs.min()), int(xs.max()) + 1):   # its top, where the lash hid it
                if tops[x] >= 0:
                    tall[max(tops[x] - lift, 0):tops[x], x] = True
            if marks.eyes[s].get("iris_drawn"):             # drawn by hand: no more of it than her lash hides
                tall &= core | lash[s]
            parts[f"iris_{s}"] = _part(spread(colour, core & ~lash[s]), _soft(tall))
        # the lid: her skin's colour, in the opening's shape
        lid = cv2.dilate(hole.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        box = _around(lid, int(0.35 * apart), (h, w))
        cut = (slice(box[1], box[3]), slice(box[0], box[2]))
        # its colour is her eyelid's own: her skin just above the lash (her cheek below is lighter)
        first = np.where(hole.any(axis=0), np.argmax(hole, axis=0), h)
        hole_cols = np.nonzero(hole.any(axis=0))[0]
        first[:hole_cols[0]], first[hole_cols[-1] + 1:] = first[hole_cols[0]], first[hole_cols[-1]]
        above = np.arange(h)[:, None] < first[None, :]
        eyelid = skin_seen & above & ~hole & ~lash[s]
        if eyelid[cut].sum() < 30:
            eyelid = skin_seen & ~hole & ~lash[s]
        lid_colour = np.zeros((h, w, 3), np.float32)
        lid_colour[cut] = spread(colour[cut], eyelid[cut])
        parts[f"lid_{s}"] = _part(lid_colour, _soft(lid))
        parts[f"lash_{s}"] = _part(colour, _soft(lash[s], 0.6) * (cv2.dilate(lash[s].astype(np.uint8),
                                                                               np.ones((3, 3), np.uint8)) > 0))

    # ---- her mouth and brows: lines lifted off her face ---------------------------------------------------------
    lifted = np.zeros((h, w), bool)
    lines = {"mouth": marks.mouth}
    lines.update({f"brow_{s}": box for s, box in marks.brows.items()})
    L = lab[..., 0]
    k = max(int(apart / 5), 5) | 1
    darker = (cv2.blur(L, (k, k)) - L > 10) & solid
    for name, box in lines.items():
        if box is None:
            continue
        x0, y0, x1, y1 = box
        pad = max(thick + 1, 3)
        area = _box_mask((h, w), x0 - pad, y0 - pad, x1 + pad, y1 + pad)
        line = cv2.dilate((darker & area).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        line &= area & ~lash.get("l", lifted) & ~lash.get("r", lifted)
        if name != "mouth" and (line & face).sum() < 0.8 * line.sum():
            notes.append("A brow drawn over her hair was left where it is.")
            continue                                        # a brow drawn over her hair stays in her hair's picture
        line &= face
        if line.sum() < 6:
            continue
        lifted |= line
        parts[name] = _part(colour, _soft(line, 0.7) * (alpha / 255.0))

    # ---- her face: skin, with holes for her eyes, and everything lifted off it painted over with skin -----------
    # skin is painted a little way in under her hair where her hair lies over her face (her fringe, the locks
    # beside her cheeks), so no gap opens when her hair moves; below her mouth her hair is behind her, not over her
    under = (cv2.dilate(face.astype(np.uint8), np.ones((2 * int(UNDER_HAIR * apart) + 1,) * 2, np.uint8)) > 0) & hair
    under &= ~low
    both = cv2.morphologyEx((face | under).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
    under = (both & solid & ~face & ~low) | under             # and no hairline is left between the two
    off = lifted | lash.get("l", lifted) | lash.get("r", lifted)
    off = cv2.dilate(off.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0     # with their soft edges
    keep = face & ~off
    for s in eyes:
        keep &= ~opening[s]
    face_colour = spread(colour, keep & ~ink)
    face_colour = np.where((face & ~off)[..., None], colour, face_colour)
    face_alpha = np.maximum(np.where(face, alpha, 0), _soft(under) * (under | face))
    for s in eyes:
        face_alpha = np.minimum(face_alpha, 255.0 - _soft(opening[s], 0.7))
    parts["face"] = _part(face_colour, face_alpha)

    # ---- her hair -----------------------------------------------------------------------------------------------
    parts["hair"] = _part(colour, np.where(hair, alpha, 0))
    return {name: part for name, part in parts.items() if part is not None}


def _box_mask(shape, x0, y0, x1, y1):
    mask = np.zeros(shape, bool)
    mask[max(int(y0), 0):max(int(y1), 0), max(int(x0), 0):max(int(x1), 0)] = True
    return mask


def _around(mask, pad, shape):
    ys, xs = np.nonzero(mask)
    return [max(int(xs.min()) - pad, 0), max(int(ys.min()) - pad, 0),
            min(int(xs.max()) + 1 + pad, shape[1]), min(int(ys.max()) + 1 + pad, shape[0])]


def together(parts, size, order):
    """The parts laid back over each other in `order` on a see-through canvas of `size` (w, h): a BGRA picture.
    Drawn together, the parts should give the drawing back."""
    w, h = size
    out = np.zeros((h, w, 4), np.float32)
    for name in order:
        if name not in parts:
            continue
        picture, (x, y) = parts[name]
        ph, pw = picture.shape[:2]
        a = picture[..., 3:4].astype(np.float32) / 255.0
        under = out[y:y + ph, x:x + pw]
        under[..., :3] = picture[..., :3] * a + under[..., :3] * (1 - a)
        under[..., 3:4] = (a + under[..., 3:4] / 255.0 * (1 - a)) * 255.0
    return np.clip(out, 0, 255).astype(np.uint8)
