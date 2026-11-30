# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""How places move: the head's turn, the three bones and their weights, and what hangs. Needs numpy.

Every place is in canvas pixels (x right, y down). Our own sums, from first principles.

THE HEAD'S TURN. The head is treated as a round shape: an ellipse of half-width a and half-height b round a
centre. A turn of t to the side and p up or down moves each place inside it as a place on a ball would move, but
with the ball's outline kept where it is, so nothing opens at the head's edge and nothing behind it has to be
drawn. For a place (x, y) from the centre, u = x / (s a), v = y / (s b), where s is the part's "shell" (1: the
face's own shape; a little more for what lies over it). Inside u^2 + v^2 < 1:

    across:  its row's half-width h = sqrt(1 - v^2); its angle round the ball A = asin(u / h);
             A' = A + t (1 - (2A / pi)^2)      (the middle turns by t, the outline (A = +-90 degrees) not at all)
             u' = h sin A'
    up/down: the same down its column after the turn across: k = sqrt(1 - u'^2), B = asin(v / k),
             B' = B + p (1 - (2B / pi)^2), v' = k sin B'

Places outside do not move. A' stays in order along a row while |t| is under 45 degrees, so nothing folds;
KaliburOfKuda 2D turns a head 10 degrees at most. (V4 turned heads the same way; this is written anew.)

THE BONES. Three, each a pivot the part of the body below it turns about: the chest (its pivot at the bottom of
the drawing), the neck (at the collar) and the head (a little above the chin). A bone's own move is a turn
(roll, degrees, clockwise on the screen), a stretch across and down, and a shift, about its pivot; the neck's is
done after the chest's and the head's after the neck's, so the head rides the neck and the neck the chest.

WEIGHTS. A place is moved by a blend of the three bones' moves, by shares that add up to 1 (a general technique,
often called linear blend skinning). Each part's rule ("carry") gives its places their shares:
    head   the head alone
    body   the chest alone
    neck   t = 0 at the chin to 1 at the collar: head (1 - t)^2, neck 2 t (1 - t), chest t^2
    hang   the head at the chin and above; from there down it passes smoothly to the chest over `drop` pixels
           (hair that rests on the shoulders goes with the shoulders)
"""
import math

import numpy as np

YAW_MOST = math.radians(10.0)       # the furthest a head turns aside (her decision: 10 degrees)
PITCH_MOST = math.radians(8.0)      # and up or down
TILT_MOST = 8.0                     # degrees it leans to a shoulder at most


def turn(places, centre, size, shell, yaw, pitch):
    """`places` (n x 2) moved by a turn of `yaw` across and `pitch` down (radians), for a part on `shell`."""
    out = np.array(places, np.float64, copy=True)
    if shell <= 0 or (yaw == 0.0 and pitch == 0.0) or not len(out):
        return out
    a, b = size[0] * shell, size[1] * shell
    u = (out[:, 0] - centre[0]) / a
    v = (out[:, 1] - centre[1]) / b
    inside = u * u + v * v < 1.0
    if not inside.any():
        return out
    u, v = u[inside], v[inside]
    h = np.sqrt(np.maximum(1.0 - v * v, 1e-12))
    A = np.arcsin(np.clip(u / h, -1.0, 1.0))
    A = A + yaw * (1.0 - (2.0 * A / math.pi) ** 2)
    u2 = h * np.sin(A)
    k = np.sqrt(np.maximum(1.0 - u2 * u2, 1e-12))
    B = np.arcsin(np.clip(v / k, -1.0, 1.0))
    B = B + pitch * (1.0 - (2.0 * B / math.pi) ** 2)
    v2 = k * np.sin(B)
    out[inside, 0] = centre[0] + u2 * a
    out[inside, 1] = centre[1] + v2 * b
    return out


def turn_of(place, centre, size, shell, yaw, pitch):
    """How far one place moves by the turn: (dx, dy)."""
    moved = turn(np.array([place], np.float64), centre, size, shell, yaw, pitch)[0]
    return float(moved[0] - place[0]), float(moved[1] - place[1])


def own_move(pivot, roll=0.0, stretch=(1.0, 1.0), shift=(0.0, 0.0)):
    """A bone's own move as a 2 x 3 table M (place' = M [x, y, 1]): stretched across and down, then turned by
    `roll` degrees clockwise on the screen, about `pivot`, then shifted."""
    r = math.radians(roll)
    c, s = math.cos(r), math.sin(r)
    sx, sy = stretch
    m = np.array([[c * sx, -s * sy, 0.0], [s * sx, c * sy, 0.0]])
    m[:, 2] = (pivot[0] - m[0, 0] * pivot[0] - m[0, 1] * pivot[1] + shift[0],
               pivot[1] - m[1, 0] * pivot[0] - m[1, 1] * pivot[1] + shift[1])
    return m


def after(outer, inner):
    """The move that does `inner` first and `outer` after it (both 2 x 3 tables)."""
    out = np.empty((2, 3))
    out[:, :2] = outer[:, :2] @ inner[:, :2]
    out[:, 2] = outer[:, :2] @ inner[:, 2] + outer[:, 2]
    return out


def shares(carry, places, chin, collar, drop):
    """n x 3 shares (head, neck, chest) for a part's places, by its rule (see WEIGHTS above). chin and collar are
    canvas rows (y); drop is how far below the chin a hanging part has passed wholly to the chest."""
    n = len(places)
    out = np.zeros((n, 3))
    y = np.asarray(places, np.float64)[:, 1] if n else np.zeros(0)
    if carry == "head":
        out[:, 0] = 1.0
    elif carry == "body":
        out[:, 2] = 1.0
    elif carry == "neck":
        t = np.clip((y - chin) / max(collar - chin, 1.0), 0.0, 1.0)
        out[:, 0], out[:, 1], out[:, 2] = (1 - t) ** 2, 2 * t * (1 - t), t * t
    elif carry == "hang":
        t = smooth((y - chin) / max(drop, 1.0))
        out[:, 0], out[:, 2] = 1.0 - t, t
    else:
        raise ValueError(f'"{carry}" is not a way of carrying a part.')
    return out


def smooth(t):
    """0 below 0, 1 above 1, and a smooth S between (3 t^2 - 2 t^3)."""
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def hang(rows, start, end):
    """How far along a hanging part each row is: 0 at `start` (where it is fixed) and before, 1 at `end` (its
    free end) and beyond. `end` may be above `start` (an ear's tip is above its root)."""
    return smooth((np.asarray(rows, np.float64) - start) / (end - start))


def blend(places, moves, weights):
    """Each place moved by its shares of the bones' moves. moves: [head, neck, chest] 2 x 3 tables."""
    places = np.asarray(places, np.float64)
    out = np.zeros_like(places)
    for share, m in zip(weights.T, moves):
        if share.any():
            out += share[:, None] * (places @ m[:, :2].T + m[:, 2])
    return out
