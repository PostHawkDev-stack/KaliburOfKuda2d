# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""OpenGL through ctypes: KaliburOfKuda's own small binding to the graphics card's driver, with no library in
between. Needs nothing but Python to import. (Written for V4's 3D bodies, 4.0.1a6; here it draws 2D rigs.)

Every graphics card's driver speaks OpenGL, and Windows has always come with opengl32.dll, through which programs
reach it. KaliburOfKuda draws a rig with a few dozen of OpenGL's calls (version 3.3 or later), so it looks
them up itself and needs nothing installed:

- Context(): an OpenGL context of its own, current on the thread that makes it. OpenGL's rule is that a context
  belongs to one thread at a time, so kalibur2d/draw.py gives it a thread of its own and makes every call there.
  - Windows: a hidden window of a window class of our own (with its own device context, as OpenGL needs), and
    WGL: the driver's newest OpenGL, which on any graphics card of the last fifteen years is 3.3 or later.
  - Linux: EGL with no window at all. That is how the checks draw on a computer with no screen (Mesa's software
    OpenGL counts).
  - Anything else: a GLError (other operating systems come later: docs/ROADMAP.md).
- context.gl: the calls, by their OpenGL names (gl.glClear(...)), each with its argument types set, so a wrong
  call fails in Python rather than in the driver.
- program(gl, vertex, fragment), check(gl, doing): shaders made, and OpenGL's errors said in plain words.
- GLError: whatever went wrong, in plain words (what the driver said is kept as well).
"""
import ctypes
import os
import re
import sys

# OpenGL's own numbers for what KaliburOfKuda uses (as the OpenGL specification gives them)
DEPTH_BUFFER_BIT, COLOR_BUFFER_BIT = 0x0100, 0x4000
TRIANGLES = 0x0004
UNSIGNED_BYTE, UNSIGNED_INT, FLOAT = 0x1401, 0x1405, 0x1406
ARRAY_BUFFER, ELEMENT_ARRAY_BUFFER = 0x8892, 0x8893
STREAM_DRAW, STATIC_DRAW, DYNAMIC_DRAW = 0x88E0, 0x88E4, 0x88E8
FRAGMENT_SHADER, VERTEX_SHADER = 0x8B30, 0x8B31
COMPILE_STATUS, LINK_STATUS, INFO_LOG_LENGTH = 0x8B81, 0x8B82, 0x8B84
TEXTURE_2D, TEXTURE0 = 0x0DE1, 0x84C0
TEXTURE_MAG_FILTER, TEXTURE_MIN_FILTER, TEXTURE_WRAP_S, TEXTURE_WRAP_T = 0x2800, 0x2801, 0x2802, 0x2803
NEAREST, LINEAR, LINEAR_MIPMAP_LINEAR = 0x2600, 0x2601, 0x2703
CLAMP_TO_EDGE = 0x812F
RGBA, RGBA8, BGRA = 0x1908, 0x8058, 0x80E1
DEPTH_COMPONENT24 = 0x81A6
FRAMEBUFFER, READ_FRAMEBUFFER, DRAW_FRAMEBUFFER, RENDERBUFFER = 0x8D40, 0x8CA8, 0x8CA9, 0x8D41
COLOR_ATTACHMENT0, DEPTH_ATTACHMENT = 0x8CE0, 0x8D00
FRAMEBUFFER_COMPLETE = 0x8CD5
CULL_FACE, DEPTH_TEST, BLEND = 0x0B44, 0x0B71, 0x0BE2
ONE, SRC_ALPHA, ONE_MINUS_SRC_ALPHA = 1, 0x0302, 0x0303
FRONT, BACK = 0x0404, 0x0405
CW, CCW = 0x0900, 0x0901
LESS, LEQUAL = 0x0201, 0x0203
UNPACK_ALIGNMENT, PACK_ALIGNMENT = 0x0CF5, 0x0D05
MAX_TEXTURE_SIZE, MAX_RENDERBUFFER_SIZE, MAX_SAMPLES = 0x0D33, 0x84E8, 0x8D57
VENDOR, RENDERER, VERSION, SHADING_LANGUAGE_VERSION = 0x1F00, 0x1F01, 0x1F02, 0x8B8C
NO_ERROR = 0
ERRORS = {0x0500: "an unknown name (GL_INVALID_ENUM)", 0x0501: "a value out of range (GL_INVALID_VALUE)",
          0x0502: "a call at the wrong time (GL_INVALID_OPERATION)", 0x0505: "no memory left (GL_OUT_OF_MEMORY)",
          0x0506: "a picture buffer not ready (GL_INVALID_FRAMEBUFFER_OPERATION)"}
NEEDED = (3, 3)                     # the OpenGL version KaliburOfKuda's drawing needs

_E = _U = ctypes.c_uint             # GLenum, GLuint, GLbitfield
_I = ctypes.c_int                   # GLint, GLsizei
_F, _D, _B = ctypes.c_float, ctypes.c_double, ctypes.c_ubyte
_P, _S = ctypes.c_void_p, ctypes.c_char_p
_UP, _IP = ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_int)
_Z = ctypes.c_ssize_t               # GLsizeiptr and GLintptr: as wide as a pointer

#  name: (what it gives back, its arguments)
CALLS = {
    "glGetError": (_E, []),
    "glGetString": (_S, [_E]),
    "glGetIntegerv": (None, [_E, _IP]),
    "glViewport": (None, [_I, _I, _I, _I]),
    "glClearColor": (None, [_F, _F, _F, _F]),
    "glClearDepth": (None, [_D]),
    "glClear": (None, [_U]),
    "glEnable": (None, [_E]),
    "glDisable": (None, [_E]),
    "glCullFace": (None, [_E]),
    "glFrontFace": (None, [_E]),
    "glDepthFunc": (None, [_E]),
    "glDepthMask": (None, [_B]),
    "glBlendFunc": (None, [_E, _E]),
    "glPixelStorei": (None, [_E, _I]),
    "glReadPixels": (None, [_I, _I, _I, _I, _E, _E, _P]),
    "glFinish": (None, []),
    "glGenTextures": (None, [_I, _UP]),
    "glDeleteTextures": (None, [_I, _UP]),
    "glBindTexture": (None, [_E, _U]),
    "glTexImage2D": (None, [_E, _I, _I, _I, _I, _I, _E, _E, _P]),
    "glTexSubImage2D": (None, [_E, _I, _I, _I, _I, _I, _E, _E, _P]),
    "glTexParameteri": (None, [_E, _E, _I]),
    "glActiveTexture": (None, [_E]),
    "glGenerateMipmap": (None, [_E]),
    "glGenBuffers": (None, [_I, _UP]),
    "glDeleteBuffers": (None, [_I, _UP]),
    "glBindBuffer": (None, [_E, _U]),
    "glBufferData": (None, [_E, _Z, _P, _E]),
    "glBufferSubData": (None, [_E, _Z, _Z, _P]),
    "glGenVertexArrays": (None, [_I, _UP]),
    "glDeleteVertexArrays": (None, [_I, _UP]),
    "glBindVertexArray": (None, [_U]),
    "glEnableVertexAttribArray": (None, [_U]),
    "glVertexAttribPointer": (None, [_U, _I, _E, _B, _I, _P]),
    "glDrawElements": (None, [_E, _I, _E, _P]),
    "glCreateShader": (_U, [_E]),
    "glShaderSource": (None, [_U, _I, ctypes.POINTER(_S), _IP]),
    "glCompileShader": (None, [_U]),
    "glGetShaderiv": (None, [_U, _E, _IP]),
    "glGetShaderInfoLog": (None, [_U, _I, _IP, _S]),
    "glDeleteShader": (None, [_U]),
    "glCreateProgram": (_U, []),
    "glAttachShader": (None, [_U, _U]),
    "glBindAttribLocation": (None, [_U, _U, _S]),
    "glLinkProgram": (None, [_U]),
    "glGetProgramiv": (None, [_U, _E, _IP]),
    "glGetProgramInfoLog": (None, [_U, _I, _IP, _S]),
    "glDeleteProgram": (None, [_U]),
    "glUseProgram": (None, [_U]),
    "glGetUniformLocation": (_I, [_U, _S]),
    "glUniform1i": (None, [_I, _I]),
    "glUniform1f": (None, [_I, _F]),
    "glUniform2f": (None, [_I, _F, _F]),
    "glUniform3f": (None, [_I, _F, _F, _F]),
    "glUniform4f": (None, [_I, _F, _F, _F, _F]),
    "glGenFramebuffers": (None, [_I, _UP]),
    "glDeleteFramebuffers": (None, [_I, _UP]),
    "glBindFramebuffer": (None, [_E, _U]),
    "glFramebufferRenderbuffer": (None, [_E, _E, _E, _U]),
    "glCheckFramebufferStatus": (_E, [_E]),
    "glGenRenderbuffers": (None, [_I, _UP]),
    "glDeleteRenderbuffers": (None, [_I, _UP]),
    "glBindRenderbuffer": (None, [_E, _U]),
    "glRenderbufferStorageMultisample": (None, [_E, _I, _E, _I, _I]),
    "glBlitFramebuffer": (None, [_I, _I, _I, _I, _I, _I, _I, _I, _U, _E]),
}
# the oldest calls (OpenGL 1.0 and 1.1): Windows' opengl32.dll has these itself, and only these
OLDEST = frozenset(("glGetError", "glGetString", "glGetIntegerv", "glViewport", "glClearColor", "glClearDepth",
                    "glClear", "glEnable", "glDisable", "glCullFace", "glFrontFace", "glDepthFunc", "glDepthMask", "glBlendFunc",
                    "glPixelStorei", "glReadPixels", "glFinish", "glGenTextures", "glDeleteTextures",
                    "glBindTexture", "glTexImage2D", "glTexSubImage2D", "glTexParameteri"))
WINDOWS = os.name == "nt"
_FUNCTION = ctypes.WINFUNCTYPE if WINDOWS else ctypes.CFUNCTYPE      # OpenGL's calling convention


class GLError(RuntimeError):
    """OpenGL could not be used, or something went wrong in it, in plain words. `said`: the driver's own words."""

    def __init__(self, words, said=""):
        super().__init__(f"{words} ({said})" if said else words)
        self.words, self.said = words, said


class Calls:
    """OpenGL's calls, looked up (with lookup(name) -> address) once a context is current."""

    def __init__(self, lookup):
        missing = []
        for name, (gives, takes) in CALLS.items():
            address = lookup(name)
            if not address:
                missing.append(name)
                continue
            setattr(self, name, _FUNCTION(gives, *takes)(address))
        if missing:
            raise GLError("This graphics driver's OpenGL lacks calls KaliburOfKuda's drawing needs (OpenGL "
                          f"{NEEDED[0]}.{NEEDED[1]}'s)", ", ".join(missing[:5]) + (" ..." if len(missing) > 5 else ""))

    def text(self, which):
        got = self.glGetString(which)
        return got.decode("utf-8", "replace") if got else ""


def version_of(text):
    """'4.6.0 NVIDIA 551.86' -> (4, 6); (0, 0) if it says no version."""
    found = re.match(r"\D*(\d+)\.(\d+)", text or "")
    return (int(found.group(1)), int(found.group(2))) if found else (0, 0)


class Context:
    """An OpenGL context of our own, current on the thread that made it (use and close it on that thread only).
    gl: its calls. about: which graphics card and driver, in words. version: (major, minor)."""

    def __init__(self):
        if WINDOWS:
            self._own = _Windows()
        elif sys.platform.startswith("linux"):
            self._own = _Egl()
        else:
            raise GLError("Drawing on the graphics card is ready for Windows (and Linux, for the checks) so far")
        try:
            self.gl = Calls(self._own.lookup)
            self.vendor, self.renderer = self.gl.text(VENDOR), self.gl.text(RENDERER)
            self.version_text = self.gl.text(VERSION)
            self.version = version_of(self.version_text)
            if self.version < NEEDED:
                raise GLError(f"This computer's OpenGL is version {self.version[0]}.{self.version[1]} "
                              f"({self.renderer or 'no graphics driver'}); KaliburOfKuda's drawing needs "
                              f"{NEEDED[0]}.{NEEDED[1]} or later. Is the graphics card's own driver installed?")
        except BaseException:
            self._own.close()
            raise
        self.about = f"{self.renderer or 'a graphics card'}, OpenGL {self.version[0]}.{self.version[1]}"

    def pump(self):
        """On Windows, answer the hidden window's messages (call it now and then, on the context's thread)."""
        pump = getattr(self._own, "pump", None)
        if pump is not None:
            pump()

    def number(self, which):
        out = ctypes.c_int(0)
        self.gl.glGetIntegerv(which, ctypes.byref(out))
        return out.value

    def close(self):
        """Let go of the context and everything made in it (on the thread that made it)."""
        own, self._own = getattr(self, "_own", None), None
        if own is not None:
            own.close()


# ---- Windows: a hidden window and WGL ----------------------------------------------------------------------------
_CLASS = "KaliburOfKuda2D"
_CS_OWNDC = 0x0020
_ERROR_CLASS_ALREADY_EXISTS = 1410
_FAILED = (0, 1, 2, 3, -1, (1 << 64) - 1, (1 << 32) - 1)     # what some drivers give back for "no such call"


class _Windows:
    def __init__(self):
        from ctypes import wintypes as wt

        class PFD(ctypes.Structure):                    # PIXELFORMATDESCRIPTOR
            _fields_ = [("nSize", wt.WORD), ("nVersion", wt.WORD), ("dwFlags", wt.DWORD)] + \
                       [(name, wt.BYTE) for name in ("iPixelType", "cColorBits", "cRedBits", "cRedShift",
                                                     "cGreenBits", "cGreenShift", "cBlueBits", "cBlueShift",
                                                     "cAlphaBits", "cAlphaShift", "cAccumBits", "cAccumRedBits",
                                                     "cAccumGreenBits", "cAccumBlueBits", "cAccumAlphaBits",
                                                     "cDepthBits", "cStencilBits", "cAuxBuffers", "iLayerType",
                                                     "bReserved")] + \
                       [("dwLayerMask", wt.DWORD), ("dwVisibleMask", wt.DWORD), ("dwDamageMask", wt.DWORD)]

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [("style", wt.UINT), ("lpfnWndProc", ctypes.c_void_p), ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
                        ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
                        ("lpszClassName", wt.LPCWSTR)]

        self.hwnd = self.hdc = self.ctx = None
        u = self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        g = ctypes.WinDLL("gdi32")
        o = self.opengl32 = ctypes.WinDLL("opengl32")
        k = ctypes.WinDLL("kernel32")
        k.GetModuleHandleW.restype, k.GetModuleHandleW.argtypes = wt.HMODULE, [wt.LPCWSTR]
        k.GetProcAddress.restype, k.GetProcAddress.argtypes = ctypes.c_void_p, [wt.HMODULE, ctypes.c_char_p]
        self._proc_in_dll = lambda name: k.GetProcAddress(o._handle, name)
        u.RegisterClassW.restype, u.RegisterClassW.argtypes = wt.ATOM, [ctypes.POINTER(WNDCLASSW)]
        u.CreateWindowExW.restype = wt.HWND
        u.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
        u.GetDC.restype, u.GetDC.argtypes = wt.HDC, [wt.HWND]
        u.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
        u.DestroyWindow.argtypes = [wt.HWND]
        g.ChoosePixelFormat.argtypes = [wt.HDC, ctypes.POINTER(PFD)]
        g.SetPixelFormat.argtypes = [wt.HDC, ctypes.c_int, ctypes.POINTER(PFD)]
        o.wglCreateContext.restype, o.wglCreateContext.argtypes = ctypes.c_void_p, [wt.HDC]
        o.wglMakeCurrent.restype, o.wglMakeCurrent.argtypes = wt.BOOL, [wt.HDC, ctypes.c_void_p]
        o.wglDeleteContext.argtypes = [ctypes.c_void_p]
        o.wglGetProcAddress.restype, o.wglGetProcAddress.argtypes = ctypes.c_void_p, [ctypes.c_char_p]
        u.PeekMessageW.restype = wt.BOOL
        u.PeekMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT]
        u.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
        u.DispatchMessageW.restype, u.DispatchMessageW.argtypes = ctypes.c_ssize_t, [ctypes.POINTER(wt.MSG)]
        self._message = wt.MSG()
        instance = k.GetModuleHandleW(None)
        kind = WNDCLASSW()
        kind.style = _CS_OWNDC
        kind.lpfnWndProc = ctypes.cast(u.DefWindowProcW, ctypes.c_void_p).value     # Windows' own: nothing of ours runs
        kind.hInstance = instance
        kind.lpszClassName = _CLASS
        if not u.RegisterClassW(ctypes.byref(kind)) and ctypes.get_last_error() != _ERROR_CLASS_ALREADY_EXISTS:
            raise GLError("Windows could not make the hidden window that drawing on the graphics card needs",
                          f"RegisterClass, error {ctypes.get_last_error()}")
        try:
            self.hwnd = u.CreateWindowExW(0, _CLASS, "KaliburOfKuda 2D", 0, 0, 0, 16, 16, None, None, instance, None)
            if not self.hwnd:
                raise GLError("Windows could not make the hidden window that drawing on the graphics card needs",
                              f"CreateWindowEx, error {ctypes.get_last_error()}")
            self.hdc = u.GetDC(self.hwnd)
            pfd = PFD()
            pfd.nSize, pfd.nVersion = ctypes.sizeof(PFD), 1
            pfd.dwFlags = 0x04 | 0x20 | 0x01                # draw to a window, OpenGL, double buffered
            pfd.cColorBits, pfd.cAlphaBits, pfd.cDepthBits, pfd.cStencilBits = 32, 8, 24, 8
            number = g.ChoosePixelFormat(self.hdc, ctypes.byref(pfd))
            if not number or not g.SetPixelFormat(self.hdc, number, ctypes.byref(pfd)):
                raise GLError("Windows offered no OpenGL picture format (is the graphics card's driver installed?)")
            self.ctx = o.wglCreateContext(self.hdc)
            if not self.ctx or not o.wglMakeCurrent(self.hdc, self.ctx):
                raise GLError("Windows could not start OpenGL (is the graphics card's driver installed?)")
        except BaseException:
            self.close()
            raise

    def pump(self):
        """Answer whatever Windows has sent the hidden window (Windows' own answers: nothing of ours runs), so a
        program telling every window something never waits on it."""
        u, message = self.user32, ctypes.byref(self._message)
        for _ in range(100):
            if not u.PeekMessageW(message, None, 0, 0, 1):              # 1: take it off the queue
                break
            u.TranslateMessage(message)
            u.DispatchMessageW(message)

    def lookup(self, name):
        raw = name.encode("ascii")
        address = self.opengl32.wglGetProcAddress(raw) if name not in OLDEST else None
        if address in _FAILED or address is None:
            address = self._proc_in_dll(raw)
        return None if address in _FAILED else address

    def close(self):
        if self.ctx:
            self.opengl32.wglMakeCurrent(None, None)
            self.opengl32.wglDeleteContext(self.ctx)
            self.ctx = None
        if self.hdc:
            self.user32.ReleaseDC(self.hwnd, self.hdc)
            self.hdc = None
        if self.hwnd:
            self.user32.DestroyWindow(self.hwnd)
            self.hwnd = None


