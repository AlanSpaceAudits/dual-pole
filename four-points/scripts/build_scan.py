"""Writes data/presenter_map_scan.jpg: the presenter's map scan (the file whose rings and meridians were digitised into
doris-sim/data/presenter_grid.js) resized to 2400 px wide. Sheet km to scan pixel: px = (centre_x + x / km_per_px) * s,
py = (centre_y - y / km_per_px) * s, with s = 2400 / 4608.
Run with: python3 -I scripts/build_scan.py <path to the 4608 x 3456 scan, normal_68f2fe07a5751.jpg>"""
import pathlib, sys
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1])
im = Image.open(SRC).convert("RGB"); assert im.size == (4608, 3456), im.size
im.resize((2400, 1800), Image.LANCZOS).save(HERE / "data" / "presenter_map_scan.jpg", "JPEG", quality=82)
print("wrote data/presenter_map_scan.jpg 2400x1800")
