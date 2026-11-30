# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Windows' own window and OpenGL calls, through ctypes (part of Python): our own code, nothing to install.
Windows only; on other systems making either one raises OSError with the reason.

LayeredWindow: the see-through window.
- A borderless window of Windows' "layered" kind. Each frame goes in with UpdateLayeredWindow, which takes
  exactly what the engine makes: blue, green, red, alpha, premultiplied, top row first (kalibur2d/frames.py).
  So there is no conversion: the frame is copied once into a bitmap Windows can read (a DIB section).
- Drag it anywhere with the left mouse button (it tells Windows that every point of it is its title bar).
- It has a taskbar button and can stay on top of other windows.
- Closing it (Alt+F4 while it has the focus) only hides it and tells the program, as the output window does.
- Its messages arrive through the window toolkit's own message loop, on the window thread (Tk passes every
  message of the thread on), so it needs no thread of its own. Make it, use it and close it on that thread.

HotkeyWindow: a window that is never seen (Windows' "message-only" kind) that owns global hotkeys.
Windows tells it when one is pressed, whichever program has the focus, through the same message function and
the window toolkit's message loop, so the press arrives on the window thread.

HiddenGL: a hidden window with an OpenGL context, current on the thread that made it. Spout2 sends through
OpenGL, so the Spout2 sender's thread makes one of these first. This follows PostHawk's own spout_worker.py
(HiddenGL there, for receiving), which already works on the PC it was made for.
"""
import ctypes
import os

CLASS_NAME = "KaliburOfKudaSeeThrough"

# Windows' numbers (from its public headers' meanings, written out here)
WS_POPUP = 0x80000000
WS_EX_LAYERED = 0x00080000
WS_EX_APPWINDOW = 0x00040000
WS_EX_TOPMOST = 0x00000008
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_NCHITTEST = 0x0084
WM_EXITSIZEMOVE = 0x0232
WM_HOTKEY = 0x0312
HWND_MESSAGE = -3
ERROR_HOTKEY_ALREADY_REGISTERED = 1409
HTCAPTION = 2
SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
ULW_ALPHA = 0x02
AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
BI_RGB = 0
DIB_RGB_COLORS = 0
IDC_SIZEALL = 32646
ERROR_CLASS_ALREADY_EXISTS = 1410


def _need_windows(what):
    if os.name != "nt":
        raise OSError(f"{what} needs Windows")


_API = {}


def _api():
    """user32, gdi32 and kernel32 with the argument types we use (set once)."""
    if _API:
        return _API
    from ctypes import wintypes as wt
    user32, gdi32, kernel32 = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("gdi32"), \
        ctypes.WinDLL("kernel32")
    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
                    ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
                    ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HICON)]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                    ("biBitCount", wt.WORD), ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                    ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                    ("biClrImportant", wt.DWORD)]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]

    class BLENDFUNCTION(ctypes.Structure):
        _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                    ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]

    u, g, k = user32, gdi32, kernel32
    k.GetModuleHandleW.restype, k.GetModuleHandleW.argtypes = wt.HMODULE, [wt.LPCWSTR]
    u.DefWindowProcW.restype, u.DefWindowProcW.argtypes = LRESULT, [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
    u.RegisterClassExW.restype, u.RegisterClassExW.argtypes = wt.ATOM, [ctypes.POINTER(WNDCLASSEXW)]
    u.LoadCursorW.restype, u.LoadCursorW.argtypes = wt.HANDLE, [wt.HINSTANCE, ctypes.c_void_p]
    u.CreateWindowExW.restype = wt.HWND
    u.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
    u.DestroyWindow.argtypes = [wt.HWND]
    u.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
    u.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
    u.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
    u.GetDC.restype, u.GetDC.argtypes = wt.HDC, [wt.HWND]
    u.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
    u.UpdateLayeredWindow.argtypes = [wt.HWND, wt.HDC, ctypes.POINTER(wt.POINT), ctypes.POINTER(wt.SIZE), wt.HDC,
                                      ctypes.POINTER(wt.POINT), wt.COLORREF, ctypes.POINTER(BLENDFUNCTION), wt.DWORD]
    u.RegisterHotKey.restype, u.RegisterHotKey.argtypes = wt.BOOL, [wt.HWND, ctypes.c_int, wt.UINT, wt.UINT]
    u.UnregisterHotKey.restype, u.UnregisterHotKey.argtypes = wt.BOOL, [wt.HWND, ctypes.c_int]
    g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = wt.HDC, [wt.HDC]
    g.DeleteDC.argtypes = [wt.HDC]
    g.CreateDIBSection.restype = wt.HBITMAP
    g.CreateDIBSection.argtypes = [wt.HDC, ctypes.POINTER(BITMAPINFO), wt.UINT, ctypes.POINTER(ctypes.c_void_p),
                                   wt.HANDLE, wt.DWORD]
    g.SelectObject.restype, g.SelectObject.argtypes = wt.HGDIOBJ, [wt.HDC, wt.HGDIOBJ]
    g.DeleteObject.argtypes = [wt.HGDIOBJ]
    _API.update(u=u, g=g, k=k, wt=wt, WNDPROC=WNDPROC, WNDCLASSEXW=WNDCLASSEXW, BITMAPINFO=BITMAPINFO,
                BLENDFUNCTION=BLENDFUNCTION)
    return _API


_WINDOWS = {}           # hwnd -> LayeredWindow, so the one message function can find each window
_CLASS = {}             # the registered window class, and its message function (kept, or Python frees it)


def _message(hwnd, msg, wparam, lparam):
    """Windows calls this for every message to a see-through window (on the window thread)."""
    api = _API
    try:
        window = _WINDOWS.get(hwnd)
        if msg == WM_HOTKEY and window is not None:
            window._hotkey(int(wparam))
            return 0
        if msg == WM_NCHITTEST:
            return HTCAPTION                        # every point is the title bar: drag it anywhere
        if window is not None:
            if msg == WM_CLOSE:
                window._closed_by_windows()
                return 0
            if msg == WM_EXITSIZEMOVE:
                window._moved()
    except Exception:                               # never let a Python problem escape into Windows
        pass
    return api["u"].DefWindowProcW(hwnd, msg, wparam, lparam)


def _register():
    if "atom" in _CLASS:
        return
    api = _api()
    proc = api["WNDPROC"](_message)
    wc = api["WNDCLASSEXW"]()
    wc.cbSize = ctypes.sizeof(wc)
    wc.lpfnWndProc = proc
    wc.hInstance = api["k"].GetModuleHandleW(None)
    wc.hCursor = api["u"].LoadCursorW(None, ctypes.c_void_p(IDC_SIZEALL))
    wc.lpszClassName = CLASS_NAME
    atom = api["u"].RegisterClassExW(ctypes.byref(wc))
    if not atom and ctypes.get_last_error() != ERROR_CLASS_ALREADY_EXISTS:
        raise OSError(f"Windows would not make the see-through window's kind (error {ctypes.get_last_error()})")
    _CLASS.update(atom=atom or True, proc=proc, wc=wc)


class LayeredWindow:
    """A see-through window that shows premultiplied BGRA frames. on_close(): Windows asked it to close (it is
    hidden already). on_moved(): it was dragged somewhere else."""

    def __init__(self, title="KaliburOfKuda", on_close=None, on_moved=None, topmost=True):
        _need_windows("A see-through window")
        _register()
        api = _api()
        self.api = api
        self.on_close, self.on_moved = on_close, on_moved
        ex = WS_EX_LAYERED | WS_EX_APPWINDOW | (WS_EX_TOPMOST if topmost else 0)
        self.hwnd = api["u"].CreateWindowExW(ex, CLASS_NAME, title, WS_POPUP, 100, 100, 16, 16, None, None,
                                             api["k"].GetModuleHandleW(None), None)
        if not self.hwnd:
            raise OSError(f"Windows would not make the see-through window (error {ctypes.get_last_error()})")
        _WINDOWS[self.hwnd] = self
        self.screen = api["u"].GetDC(None)
        self.memory = api["g"].CreateCompatibleDC(self.screen)
        self.bitmap = self.old = None
        self.bits = ctypes.c_void_p()
        self.size = (0, 0)
        self.shown = False
        self.topmost = bool(topmost)
        self.blend = api["BLENDFUNCTION"](AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)

    def _bitmap_for(self, w, h):
        api = self.api
        info = api["BITMAPINFO"]()
        head = info.bmiHeader
        head.biSize = ctypes.sizeof(head)
        head.biWidth, head.biHeight = w, -h             # negative: the top row first, as the frames are
        head.biPlanes, head.biBitCount, head.biCompression = 1, 32, BI_RGB
        bits = ctypes.c_void_p()
        bitmap = api["g"].CreateDIBSection(self.memory, ctypes.byref(info), DIB_RGB_COLORS, ctypes.byref(bits),
                                           None, 0)
        if not bitmap or not bits.value:
            raise OSError(f"Windows had no room for a {w} x {h} picture")
        old = api["g"].SelectObject(self.memory, bitmap)
        if self.bitmap is not None:
            api["g"].DeleteObject(self.bitmap)          # the previous size's bitmap (it is no longer selected)
        else:
            self.old = old
        self.bitmap, self.bits, self.size = bitmap, bits, (w, h)

    def show_frame(self, frame):
        """Show one frame (h x w x 4, uint8, premultiplied BGRA, rows in order, nothing between them)."""
        h, w = int(frame.shape[0]), int(frame.shape[1])
        if (w, h) != self.size:
            self._bitmap_for(w, h)
        ctypes.memmove(self.bits.value, frame.ctypes.data, w * h * 4)
        wt = self.api["wt"]
        ok = self.api["u"].UpdateLayeredWindow(self.hwnd, self.screen, None, ctypes.byref(wt.SIZE(w, h)),
                                               self.memory, ctypes.byref(wt.POINT(0, 0)), 0,
                                               ctypes.byref(self.blend), ULW_ALPHA)
        if not ok:
            raise OSError(f"Windows would not show the picture in the see-through window "
                          f"(error {ctypes.get_last_error()})")

    def show(self):
        self.api["u"].ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
        self.shown = True

    def hide(self):
        self.api["u"].ShowWindow(self.hwnd, SW_HIDE)
        self.shown = False

    def move(self, x, y):
        self.api["u"].SetWindowPos(self.hwnd, None, int(x), int(y), 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)

    def place(self):
        """[x, y] of its top-left corner on the screen."""
        rect = self.api["wt"].RECT()
        if not self.api["u"].GetWindowRect(self.hwnd, ctypes.byref(rect)):
            return None
        return [int(rect.left), int(rect.top)]

    def set_topmost(self, on):
        self.topmost = bool(on)
        self.api["u"].SetWindowPos(self.hwnd, HWND_TOPMOST if on else HWND_NOTOPMOST, 0, 0, 0, 0,
                                   SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    def _closed_by_windows(self):
        self.hide()
        if self.on_close is not None:
            self.on_close()

    def _moved(self):
        if self.on_moved is not None:
            self.on_moved()

    def destroy(self):
        api = self.api
        if self.hwnd:
            _WINDOWS.pop(self.hwnd, None)
            api["u"].DestroyWindow(self.hwnd)
            self.hwnd = None
        if self.memory:
            if self.old is not None:
                api["g"].SelectObject(self.memory, self.old)
            if self.bitmap is not None:
                api["g"].DeleteObject(self.bitmap)
                self.bitmap = None
            api["g"].DeleteDC(self.memory)
            self.memory = None
        if self.screen:
            api["u"].ReleaseDC(None, self.screen)
            self.screen = None


class HotkeyWindow:
    """Owns global hotkeys. on_press(number) is called on the window thread when hotkey `number` is pressed."""

    def __init__(self, on_press):
        _need_windows("Global hotkeys")
        _register()
        api = self.api = _api()
        self.on_press = on_press
        self.hwnd = api["u"].CreateWindowExW(0, CLASS_NAME, "KaliburOfKuda hotkeys", 0, 0, 0, 0, 0,
                                             HWND_MESSAGE, None, api["k"].GetModuleHandleW(None), None)
        if not self.hwnd:
            raise OSError(f"Windows would not make the window that hotkeys need (error {ctypes.get_last_error()})")
        _WINDOWS[self.hwnd] = self
        self.numbers = set()

    def register(self, number, modifiers, key):
        """Ask Windows for a hotkey. "" if it is ours now, otherwise why not, in plain words."""
        if self.api["u"].RegisterHotKey(self.hwnd, int(number), int(modifiers), int(key)):
            self.numbers.add(int(number))
            return ""
        error = ctypes.get_last_error()
        if error == ERROR_HOTKEY_ALREADY_REGISTERED:
            return "another program already uses it"
        return f"Windows would not give it (error {error})"

    def unregister(self, number):
        if int(number) in self.numbers:
            self.api["u"].UnregisterHotKey(self.hwnd, int(number))
            self.numbers.discard(int(number))

    def _hotkey(self, number):
        if self.on_press is not None:
            self.on_press(number)

    def destroy(self):
        for number in list(self.numbers):
            self.unregister(number)
        if self.hwnd:
            _WINDOWS.pop(self.hwnd, None)
            self.api["u"].DestroyWindow(self.hwnd)
            self.hwnd = None


class HiddenGL:
    """A hidden window with an OpenGL context, current on the thread that makes it (Windows). Use and close it
    on that thread only (OpenGL's rule)."""

    def __init__(self, title="KaliburOfKuda Spout2"):
        _need_windows("Spout2")
        from ctypes import wintypes as wt

        class PFD(ctypes.Structure):
            _fields_ = [("nSize", wt.WORD), ("nVersion", wt.WORD), ("dwFlags", wt.DWORD)] + \
                       [(name, wt.BYTE) for name in ("iPixelType", "cColorBits", "cRedBits", "cRedShift",
                                                     "cGreenBits", "cGreenShift", "cBlueBits", "cBlueShift",
                                                     "cAlphaBits", "cAlphaShift", "cAccumBits", "cAccumRedBits",
                                                     "cAccumGreenBits", "cAccumBlueBits", "cAccumAlphaBits",
                                                     "cDepthBits", "cStencilBits", "cAuxBuffers", "iLayerType",
                                                     "bReserved")] + \
                       [("dwLayerMask", wt.DWORD), ("dwVisibleMask", wt.DWORD), ("dwDamageMask", wt.DWORD)]

        self.user32, gdi32, self.gl = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32"), ctypes.WinDLL("opengl32")
        u = self.user32
        u.CreateWindowExW.restype = wt.HWND
        u.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
        u.GetDC.restype, u.GetDC.argtypes = wt.HDC, [wt.HWND]
        u.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
        u.DestroyWindow.argtypes = [wt.HWND]
        gdi32.ChoosePixelFormat.argtypes = [wt.HDC, ctypes.POINTER(PFD)]
        gdi32.SetPixelFormat.argtypes = [wt.HDC, ctypes.c_int, ctypes.POINTER(PFD)]
        self.gl.wglCreateContext.restype, self.gl.wglCreateContext.argtypes = ctypes.c_void_p, [wt.HDC]
        self.gl.wglMakeCurrent.argtypes = [wt.HDC, ctypes.c_void_p]
        self.gl.wglDeleteContext.argtypes = [ctypes.c_void_p]
        self.hwnd = u.CreateWindowExW(0, "STATIC", title, 0, 0, 0, 16, 16, None, None, None, None)
        self.hdc = self.ctx = None
        if not self.hwnd:
            raise OSError("Windows could not make the hidden window that Spout2 needs")
        self.hdc = u.GetDC(self.hwnd)
        pfd = PFD()
        pfd.nSize, pfd.nVersion = ctypes.sizeof(PFD), 1
        pfd.dwFlags = 0x04 | 0x20 | 0x01                # draw to a window, OpenGL, double buffered
        pfd.cColorBits, pfd.cAlphaBits, pfd.cDepthBits = 32, 8, 24
        number = gdi32.ChoosePixelFormat(self.hdc, ctypes.byref(pfd))
        if not number or not gdi32.SetPixelFormat(self.hdc, number, ctypes.byref(pfd)):
            self.close()
            raise OSError("Windows had no OpenGL picture format for Spout2")
        self.ctx = self.gl.wglCreateContext(self.hdc)
        if not self.ctx or not self.gl.wglMakeCurrent(self.hdc, self.ctx):
            self.close()
            raise OSError("Windows could not start OpenGL for Spout2 (is the graphics driver installed?)")

    def close(self):
        if getattr(self, "ctx", None):
            self.gl.wglMakeCurrent(None, None)
            self.gl.wglDeleteContext(self.ctx)
            self.ctx = None
        if getattr(self, "hdc", None):
            self.user32.ReleaseDC(self.hwnd, self.hdc)
            self.hdc = None
        if getattr(self, "hwnd", None):
            self.user32.DestroyWindow(self.hwnd)
            self.hwnd = None