# ---- Linux: EGL with no window -----------------------------------------------------------------------------------
_EGL_NONE = 0x3038
_EGL_OPENGL_API = 0x30A2
_EGL_RENDERABLE_TYPE, _EGL_OPENGL_BIT = 0x3040, 0x0008
_EGL_CONTEXT_MAJOR_VERSION, _EGL_CONTEXT_MINOR_VERSION = 0x3098, 0x30FB
_EGL_CONTEXT_OPENGL_PROFILE_MASK, _EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT = 0x30FD, 0x0001
_EGL_PLATFORM_SURFACELESS_MESA = 0x31DD


class _Egl:
    def __init__(self):
        self.display = self.ctx = None
        try:
            egl = self.egl = ctypes.CDLL("libEGL.so.1")
        except OSError as e:
            raise GLError("EGL is not installed here (libEGL.so.1), so OpenGL cannot be used without a window",
                          str(e)) from None
        self.gl_libs = []
        for name in ("libOpenGL.so.0", "libGL.so.1"):
            try:
                self.gl_libs.append(ctypes.CDLL(name))
            except OSError:
                pass
        p, i = ctypes.c_void_p, ctypes.c_int
        egl.eglGetProcAddress.restype, egl.eglGetProcAddress.argtypes = p, [ctypes.c_char_p]
        egl.eglGetDisplay.restype, egl.eglGetDisplay.argtypes = p, [p]
        egl.eglInitialize.restype, egl.eglInitialize.argtypes = ctypes.c_uint, [p, ctypes.POINTER(i), ctypes.POINTER(i)]
        egl.eglBindAPI.restype, egl.eglBindAPI.argtypes = ctypes.c_uint, [ctypes.c_uint]
        egl.eglChooseConfig.restype = ctypes.c_uint
        egl.eglChooseConfig.argtypes = [p, ctypes.POINTER(i), ctypes.POINTER(p), i, ctypes.POINTER(i)]
        egl.eglCreateContext.restype, egl.eglCreateContext.argtypes = p, [p, p, p, ctypes.POINTER(i)]
        egl.eglMakeCurrent.restype, egl.eglMakeCurrent.argtypes = ctypes.c_uint, [p, p, p, p]
        egl.eglDestroyContext.argtypes = [p, p]
        egl.eglGetError.restype = ctypes.c_int
        try:
            platform = egl.eglGetProcAddress(b"eglGetPlatformDisplayEXT")
            if platform:
                get = ctypes.CFUNCTYPE(p, ctypes.c_uint, p, ctypes.POINTER(i))(platform)
                self.display = get(_EGL_PLATFORM_SURFACELESS_MESA, None, None)
            if not self.display:
                self.display = egl.eglGetDisplay(None)
            if not self.display or not egl.eglInitialize(self.display, None, None):
                raise GLError("EGL could not start", f"EGL error {egl.eglGetError():#x}")
            if not egl.eglBindAPI(_EGL_OPENGL_API):
                raise GLError("EGL offers no OpenGL here", f"EGL error {egl.eglGetError():#x}")
            wanted = (i * 3)(_EGL_RENDERABLE_TYPE, _EGL_OPENGL_BIT, _EGL_NONE)
            config, found = p(), i(0)
            if not egl.eglChooseConfig(self.display, wanted, ctypes.byref(config), 1, ctypes.byref(found)) \
                    or found.value < 1:
                config = p()                            # a context with no picture format (EGL_KHR_no_config_context)
            for asks in ((_EGL_CONTEXT_MAJOR_VERSION, NEEDED[0], _EGL_CONTEXT_MINOR_VERSION, NEEDED[1],
                          _EGL_CONTEXT_OPENGL_PROFILE_MASK, _EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT, _EGL_NONE),
                         (_EGL_NONE,)):
                self.ctx = egl.eglCreateContext(self.display, config, None, (i * len(asks))(*asks))
                if self.ctx:
                    break
            if not self.ctx:
                raise GLError("EGL could not make an OpenGL context", f"EGL error {egl.eglGetError():#x}")
            if not egl.eglMakeCurrent(self.display, None, None, self.ctx):
                raise GLError("EGL could not use its OpenGL context without a window",
                              f"EGL error {egl.eglGetError():#x}")
        except BaseException:
            self.close()
            raise

    def lookup(self, name):
        raw = name.encode("ascii")
        address = self.egl.eglGetProcAddress(raw)
        if address:
            return address
        for lib in self.gl_libs:
            try:
                return ctypes.cast(getattr(lib, name), ctypes.c_void_p).value
            except AttributeError:
                pass
        return None

    def close(self):
        egl = getattr(self, "egl", None)
        if egl is None:
            return
        if self.display:
            egl.eglMakeCurrent(self.display, None, None, None)
            if self.ctx:
                egl.eglDestroyContext(self.display, self.ctx)
                self.ctx = None
            self.display = None             # not ended: other contexts in this program may share the display


