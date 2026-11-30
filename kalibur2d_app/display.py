# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Turning frames into pictures the window toolkit (Tk) can show. Needs numpy and OpenCV.

Tk shows pictures it reads from memory. The quickest form it reads is PPM: a short text header and then the
raw red, green and blue bytes, with nothing to pack or unpack. If this Tk cannot read PPM from memory, the
pictures go as PNG instead (a little slower), and `way` says which one is used.
"""
import base64

import cv2


def ppm(rgb):
    """A height x width x 3 picture (red, green, blue) as PPM bytes."""
    h, w = rgb.shape[:2]
    return b"P6\n%d %d\n255\n" % (w, h) + rgb.tobytes()


def png_text(rgb):
    """The same picture as PNG, in base64 text (the form every Tk 8.6 reads)."""
    ok, data = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    if not ok:
        raise ValueError("The picture could not be made into a PNG.")
    return base64.b64encode(data.tobytes()).decode("ascii")


class PictureMaker:
    def __init__(self, tk, master):
        self.tk = tk                    # the tkinter module
        self.master = master
        self.way = None                 # "PPM" or "PNG", once the first picture is made
        self.note = ""                  # why PNG is used, if it is

    def picture(self, rgb):
        """A new Tk picture of rgb (height x width x 3, red, green, blue)."""
        if self.way != "PNG":
            try:
                photo = self.tk.PhotoImage(master=self.master, data=ppm(rgb), format="PPM")
                self.way = "PPM"
                return photo
            except self.tk.TclError as e:
                if self.way == "PPM":
                    raise                               # it worked before: this is a real problem
                self.way = "PNG"
                self.note = f"This Tk does not read PPM pictures from memory ({e}), so PNG is used (a little slower)."
        return self.tk.PhotoImage(master=self.master, data=png_text(rgb))
