# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The character cut from its background. Needs numpy and OpenCV.

A drawing for KaliburForge has a plain background (white, cream, any one colour). The background is whatever
can be reached from the drawing's top corners without crossing a line of the drawing: the search spreads from
the top edge, and down each side as far as the background's colour goes, through pixels close to the
background's colour. A white blouse on a white background is therefore still hers, because her outline lies
between them.

- Thin gaps in an outline are closed first (the search runs on a copy with the lines thickened by a pixel), and
  the background then grows back to the true edge.
- The edge is made soft over about a pixel, and the background's colour is taken out of the edge pixels, so she
  has no pale fringe on a dark background.
- A drawing that already has a see-through background is used as it is.

What this cannot know: a patch of background wholly ringed by her (between an arm and her side) when it has the
same colour as her clothes. The cut-out model, when there is one, settles those (layers.py).
"""
import numpy as np

from kalibur2d.errors import RigError

NEAR = 9.0          # how close to the background's colour counts as background (Lab units, 0 to 255 scale)
EDGE = 22.0         # and how close still counts where the search has already arrived (it creeps under soft edges)


def background_colour(bgr):
    """The background's colour (B, G, R), from the drawing's top corners and top edge."""
    h, w = bgr.shape[:2]
    k = max(min(h, w) // 40, 4)
    samples = np.concatenate([bgr[:k, :k].reshape(-1, 3), bgr[:k, -k:].reshape(-1, 3), bgr[:2].reshape(-1, 3)])
    return np.median(samples.astype(np.float32), axis=0)


def cut(picture):
    """(BGRA figure, note) from a BGR or BGRA drawing. RigError when no plain background can be found."""
    import cv2
    if picture.ndim == 3 and picture.shape[2] == 4 and (picture[..., 3] < 250).mean() > 0.02:
        alpha = picture[..., 3]
        if (alpha > 128).mean() < 0.01:
            raise RigError("This drawing is see-through everywhere: there is no character in it.")
        return picture.copy(), "The drawing already had a see-through background; it was used as it is."
    bgr = np.ascontiguousarray(picture[..., :3])
    h, w = bgr.shape[:2]
    back = background_colour(bgr)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    back_lab = cv2.cvtColor(np.uint8([[np.clip(back, 0, 255)]]), cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32)
    far = np.sqrt(((lab - back_lab) ** 2).sum(axis=2))
    plain = far < NEAR
    # the search runs where the background's colour is, with her lines thickened by a pixel so thin gaps hold
    open_ = cv2.erode(plain.astype(np.uint8), np.ones((3, 3), np.uint8))
    seeds = np.zeros((h, w), np.uint8)
    seeds[0, :] = 1
    for x in (0, w - 1):                                # down each side as far as the background's colour goes
        column = plain[:, x]
        stop = int(np.argmin(column)) if not column.all() else h
        seeds[:stop, x] = 1
    seeds &= open_
    if not seeds.any():
        raise RigError("This drawing has no plain background at its top corners. KaliburForge needs the character "
                       "on one plain colour (white is best), with nothing else in the picture.")
    count, labels = cv2.connectedComponents(open_, connectivity=4)
    reached = np.isin(labels, np.unique(labels[seeds > 0]))
    reached &= open_ > 0
    # grow back to the true edge, through pixels still near the background's colour
    near = far < EDGE
    for _ in range(3):
        reached = (cv2.dilate(reached.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & near | reached
    reached = _without_rim(reached, lab, max(int(0.022 * min(h, w)), 6))
    if reached.mean() > 0.97:
        raise RigError("No character was found in this drawing: it is nearly all background.")
    if reached.mean() < 0.03:
        raise RigError("Almost none of this drawing is plain background, so the character cannot be cut out of it.")
    solid = (~reached).astype(np.float32)
    alpha = cv2.GaussianBlur(solid, (0, 0), 0.7)
    alpha = np.clip((alpha - 0.25) / 0.6, 0.0, 1.0)             # soft over about a pixel, tight to her outline
    # take the background's colour out of the edge pixels: colour = (seen - background (1 - alpha)) / alpha
    a = alpha[..., None]
    clean = np.where(a > 0.02, (bgr.astype(np.float32) - back * (1 - a)) / np.maximum(a, 0.02), bgr)
    figure = np.dstack([np.clip(clean, 0, 255), alpha * 255.0]).astype(np.uint8)
    return figure, None


def _without_rim(reached, lab, depth):
    """The background with a pale rim round her added to it. Drawing models like to leave a white edge round a
    figure, as if she were a sticker; on any other background it shows as a halo. The rim is what is pale and of
    no colour, lies against the background, and is thin: a white sleeve at her edge is pale too, but broad, and
    stays hers. Her lines stop the rim wherever she has an outline."""
    import cv2
    pale = (lab[..., 0] > 232) & (np.hypot(lab[..., 1] - 128.0, lab[..., 2] - 128.0) < 9.0) & ~reached
    if not pale.any():
        return reached
    size = 2 * depth + 1
    broad = cv2.morphologyEx(pale.astype(np.uint8), cv2.MORPH_OPEN,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))) > 0
    broad = cv2.dilate(broad.astype(np.uint8), np.ones((size, size), np.uint8)) > 0
    thin = pale & ~broad
    rim = np.zeros_like(reached)
    grown = reached.copy()
    for _ in range(depth):                                  # inward from the background, through thin pale only
        step = (cv2.dilate(grown.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & thin & ~grown
        if not step.any():
            break
        grown |= step
        rim |= step
    return reached | rim


def box_of(alpha, least=8):
    """(x0, y0, x1, y1) round everything at least `least` solid, or None when nothing is."""
    ys, xs = np.nonzero(alpha >= least)
    if not len(ys):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def with_model(figure, mask, notes=None):
    """The figure with the cut-out model's say on patches our own search cannot settle: a patch of the
    background's colour that her outline rings wholly (between an arm and her side) is made see-through when the
    model says it is not her. Her outer edge stays our own, which is finer than the model's."""
    import cv2
    out = figure.copy()
    solid = figure[..., 3] > 128
    mine_only = solid & ~(np.asarray(mask) > 0)
    mine_only = cv2.morphologyEx(mine_only.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mine_only, connectivity=8)
    border = cv2.dilate((~solid).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    gone = 0
    for i in range(1, count):
        piece = labels == i
        if stats[i][4] >= 40 and not (piece & border).any():      # wholly inside her, and the model says not her
            out[..., 3][cv2.dilate(piece.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
            gone += 1
    if gone and notes is not None:
        notes.append(f"The cut-out model found {gone} patch{'es' if gone != 1 else ''} of background inside her "
                     "outline, now see-through.")
    return out
