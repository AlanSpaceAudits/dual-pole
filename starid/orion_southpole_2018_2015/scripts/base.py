import cv2, numpy as np, json, re, glob, sys
from scipy.ndimage import maximum_filter, median_filter
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
D = np.pi/180; FD = "data/"
CFG = {"b": dict(F=glob.glob(FD+"283200445_*.mp4")[0], yr=2018.5, cx=945, cy=517, R=505, f0=358, t0=3.0, t1=146.0, rate=2.72, sc=1.5), "c": dict(F=glob.glob(FD+"128852321_*.mp4")[0], yr=2015.4, cx=630, cy=352, R=334, f0=239, t0=46.0, t1=130.0, rate=4.10, sc=1.0)}
W = sys.argv[1]; K = CFG[W]; F = K["F"]; SC0 = K["sc"]
S = np.array([s[:6] for s in json.loads(re.search(r"window\.STARS=(\[.*?\]);", open("../../../sky-ground-scaling/data/sky.js").read(), re.S)[1])], float)
T = (K["yr"]-2000)/100; ze = (2306.2181*T+.30188*T*T)/3600*D; z_ = (2306.2181*T+1.09468*T*T)/3600*D; th = (2004.3109*T-.42665*T*T)/3600*D
a0, d0 = S[:, 1]*D, S[:, 2]*D; A = np.cos(d0)*np.sin(a0+ze); B = np.cos(th)*np.cos(d0)*np.cos(a0+ze)-np.sin(th)*np.sin(d0); C = np.sin(th)*np.cos(d0)*np.cos(a0+ze)+np.cos(th)*np.sin(d0)
RA = (np.arctan2(A, B)+z_)/D % 360; DEC = np.arcsin(C)/D; V = S[:, 5]; HIP = S[:, 0].astype(int)
def refr(h): h = np.maximum(h, -1.0); return 0.9*1.02/np.tan(np.radians(h+10.3/(h+5.11)))/60
def P(p, t, ra, de, refraction=True):
    de = de-refr(-np.asarray(de, float)) if refraction else de; a = p[6]*D+p[7]*D*t-np.asarray(ra)*D; z = np.pi/2+np.asarray(de)*D; x, y, w = np.sin(z)*np.cos(a), np.sin(z)*np.sin(a), np.cos(z); ex, ey = p[4], p[5]
    x, w = x*np.cos(ex)+w*np.sin(ex), -x*np.sin(ex)+w*np.cos(ex); y, w = y*np.cos(ey)+w*np.sin(ey), -y*np.sin(ey)+w*np.cos(ey); zz = np.arccos(np.clip(w, -1, 1)); r = 2*p[2]*np.sin(zz/2)+p[3]*zz**3; n = np.hypot(x, y)+1e-12; return p[0]+r*x/n, p[1]+r*y/n, zz
