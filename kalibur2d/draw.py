# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Drawing a rig's parts: on the graphics card through OpenGL (gl.py), or, when that cannot be used, by the
processor (slower). Both take the same things and give the same kind of picture: a frame (frames.py:
premultiplied BGRA, top row first, see-through round the character). Needs numpy; the processor's way needs
OpenCV as well.

Once, a Sheet: the rig's sheet of pictures, each place's spot on it, and the triangles in drawing order.

Each picture: where every place is now, in the picture's pixels (x right, y down), and how solid each is (1 as
drawn, 0 not at all: the mouth's pictures fade into each other this way). Triangles are drawn in order, each over
what is already there: colour' = colour x solid + what was there x (1 - alpha x solid). The sheet is kept
premultiplied (each colour already multiplied by its alpha), so soft edges blend rightly and a shrunk picture
never gets dark fringes.

The graphics card's way: one texture (the sheet, with its smaller copies made by the card for when the picture is
drawn small), one list of places sent each picture, one call to draw. The drawing is made upside down on the
card, so that reading it back gives the top row first with no copy to turn it.

OpenGL's rule is that a context belongs to one thread, and rigs are opened on one thread and drawn on another.
So the graphics card's drawer keeps a thread of its own, and every call to the card is made there.
"""
import queue
import threading

import numpy as np

from . import gl
from .imaging import premultiplied

WAIT = 20.0             # seconds to wait for the graphics card to get ready
PICTURE_WAIT = 10.0     # and for one picture
IDLE = 0.25             # seconds between looks at the hidden window's messages while nothing is drawn

_VERTEX = """#version 330 core
layout(location = 0) in vec2 at;
layout(location = 1) in vec2 spot;
layout(location = 2) in float solid;
uniform vec2 size;
out vec2 where;
out float how;
void main() {
    where = spot;
    how = solid;
    gl_Position = vec4(at.x / size.x * 2.0 - 1.0, at.y / size.y * 2.0 - 1.0, 0.0, 1.0);
}
"""
_FRAGMENT = """#version 330 core
in vec2 where;
in float how;
uniform sampler2D sheet;
out vec4 colour;
void main() {
    colour = texture(sheet, where) * how;
}
"""


class Sheet:
    """What is drawn. picture: BGRA, straight (it is premultiplied here, once); uv: each place's spot on it, 0 to
    1 across and down; triangles: m x 3, in drawing order; runs: where each part's triangles begin and end."""

    def __init__(self, picture, uv, triangles, runs=None):
        self.picture = np.ascontiguousarray(premultiplied(picture))
        self.uv = np.ascontiguousarray(uv, np.float32)
        self.triangles = np.ascontiguousarray(triangles, np.uint32)
        self.points = len(self.uv)
        # runs: (first, one past last) triangle of each part, in order. Within a run no triangle covers another.
        self.runs = list(runs) if runs is not None else [(0, len(self.triangles))]