# ---- helpers -----------------------------------------------------------------------------------------------------
def check(gl, doing):
    """GLError, in plain words, if OpenGL says something went wrong while `doing` (words like "drawing her")."""
    problem = gl.glGetError()
    if problem != NO_ERROR:
        seen = [problem]
        for _ in range(8):                              # OpenGL keeps a few; take them all
            more = gl.glGetError()
            if more == NO_ERROR:
                break
            seen.append(more)
        raise GLError(f"OpenGL went wrong while {doing}", "; ".join(ERRORS.get(e, f"error {e:#x}") for e in seen))


def _log(gl, of, getter, logger):
    size = ctypes.c_int(0)
    getter(of, INFO_LOG_LENGTH, ctypes.byref(size))
    if size.value <= 1:
        return ""
    buf = ctypes.create_string_buffer(size.value)
    logger(of, size.value, None, buf)
    return buf.value.decode("utf-8", "replace").strip()


def shader(gl, kind, source):
    """A compiled shader, or GLError with the driver's own words."""
    made = gl.glCreateShader(kind)
    if not made:
        check(gl, "making a shader")
        raise GLError("OpenGL could not make a shader")
    text = ctypes.c_char_p(source.encode("utf-8"))
    gl.glShaderSource(made, 1, ctypes.byref(text), None)
    gl.glCompileShader(made)
    done = ctypes.c_int(0)
    gl.glGetShaderiv(made, COMPILE_STATUS, ctypes.byref(done))
    if not done.value:
        said = _log(gl, made, gl.glGetShaderiv, gl.glGetShaderInfoLog)
        gl.glDeleteShader(made)
        raise GLError("The graphics driver could not compile KaliburOfKuda's shader", said)
    return made


