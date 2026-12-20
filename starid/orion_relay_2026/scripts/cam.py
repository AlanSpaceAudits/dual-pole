import cv2, numpy as np, json, re, glob, sys, os, datetime as dt
from scipy.ndimage import maximum_filter; from scipy.optimize import least_squares; from scipy.spatial import cKDTree
D = np.pi/180; EP = dt.datetime(2026, 12, 15); HB = "data/"; AT = "data/"
# lat, lon, circle centre x y and radius in source pixels, window in hours from 15 Dec 0 UT
C = {"mortlake16": (-38.07, 142.68, 478, 419, 318, 34.9, 37.3), "mortlake": (-38.07, 142.68, 478, 419, 318, 11.2, 18.4), "mtburnett": (-37.97, 145.49, 1920, 1060, 1150, 11.2, 18.2), "ankara": (40.1682, 31.9204, 922, 895, 734, 16.3, 27.8), "garandie": (45.6658, 2.9445, 932, 575, 877, 17.8, 29.5),
 "serramanna": (39.4228, 8.9217, 701, 552, 581, 18, 29), "teide": (28.2503, -16.8293, 1958, 1590, 1400, 19.8, 30.5), "hobbs": (44.8157, -91.2723, 1572, 1045, 1380, 24.5, 36), "landers": (34.29, -116.38, 1926, 1584, 1445, 26, 37), "pacifica": (37.63, -122.49, 1916, 1608, 1343, 26.5, 38), "sedona": (34.86, -111.82, 1020, 808, 713, 26, 37), "lipje": (45.8045, 14.9242, 1014, 760, 700, 17.5, 29),
 "sth": (-32.378, 20.81, 0, 0, 0, 18.8, 26), "chl": (-30.471, -70.765, 0, 0, 0, 24.6, 32.2), "mlo": (19.536, -155.576, 0, 0, 0, 29, 39.6), "hko": (20.707, -156.257, 0, 0, 0, 29, 39.6)}
S = np.array([s[:6] for s in json.loads(re.search(r"window\.STARS=(\[.*?\]);", open("../../../sky-ground-scaling/data/sky.js").read(), re.S)[1])], float); V = S[:, 5]; HIP = S[:, 0].astype(int)
T = .2696; ze = (2306.2181*T+.30188*T*T)/3600*D; z_ = (2306.2181*T+1.09468*T*T)/3600*D; th = (2004.3109*T-.42665*T*T)/3600*D; a0, d0 = S[:, 1]*D, S[:, 2]*D; _A = np.cos(d0)*np.sin(a0+ze); _Q = np.cos(th)*np.cos(d0)*np.cos(a0+ze)-np.sin(th)*np.sin(d0); RA = (np.arctan2(_A, _Q)+z_)/D % 360; DE = np.arcsin(np.sin(th)*np.cos(d0)*np.cos(a0+ze)+np.cos(th)*np.sin(d0))/D
ORI = (RA > 66) & (RA < 110) & (np.abs(DE) < 24)
gmst = lambda h: (280.46061837+360.98564736629*((EP-dt.datetime(2000, 1, 1, 12)).total_seconds()/86400+h/24)) % 360
def azel(h, ra, de, la, lo):
    H = (gmst(h)+lo-ra)*D; e = np.degrees(np.arcsin(np.sin(la*D)*np.sin(de*D)+np.cos(la*D)*np.cos(de*D)*np.cos(H))); a = np.degrees(np.arctan2(-np.cos(de*D)*np.sin(H), np.sin(de*D)*np.cos(la*D)-np.cos(de*D)*np.cos(H)*np.sin(la*D))); q = np.maximum(e, -1); return a % 360, e+.97*1.02/np.tan(np.radians(q+10.3/(q+5.11)))/60