class _OnTheCard:
    """Everything kept on the graphics card for one rig at one size. Made, used and closed on one thread."""

    def __init__(self, sheet, size):
        self.context = gl.Context()
        self.made = {"programs": [], "buffers": [], "arrays": [], "textures": [], "framebuffers": [],
                     "renderbuffers": []}
        try:
            self._make(sheet, size)
        except BaseException:
            self.close()
            raise

    def _make(self, sheet, size):
        c, g = self.context, self.context.gl
        self.W, self.H = size
        biggest = min(c.number(gl.MAX_RENDERBUFFER_SIZE) or 4096, c.number(gl.MAX_TEXTURE_SIZE) or 4096)
        pic = sheet.picture
        if max(self.W, self.H) > biggest or max(pic.shape[:2]) > biggest:
            raise gl.GLError(f"This graphics card handles pictures up to {biggest} pixels across, and this rig "
                             f"needs {max(self.W, self.H, *pic.shape[:2])}")
        self.count = int(sheet.triangles.size)
        n = sheet.points
        self.program = gl.program(g, _VERTEX, _FRAGMENT)
        self.made["programs"].append(self.program)
        g.glUseProgram(self.program)
        g.glUniform1i(g.glGetUniformLocation(self.program, b"sheet"), 0)
        g.glUniform2f(g.glGetUniformLocation(self.program, b"size"), float(self.W), float(self.H))
        gl.check(g, "making the shader ready")
        self.at, self.solid, spot, order = gl.names(g.glGenBuffers, 4)
        self.made["buffers"] += [self.at, self.solid, spot, order]
        for name, nbytes, data, use in ((self.at, n * 8, None, gl.STREAM_DRAW), (self.solid, n * 4, None, gl.STREAM_DRAW),
                                        (spot, n * 8, sheet.uv, gl.STATIC_DRAW)):
            g.glBindBuffer(gl.ARRAY_BUFFER, name)
            g.glBufferData(gl.ARRAY_BUFFER, nbytes, None if data is None else data.ctypes.data, use)
        self.array = gl.names(g.glGenVertexArrays)
        self.made["arrays"].append(self.array)
        g.glBindVertexArray(self.array)
        for place, buffer, width in ((0, self.at, 2), (1, spot, 2), (2, self.solid, 1)):
            g.glBindBuffer(gl.ARRAY_BUFFER, buffer)
            g.glEnableVertexAttribArray(place)
            g.glVertexAttribPointer(place, width, gl.FLOAT, 0, 0, None)
        g.glBindBuffer(gl.ELEMENT_ARRAY_BUFFER, order)
        g.glBufferData(gl.ELEMENT_ARRAY_BUFFER, sheet.triangles.nbytes, sheet.triangles.ctypes.data, gl.STATIC_DRAW)
        g.glBindVertexArray(0)
        g.glBindBuffer(gl.ARRAY_BUFFER, 0)
        gl.check(g, "giving it the rig's shape")
        self.texture = gl.names(g.glGenTextures)
        self.made["textures"].append(self.texture)
        g.glActiveTexture(gl.TEXTURE0)
        g.glBindTexture(gl.TEXTURE_2D, self.texture)
        g.glPixelStorei(gl.UNPACK_ALIGNMENT, 1)
        g.glTexImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, pic.shape[1], pic.shape[0], 0, gl.BGRA, gl.UNSIGNED_BYTE,
                       pic.ctypes.data)
        g.glGenerateMipmap(gl.TEXTURE_2D)
        for what, value in ((gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR), (gl.TEXTURE_MAG_FILTER, gl.LINEAR),
                            (gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE), (gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)):
            g.glTexParameteri(gl.TEXTURE_2D, what, value)
        gl.check(g, "giving it the rig's pictures")
        self.frame = gl.names(g.glGenFramebuffers)
        self.made["framebuffers"].append(self.frame)
        colour = gl.names(g.glGenRenderbuffers)
        self.made["renderbuffers"].append(colour)
        g.glBindRenderbuffer(gl.RENDERBUFFER, colour)
        g.glRenderbufferStorageMultisample(gl.RENDERBUFFER, 0, gl.RGBA8, self.W, self.H)
        g.glBindFramebuffer(gl.FRAMEBUFFER, self.frame)
        g.glFramebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, colour)
        status = g.glCheckFramebufferStatus(gl.FRAMEBUFFER)
        if status != gl.FRAMEBUFFER_COMPLETE:
            raise gl.GLError("The graphics card could not make the picture to draw in", f"framebuffer status {status:#x}")
        g.glBindFramebuffer(gl.FRAMEBUFFER, 0)
        g.glBindRenderbuffer(gl.RENDERBUFFER, 0)
        gl.check(g, "making the picture to draw in")
        self.pixels = np.empty((self.H, self.W, 4), np.uint8)

    def draw(self, at, solid):
        g = self.context.gl
        g.glBindFramebuffer(gl.FRAMEBUFFER, self.frame)
        g.glViewport(0, 0, self.W, self.H)
        g.glDisable(gl.DEPTH_TEST)
        g.glDisable(gl.CULL_FACE)
        g.glEnable(gl.BLEND)
        g.glBlendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
        g.glClearColor(0.0, 0.0, 0.0, 0.0)
        g.glClear(gl.COLOR_BUFFER_BIT)
        g.glUseProgram(self.program)
        g.glActiveTexture(gl.TEXTURE0)
        g.glBindTexture(gl.TEXTURE_2D, self.texture)
        g.glBindBuffer(gl.ARRAY_BUFFER, self.at)
        g.glBufferSubData(gl.ARRAY_BUFFER, 0, at.nbytes, at.ctypes.data)
        g.glBindBuffer(gl.ARRAY_BUFFER, self.solid)
        g.glBufferSubData(gl.ARRAY_BUFFER, 0, solid.nbytes, solid.ctypes.data)
        g.glBindVertexArray(self.array)
        g.glDrawElements(gl.TRIANGLES, self.count, gl.UNSIGNED_INT, None)
        g.glBindVertexArray(0)
        g.glPixelStorei(gl.PACK_ALIGNMENT, 1)
        g.glReadPixels(0, 0, self.W, self.H, gl.BGRA, gl.UNSIGNED_BYTE, self.pixels.ctypes.data)
        g.glBindFramebuffer(gl.FRAMEBUFFER, 0)
        gl.check(g, "drawing a picture")
        return self.pixels

    def idle(self):
        self.context.pump()

    def close(self):
        context, self.context = getattr(self, "context", None), None
        if context is None:
            return
        try:
            g = context.gl
            for program in self.made["programs"]:
                g.glDeleteProgram(program)
            gl.let_go(g.glDeleteVertexArrays, *self.made["arrays"])
            gl.let_go(g.glDeleteBuffers, *self.made["buffers"])
            gl.let_go(g.glDeleteTextures, *self.made["textures"])
            gl.let_go(g.glDeleteFramebuffers, *self.made["framebuffers"])
            gl.let_go(g.glDeleteRenderbuffers, *self.made["renderbuffers"])
        finally:
            context.close()


