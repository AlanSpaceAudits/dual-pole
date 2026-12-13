"""Lookup of the presenter's projection from presenter_grid.json (bilinear in lat, lon). Returns sheet km (x east, y north)."""
import json, pathlib
import numpy as np
G = json.load(open(pathlib.Path(__file__).parent.parent / "data" / "presenter_grid.json"))
X = np.array(G["x_km"]); Y = np.array(G["y_km"]); X0S = np.array(G["x0s_km"]); Y0S = np.array(G["y0s_km"])


def proj(lat, lon):
    lat = float(lat); lon = ((float(lon) + 180) % 360) - 180
    i = lat + 90; j = lon + 180
    i0 = int(min(max(np.floor(i), 0), 179)); j0 = int(min(max(np.floor(j), 0), 359)); fi = i - i0; fj = j - j0
    def g(A, a, b):
        return A[a, b]
    xs = X.copy(); ys = Y.copy()
    if -1 < lat < 0:  # south side of the equator tear: the 0 row comes from the south lobe
        rowx, rowy = X0S, Y0S
        x0 = (1 - fj) * (X[i0, j0]) + fj * X[i0, j0 + 1]; y0 = (1 - fj) * Y[i0, j0] + fj * Y[i0, j0 + 1]
        x1 = (1 - fj) * rowx[j0] + fj * rowx[j0 + 1]; y1 = (1 - fj) * rowy[j0] + fj * rowy[j0 + 1]
        return (1 - fi) * x0 + fi * x1, (1 - fi) * y0 + fi * y1
    a = (1 - fj) * X[i0, j0] + fj * X[i0, j0 + 1]; b = (1 - fj) * X[i0 + 1, j0] + fj * X[i0 + 1, j0 + 1]
    c = (1 - fj) * Y[i0, j0] + fj * Y[i0, j0 + 1]; d = (1 - fj) * Y[i0 + 1, j0] + fj * Y[i0 + 1, j0 + 1]
    return (1 - fi) * a + fi * b, (1 - fi) * c + fi * d