def P(p, a, e, s):  # cx cy f k ex ey th aspect k5
    z = (90-e)*D; q = s*a*D+p[6]*D; x, y, w = np.sin(z)*np.cos(q), np.sin(z)*np.sin(q), np.cos(z); x, w = x*np.cos(p[4])+w*np.sin(p[4]), -x*np.sin(p[4])+w*np.cos(p[4]); y, w = y*np.cos(p[5])+w*np.sin(p[5]), -y*np.sin(p[5])+w*np.cos(p[5]); zz = np.arccos(np.clip(w, -1, 1)); r = p[2]*(zz+p[3]*zz**3+p[8]*zz**5); n = np.hypot(x, y)+1e-12; return p[0]+r*x/n*p[7], p[1]+r*y/n
class Cam:
    def __init__(s, n):
        s.n = n; s.la, s.lo, cx, cy, R, s.h0, s.h1 = C[n]; s.atlas = R == 0
        if s.atlas:
            fs = []
            for d in (61389, 61390, 61391):
                for f in glob.glob(AT+f"{n}/{d}/*_bw.jpg"): fs.append((os.path.getmtime(f)-(EP-dt.datetime(1970, 1, 1)).total_seconds(), f))
            s.fs = sorted((t/3600, f) for t, f in fs if s.h0*3600 <= t <= s.h1*3600); g = cv2.imread(s.fs[len(s.fs)//2][1], 0); h, w = g.shape; m = cv2.GaussianBlur(g, (0, 0), 3) > 12; cx, cy, R = w/2, h/2, min(h, w)/2
        else:
            s.c = cv2.VideoCapture(HB+f"{n}_15.mp4"); q = json.load(open(f"clk_{n}.json")); k, t = np.array(q, float).T; N = int(s.c.get(7)); ok = np.ones(len(k), bool)
            for _ in range(4):  # a reading is dropped if it is off the straight line through its two nearest kept neighbours
                r = np.zeros(len(k)); K_ = np.where(ok)[0]
                for i in range(len(k)):
                    o = K_[K_ != i]; a, b = (o[0], o[1]) if i < o[0] else (o[-2], o[-1]) if i > o[-1] else (o[o < i][-1], o[o > i][0]); r[i] = abs(t[i]-(t[a]+(t[b]-t[a])*(k[i]-k[a])/(k[b]-k[a])))
                w = int(np.argmax(np.where(ok, r, 0)))
                if r[w] < 900: break
                ok[w] = False
            s.kept = (int(ok.sum()), len(k)); s.tk = lambda i: np.interp(i, k[ok], t[ok])/3600; s.fs = [(float(s.tk(i)), i) for i in range(N) if s.h0 <= s.tk(i) <= s.h1]
        s.sc = 520/R; sm = f"data/{n}.mp4"; s.small = os.path.exists(sm) and not s.atlas
        if s.small: s.c = cv2.VideoCapture(sm)
        s.cx, s.cy, s.R = cx*s.sc, cy*s.sc, 520.
    def img(s, i, color=False):
        f = cv2.imread(s.fs[i][1]) if s.atlas else (s.c.set(1, s.fs[i][1]), s.c.read()[1])[1]
        if f is None: return None
        if not s.small: f = cv2.resize(f, None, fx=s.sc, fy=s.sc, interpolation=cv2.INTER_AREA if s.sc < 1 else cv2.INTER_CUBIC)
        return f if color else f.max(2)
    def det(s, g, n=130):
        g8 = g; g = g.astype(np.float32); h = cv2.GaussianBlur(g, (0, 0), 1.1)-cv2.medianBlur(g8, 15).astype(np.float32); yy, xx = np.mgrid[0:g.shape[0], 0:g.shape[1]]; h[np.hypot(xx-s.cx, yy-s.cy) > s.R*.93] = 0; v = h[h != 0]; sd = 1.48*np.median(np.abs(v))+.3; y, x = np.where((h == maximum_filter(h, 9)) & (h > 6*sd)); o = np.argsort(-h[y, x])[:n]; q = []
        for a, b in zip(y[o], x[o]):
            if not (4 < a < g.shape[0]-5 and 4 < b < g.shape[1]-5): continue
            w = h[a-3:a+4, b-3:b+4].clip(0); gy, gx = np.mgrid[-3:4, -3:4]; q.append((b+(gx*w).sum()/w.sum(), a+(gy*w).sum()/w.sum()))
        return np.array(q).reshape(-1, 2), h