class _Thread:
    """One thread that owns an OpenGL context and makes every call to it. start() runs first, on the thread;
    what it gives back is handed to each job, its idle() is called between jobs (at least every IDLE seconds), and
    it is closed when the thread ends. (As V4's and V5's drawing thread did it.)"""

    def __init__(self, start, name="kalibur-draw", wait=WAIT):
        self._jobs = queue.Queue()
        self._ready = threading.Event()
        self._problem = None
        self._closed = False
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._run, args=(start,), name=name, daemon=True)
        self._thread.start()
        if not self._ready.wait(wait):
            self._closed = True
            self._jobs.put(None)
            raise gl.GLError(f"The graphics card did not start in {wait:.0f} seconds")
        if self._problem is not None:
            raise self._problem

    def _run(self, start):
        try:
            state = start()
        except gl.GLError as e:
            self._problem = e
            self._ready.set()
            return
        except Exception as e:                          # anything else: said briefly
            self._problem = gl.GLError("The graphics card could not be made ready", f"{type(e).__name__}: {e}")
            self._ready.set()
            return
        self._ready.set()
        try:
            while True:
                try:
                    job = self._jobs.get(timeout=IDLE)
                except queue.Empty:
                    state.idle()
                    continue
                if job is None:
                    break
                work, box = job
                try:
                    box[1] = work(state)
                except BaseException as e:
                    box[2] = e
                box[0].set()
                state.idle()
        finally:
            try:
                state.close()
            except Exception:
                pass

    def call(self, work, wait=PICTURE_WAIT):
        with self._lock:
            if self._closed:
                raise gl.GLError("Drawing on the graphics card has been closed")
            box = [threading.Event(), None, None]
            self._jobs.put((work, box))
        if not box[0].wait(wait):
            raise gl.GLError(f"The graphics card did not finish a picture in {wait:.0f} seconds")
        if box[2] is not None:
            raise box[2]
        return box[1]

    def close(self, wait=5.0):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._jobs.put(None)
        if wait > 0 and threading.current_thread() is not self._thread:
            self._thread.join(wait)


class GraphicsCard:
    """Draws on the graphics card (OpenGL 3.3 or later), on a thread of its own. GLError if it cannot."""

    kind = "graphics card"

    def __init__(self, sheet, size):
        self.size = (int(size[0]), int(size[1]))
        self.points = sheet.points
        held = {}

        def start():
            held["card"] = _OnTheCard(sheet, self.size)
            return held["card"]

        self._thread = _Thread(start)
        self.about = held["card"].context.about
        self.frame = np.zeros((self.size[1], self.size[0], 4), np.uint8)

    def draw(self, at, solid):
        at = np.ascontiguousarray(at, np.float32)
        solid = np.ascontiguousarray(solid, np.float32)
        if at.shape != (self.points, 2) or solid.shape != (self.points,):
            raise ValueError("draw() needs a place and a solidness for every point of the sheet.")
        np.copyto(self.frame, self._thread.call(lambda card: card.draw(at, solid)))
        return self.frame

    def close(self, wait=5.0):
        """Let go of the graphics card (wait: seconds to wait for its thread to end; 0 does not wait)."""
        self._thread.close(wait)


