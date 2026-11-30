# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""A part's mesh: the net of triangles it is bent with. Needs numpy.

The net is a lattice over the part's picture: places every `step` pixels across and down (and on its last row
and column), keeping the cells that have anything drawn in them or within `margin` pixels of them. Each kept cell
is two triangles, split along the diagonal from its top-left corner. So the net covers every pixel the part
draws, with a little to spare, whatever its outline, and never bridges a gap wider than a cell.

Places are measured in the picture's own pixels from its top left; pixel number k covers k to k + 1.
"""
import numpy as np


def lattice(alpha, step, margin=2):
    """(places, triangles) for a picture whose alpha (how solid each pixel is, any numbers: above 0 counts as
    drawn) is given. places: n x 2 floats (x, y); triangles: m x 3 whole numbers into places.
    A picture with nothing drawn gives no places and no triangles."""
    h, w = alpha.shape[:2]
    step = max(float(step), 1.0)
    xs = _stops(w, step)
    ys = _stops(h, step)
    drawn = np.zeros((h + 1, w + 1), np.int64)                 # how many drawn pixels lie above and left of a place
    drawn[1:, 1:] = np.cumsum(np.cumsum(np.asarray(alpha) > 0, axis=0, dtype=np.int64), axis=1)
    x0 = np.clip(np.floor(xs[:-1]).astype(int) - margin, 0, w)
    x1 = np.clip(np.ceil(xs[1:]).astype(int) + margin, 0, w)
    y0 = np.clip(np.floor(ys[:-1]).astype(int) - margin, 0, h)
    y1 = np.clip(np.ceil(ys[1:]).astype(int) + margin, 0, h)
    count = (drawn[y1][:, x1] - drawn[y0][:, x1] - drawn[y1][:, x0] + drawn[y0][:, x0])   # cells down x across
    keep = count > 0
    if not keep.any():
        return np.zeros((0, 2), np.float32), np.zeros((0, 3), np.uint32)
    across = len(xs)
    cy, cx = np.nonzero(keep)
    a = cy * across + cx                                        # each kept cell's corners, as lattice numbers
    b, c, d = a + 1, a + across, a + across + 1
    tris = np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, c], 1)])
    used = np.unique(tris)
    renumber = np.full(across * len(ys), -1, np.int64)
    renumber[used] = np.arange(len(used))
    gx, gy = np.meshgrid(xs, ys)
    places = np.stack([gx.ravel()[used], gy.ravel()[used]], 1).astype(np.float32)
    return places, renumber[tris].astype(np.uint32)


def _stops(length, step):
    """0, step, 2 step ... and the far edge itself, with no sliver of a last cell."""
    count = max(int(np.ceil(length / step - 0.25)), 1)
    stops = np.minimum(np.arange(count + 1) * step, length).astype(np.float64)
    stops[-1] = length
    return stops
