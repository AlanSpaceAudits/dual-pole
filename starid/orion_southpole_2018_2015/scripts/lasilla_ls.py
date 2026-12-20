import cv2, numpy as np, json, re, glob, sys, os, datetime as dt, urllib.request
from scipy.ndimage import maximum_filter; from scipy.optimize import least_squares; from scipy.spatial import cKDTree
D = np.pi/180; LAT, LON = -29.2567, -70.7377; B = "data/"
S = np.array([s[:6] for s in json.loads(re.search(r"window\.STARS=(\[.*?\]);", open("../../../sky-ground-scaling/data/sky.js").read(), re.S)[1])], float); V = S[:, 5]; HIP = S[:, 0].astype(int)
def cat(yr):
    T = (yr-2000)/100; ze = (2306.2181*T+.30188*T*T)/3600*D; z_ = (2306.2181*T+1.09468*T*T)/3600*D; th = 2004.3109*T/3600*D; a0, d0 = S[:, 1]*D, S[:, 2]*D; A = np.cos(d0)*np.sin(a0+ze); Q = np.cos(th)*np.cos(d0)*np.cos(a0+ze)-np.sin(th)*np.sin(d0); C = np.sin(th)*np.cos(d0)*np.cos(a0+ze)+np.cos(th)*np.sin(d0); return (np.arctan2(A, Q)+z_)/D % 360, np.arcsin(C)/D
def azel(t, ra, de):
    g = (280.46061837+360.98564736629*(t-dt.datetime(2000, 1, 1, 12)).total_seconds()/86400) % 360; H = (g+LON-ra)*D; e = np.arcsin(np.sin(LAT*D)*np.sin(de*D)+np.cos(LAT*D)*np.cos(de*D)*np.cos(H)); a = np.arctan2(-np.cos(de*D)*np.sin(H), np.sin(de*D)*np.cos(LAT*D)-np.cos(de*D)*np.cos(H)*np.sin(LAT*D)); e = e/D; return a/D % 360, e+.77*1.02/np.tan(np.radians(np.maximum(e, -1)+10.3/(np.maximum(e, -1)+5.11)))/60
def P(p, a, e, s):  # cx cy f k ex ey th
    z = (90-e)*D; q = s*a*D+p[6]*D; x, y, w = np.sin(z)*np.cos(q), np.sin(z)*np.sin(q), np.cos(z); x, w = x*np.cos(p[4])+w*np.sin(p[4]), -x*np.sin(p[4])+w*np.cos(p[4]); y, w = y*np.cos(p[5])+w*np.sin(p[5]), -y*np.sin(p[5])+w*np.cos(p[5]); zz = np.arccos(np.clip(w, -1, 1)); r = p[2]*zz+p[3]*zz**3; n = np.hypot(x, y)+1e-12; return p[0]+r*x/n, p[1]+r*y/n
def tof(f): b = os.path.basename(f).split("_"); return dt.datetime.strptime(b[0]+b[1], "%Y-%m-%d%H%M")
def det(g, n=170):
    g = g.astype(np.float32); h = cv2.GaussianBlur(g, (0, 0), .8)-cv2.medianBlur(g.astype(np.uint8), 11).astype(np.float32); h[:60, :90] = 0; h[455:, :90] = 0; yy, xx = np.mgrid[0:480, 0:640]; h[(xx-322)**2+(yy-235)**2 > 285**2] = 0; h[(xx > 470) & (yy > 40) & (yy < 245)] = 0; s = 1.48*np.median(np.abs(h[h != 0])); m = maximum_filter(h, 5); y, x = np.where((h == m) & (h > 6*s)); o = np.argsort(-h[y, x])[:n]; q = []
    for a, b in zip(y[o], x[o]):
        if not (3 < a < 476 and 3 < b < 636): continue
        w = h[a-2:a+3, b-2:b+3].clip(0); gy, gx = np.mgrid[-2:3, -2:3]; q.append((b+(gx*w).sum()/w.sum(), a+(gy*w).sum()/w.sum()))
    return np.array(q), h
