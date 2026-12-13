"""Follow a drawn line on the scan from a start point, keeping its direction (ridge follower)."""
import math
import numpy as np
from scipy.ndimage import map_coordinates


def follow(dark, p0, d0, step=6.0, half=7, max_steps=3000, stop=None, turn=0.35):
    H, W = dark.shape
    p = np.array(p0, float); d = np.array(d0, float); d /= np.linalg.norm(d)
    pts = [p.copy()]
    for _ in range(max_steps):
        q = p + step * d
        n = np.array([-d[1], d[0]])
        offs = np.arange(-half, half + 1, 0.5)
        xs, ys = q[0] + offs * n[0], q[1] + offs * n[1]
        if xs.min() < 2 or ys.min() < 2 or xs.max() > W - 3 or ys.max() > H - 3:
            break
        v = map_coordinates(dark, [ys, xs], order=1)
        if v.max() < 3:  # line lost: keep going straight a little
            new = q
        else:
            w = np.clip(v - v.max() * 0.6, 0, None)
            o = float((offs * w).sum() / w.sum())
            new = q + o * n
        dn = new - p; dn /= np.linalg.norm(dn)
        d = (1 - turn) * d + turn * dn; d /= np.linalg.norm(d)
        p = new; pts.append(p.copy())
        if stop and stop(p, len(pts)):
            break
    return np.array(pts)