class Processor:
    """Draws with the processor: the same pictures, slower. For computers whose graphics card cannot be used, and
    for the checks. Each part of the sheet is drawn triangle by triangle: which triangle covers each pixel is
    found first (OpenCV fills them), then every covered pixel's colour is read from the sheet at once, one
    part after another."""

    kind = "processor"
    about = "the processor"

    def __init__(self, sheet, size):
        import cv2                                      # only this way of drawing needs it
        self.cv2 = cv2
        self.size = (int(size[0]), int(size[1]))
        self.sheet = sheet
        self.points = sheet.points
        h, w = sheet.picture.shape[:2]
        self.spot = sheet.uv.astype(np.float64) * (w, h)        # each place's spot on the sheet, in its pixels
        self.frame = np.zeros((self.size[1], self.size[0], 4), np.uint8)
        self._small = {}

    def _picture(self, shrink):
        """The sheet shrunk by 1, 2, 4...: a picture drawn small is read from a smaller copy, so it stays smooth."""
        level = 0
        while (2 << level) <= shrink and level < 4:
            level += 1
        if level not in self._small:
            pic = self.sheet.picture
            for _ in range(level):
                pic = self.cv2.resize(pic, (max(pic.shape[1] // 2, 1), max(pic.shape[0] // 2, 1)),
                                      interpolation=self.cv2.INTER_AREA)
            self._small[level] = np.ascontiguousarray(pic)
        return self._small[level], 1 << level

    def draw(self, at, solid):
        cv2 = self.cv2
        at = np.asarray(at, np.float64)
        solid = np.asarray(solid, np.float64)
        W, H = self.size
        out = np.zeros((H, W, 4), np.float32)
        for start, stop in self.sheet.runs:                     # one part at a time, in drawing order
            tris = self.sheet.triangles[start:stop].astype(np.int64)
            how = solid[tris].mean(axis=1)
            tris, how = tris[how > 0.002], how[how > 0.002]
            if not len(tris):
                continue
            a, b, c = at[tris[:, 0]], at[tris[:, 1]], at[tris[:, 2]]
            area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
            ok = np.abs(area) > 1e-6
            tris, how, a, b, c, area = tris[ok], how[ok], a[ok], b[ok], c[ok], area[ok]
            if not len(tris):
                continue
            corners = np.stack([a, b, c], 1)
            x0 = int(max(np.floor(corners[..., 0].min()) - 1, 0))
            y0 = int(max(np.floor(corners[..., 1].min()) - 1, 0))
            x1 = int(min(np.ceil(corners[..., 0].max()) + 1, W))
            y1 = int(min(np.ceil(corners[..., 1].max()) + 1, H))
            if x1 <= x0 or y1 <= y0:
                continue
            # each triangle's own map from a pixel to its spot on the sheet: spot = mx x + my y + m0
            sa, sb, sc = self.spot[tris[:, 0]], self.spot[tris[:, 1]], self.spot[tris[:, 2]]
            l1x, l1y = (c[:, 1] - a[:, 1]) / area, -(c[:, 0] - a[:, 0]) / area    # how b's share grows with x, y
            l2x, l2y = -(b[:, 1] - a[:, 1]) / area, (b[:, 0] - a[:, 0]) / area    # and c's
            mx = (sb - sa) * l1x[:, None] + (sc - sa) * l2x[:, None]
            my = (sb - sa) * l1y[:, None] + (sc - sa) * l2y[:, None]
            m0 = sa - mx * a[:, :1] - my * a[:, 1:2]
            shrink = float(np.median(np.sqrt(np.abs(mx[:, 0] * my[:, 1] - mx[:, 1] * my[:, 0]) + 1e-12)))
            picture, by = self._picture(shrink)
            which = np.full((y1 - y0, x1 - x0), -1, np.int32)
            near = np.round((corners - (x0, y0)) * 16).astype(np.int32)           # to a sixteenth of a pixel
            for i in range(len(tris)):
                cv2.fillConvexPoly(which, near[i], int(i), lineType=cv2.LINE_8, shift=4)
            ys, xs = np.nonzero(which >= 0)
            if not len(ys):
                continue
            t = which[ys, xs]
            px, py = xs + x0 + 0.5, ys + y0 + 0.5
            sx = (mx[t, 0] * px + my[t, 0] * py + m0[t, 0]) / by - 0.5
            sy = (mx[t, 1] * px + my[t, 1] * py + m0[t, 1]) / by - 0.5
            colour = self._read(picture, sx, sy)
            colour *= how[t][:, None]
            under = out[ys + y0, xs + x0]
            out[ys + y0, xs + x0] = colour + under * (1.0 - colour[:, 3:4] / 255.0)
        np.clip(out, 0, 255, out=out)
        self.frame[:] = (out + 0.5).astype(np.uint8)
        return self.frame

    def _read(self, picture, sx, sy):
        """The picture's colours at many spots at once (n x 4 floats), each blended from the four pixels round it."""
        cv2 = self.cv2
        n = len(sx)
        wide = 8192                                         # OpenCV reads spots laid out as a picture: rows of these
        rows = -(-n // wide)
        mx = np.full(rows * wide, -8.0, np.float32)
        my = np.full(rows * wide, -8.0, np.float32)
        mx[:n], my[:n] = sx, sy
        got = cv2.remap(picture, mx.reshape(rows, wide), my.reshape(rows, wide), cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        return got.reshape(rows * wide, 4)[:n].astype(np.float32)

    def close(self, wait=0.0):
        pass


def best(sheet, size, card=True):
    """(drawer, note): the graphics card's if it can be used (and card is True), else the processor's, with a note
    in plain words saying why (None when the graphics card draws)."""
    if card:
        try:
            return GraphicsCard(sheet, size), None
        except gl.GLError as e:
            return Processor(sheet, size), (
                f"Drawn by the processor, which is slow: the graphics card could not be used ({e}).")
    return Processor(sheet, size), "Drawn by the processor, as asked (slower than the graphics card)."

