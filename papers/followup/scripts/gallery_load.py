"""Loads the footage-gallery run list and the card numbers exactly as the gallery builder makes them
(runs the builder's own collection code and its facts() function, without rendering anything)."""
import os
GAL = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "footage_gallery"))


def load():
    src = open(os.path.join(GAL, "build_gallery.py")).read()
    src = src.split('if __name__ == "__main__":')[0]
    ns = {"__file__": os.path.join(GAL, "build_gallery.py"), "__name__": "gallery_load"}
    import contextlib, io
    with contextlib.redirect_stderr(io.StringIO()):
        exec(compile(src, "build_gallery.py", "exec"), ns)
    return ns
