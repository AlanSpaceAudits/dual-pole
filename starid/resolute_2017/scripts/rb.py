import glob, re, json, sys, os, numpy as np, cv2, scipy.io as sio, datetime as dt
from scipy.ndimage import map_coordinates
R = np.pi/180; LAT, LON = 74.7333, -94.9; B = "data/"
S = np.array([s[:6] for s in json.loads(re.search(r"window\.STARS=(\[.*?\]);", open("../../../sky-ground-scaling/data/sky.js").read(), re.S)[1])], float)
T = .1797; ze = (2306.2181*T+.30188*T*T)/3600*R; z_ = (2306.2181*T+1.09468*T*T)/3600*R; th = (2004.3109*T)/3600*R
a0, d0 = S[:, 1]*R, S[:, 2]*R; A = np.cos(d0)*np.sin(a0+ze); Q = np.cos(th)*np.cos(d0)*np.cos(a0+ze)-np.sin(th)*np.sin(d0); C = np.sin(th)*np.cos(d0)*np.cos(a0+ze)+np.cos(th)*np.sin(d0)
RA = (np.arctan2(A, Q)+z_)/R % 360; DE = np.arcsin(C)/R; V = S[:, 5]; HIP = S[:, 0].astype(int)
gmst = lambda t: (280.46061837+360.98564736629*(t-dt.datetime(2000, 1, 1, 12)).total_seconds()/86400) % 360
def refr(h): return 1.02/np.tan(np.radians(h+10.3/(h+5.11)))/60*1.05
def azel(t, ra=RA, de=DE):
    H = (gmst(t)+LON-ra)*R; e = np.arcsin(np.sin(LAT*R)*np.sin(de*R)+np.cos(LAT*R)*np.cos(de*R)*np.cos(H)); a = np.arctan2(-np.cos(de*R)*np.sin(H), np.sin(de*R)*np.cos(LAT*R)-np.cos(de*R)*np.cos(H)*np.sin(LAT*R)); return a/R % 360, e/R
def sky(tag):
    d = sio.readsav(glob.glob(B+f"skymap/*{tag}*.sav")[0]); s = d[list(d)[0]][0]; az, el = [np.array(s[k], float) for k in ("FULL_AZIMUTH", "FULL_ELEVATION")]; ok = np.isfinite(az) & np.isfinite(el) & (el > 2); u, v = (90-el)*np.sin(az*R), (90-el)*np.cos(az*R); return u, v, ok
def files(): return sorted(glob.glob("data/f/*.npz"))
def load(f):
    try: z = np.load(f); m = np.nan_to_num(z["m"], nan=float(np.nanmedian(z["m"])))
    except Exception: return None
    t = dt.datetime.strptime(os.path.basename(f)[:13], "%Y%m%d_%H%M")+dt.timedelta(seconds=29.5); return t, m, cv2.GaussianBlur(m, (0, 0), .8)-cv2.medianBlur(np.clip(m, 0, 65535).astype(np.uint16), 5).astype(np.float32)