def program(gl, vertex, fragment, attributes=()):
    """A linked program from two shaders' sources; `attributes`: names bound to places 0, 1, 2..."""
    vs = shader(gl, VERTEX_SHADER, vertex)
    try:
        fs = shader(gl, FRAGMENT_SHADER, fragment)
    except GLError:
        gl.glDeleteShader(vs)
        raise
    made = gl.glCreateProgram()
    gl.glAttachShader(made, vs)
    gl.glAttachShader(made, fs)
    for place, name in enumerate(attributes):
        gl.glBindAttribLocation(made, place, name.encode("ascii"))
    gl.glLinkProgram(made)
    gl.glDeleteShader(vs)                               # kept by the program while it lives
    gl.glDeleteShader(fs)
    done = ctypes.c_int(0)
    gl.glGetProgramiv(made, LINK_STATUS, ctypes.byref(done))
    if not done.value:
        said = _log(gl, made, gl.glGetProgramiv, gl.glGetProgramInfoLog)
        gl.glDeleteProgram(made)
        raise GLError("The graphics driver could not link KaliburOfKuda's shaders", said)
    return made


def names(make, count=1):
    """New OpenGL object names from a glGen... call: one number, or a list of `count`."""
    out = (ctypes.c_uint * count)()
    make(count, out)
    return out[0] if count == 1 else list(out)


def let_go(delete, *which):
    """Give back OpenGL objects with a glDelete... call (0s are skipped)."""
    which = [w for w in which if w]
    if which:
        delete(len(which), (ctypes.c_uint * len(which))(*which))
