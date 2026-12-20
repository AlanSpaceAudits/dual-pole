from rb import *
from multiprocessing import Pool
N = {"Dubhe":54061,"Merak":53910,"Phecda":58001,"Megrez":59774,"Alioth":62956,"Mizar":65378,"Alkaid":67301,"Schedar":3179,"Caph":746,"Gamma Cas":4427,"Ruchbah":6686,"Polaris":11767,"Kochab":72607,"Capella":24608,"Vega":91262,"Deneb":102098,"Arcturus":69673,"Aldebaran":21421,"Castor":36850,"Pollux":37826,"Mirfak":15863,"Regulus":49669,"Betelgeuse":27989}
HOLD = ["Dubhe","Merak","Phecda","Megrez","Alioth","Mizar","Alkaid","Capella","Vega","Deneb"]; nm = {h: n for n, h in N.items()}
u, v, ok = sky("20170301"); yy, xx = np.mgrid[0:512, 0:512]; M = ok & (yy % 5 == 0) & (xx % 5 == 0)
ph = lambda a, b: np.stack([(a/90)**i*(b/90)**j for i in range(6) for j in range(6-i)], -1); cx = np.linalg.lstsq(ph(u[M], v[M]), xx[M], rcond=None)[0]; cy = np.linalg.lstsq(ph(u[M], v[M]), yy[M], rcond=None)[0]
qh = lambda x, y: np.stack([((x-256)/256)**i*((y-256)/256)**j for i in range(6) for j in range(6-i)], -1); iu = np.linalg.lstsq(qh(xx[M], yy[M]), u[M], rcond=None)[0]; iv = np.linalg.lstsq(qh(xx[M], yy[M]), v[M], rcond=None)[0]
def one(f, shift=0):
    z = load(f)
    if z is None: return []
    t, m, g = z; a, e = azel(t+dt.timedelta(minutes=shift)); s = np.where((V < 3.35) & (e > 4))[0]; ea = e[s]+refr(e[s]); U_, W_ = (90-ea)*np.sin(a[s]*R), (90-ea)*np.cos(a[s]*R); P = ph(U_, W_); px, py = P@cx+1.5, P@cy-1; sd = 1.48*np.median(np.abs(g[ok])); out = []
    for i, x, y, ee in zip(s, px, py, e[s]):
        x0, y0 = int(round(x)), int(round(y))
        if not (6 < x0 < 505 and 6 < y0 < 505): continue
        c = g[y0-4:y0+5, x0-4:x0+5]; j = np.unravel_index(c.argmax(), c.shape)
        if c[j] < 7*sd: continue
        y1, x1 = y0-4+j[0], x0-4+j[1]; w = g[y1-2:y1+3, x1-2:x1+3].clip(0); gy, gx = np.mgrid[-2:3, -2:3]; out.append((t.timestamp(), HIP[i], x1+(gx*w).sum()/w.sum(), y1+(gy*w).sum()/w.sum(), a[i], ee))
    return out
def wrong(f): return one(f, 40)
def uv(a, e): e = e+refr(e); return (90-e)*np.sin(a*R), (90-e)*np.cos(a*R)
def back(U_, W_):  # apparent (u, v) to azimuth and true altitude
    ap = 90-np.hypot(U_, W_); return np.degrees(np.arctan2(U_, W_)) % 360, ap-1/np.tan(np.radians(ap+7.31/(ap+4.4)))/60*1.05
def gp(a, e):
    la = np.arcsin(np.sin(LAT*R)*np.sin(e*R)+np.cos(LAT*R)*np.cos(e*R)*np.cos(a*R)); lo = LON*R+np.arctan2(np.sin(a*R)*np.cos(e*R)*np.cos(LAT*R), np.sin(e*R)-np.sin(LAT*R)*np.sin(la)); return la/R, (lo/R+180) % 360-180
def gc(a1, o1, a2, o2): return np.degrees(np.arccos(np.clip(np.sin(a1*R)*np.sin(a2*R)+np.cos(a1*R)*np.cos(a2*R)*np.cos((o1-o2)*R), -1, 1)))
if __name__ == "__main__":
    fs = files()
    with Pool(6) as p: A = np.array(sum(p.map(one, fs, 8), [])); Wr = np.array(sum(p.map(wrong, fs[::5], 8), []))
    def fit(A, hold):
        mu, mv = qh(A[:, 2], A[:, 3])@iu, qh(A[:, 2], A[:, 3])@iv; cu, cv_ = uv(A[:, 4], A[:, 5]); F = lambda x, y: np.stack([(x/90)**i*(y/90)**j for i in range(4) for j in range(4-i)], -1); hid = np.isin(A[:, 1].astype(int), [N[n] for n in hold]); k = ~hid
        for _ in range(8): a1 = np.linalg.lstsq(F(mu[k], mv[k]), (cu-mu)[k], rcond=None)[0]; b1 = np.linalg.lstsq(F(mu[k], mv[k]), (cv_-mv)[k], rcond=None)[0]; U2, W2 = mu+F(mu, mv)@a1, mv+F(mu, mv)@b1; r = np.hypot(U2-cu, W2-cv_); k = (r < .6) & ~hid
        return mu, mv, U2, W2, r, hid
    mu, mv, U2, W2, r, hid = fit(A, HOLD); wr = fit(Wr, HOLD); print("files", len(fs), "detections", len(A), "in calibration", int(((r < .6) & ~hid).sum()), "held out", int(hid.sum()), "held-out within 0.6 deg", round(float((r[hid] < .6).mean()), 3)); print("clock 40 min wrong: detections", len(Wr), "held-out within 0.6 deg", round(float((wr[4][wr[5]] < .6).mean()), 3), "(right clock, same files, detections", int(np.isin(A[:, 0], np.unique(A[:, 0])[::5]).sum()), ")")
    a0, e0 = back(mu, mv); a2, e2 = back(U2, W2); G0 = gp(a0, e0); G2 = gp(a2, e2); tt = np.array([gmst(dt.datetime.fromtimestamp(s)) for s in np.unique(A[:, 0])]); gm = tt[np.searchsorted(np.unique(A[:, 0]), A[:, 0])]
    ix = {h: np.where(HIP == h)[0][0] for h in np.unique(A[:, 1].astype(int))}; ra = np.array([RA[ix[int(h)]] for h in A[:, 1]]); de = np.array([DE[ix[int(h)]] for h in A[:, 1]]); lo = (ra-gm+180) % 360-180
    d0, d2 = gc(*G0, de, lo), gc(*G2, de, lo); good = r < .6; res = {}
    print("published calibration, nothing fitted: ground points off by median %.2f deg = %.0f km" % (np.median(d0[good]), np.median(d0[good])*111.195)); print("held-out stars, refined lens: median %.2f deg = %.0f km" % (np.median(d2[good & hid]), np.median(d2[good & hid])*111.195))
    nt = len(np.unique(A[:, 0]))
    for n, h in N.items():
        q = (A[:, 1] == h); g = q & good
        if not g.any(): print(n, "none"); continue
        al = azel(dt.datetime(2017, 12, 21), RA[HIP == h], DE[HIP == h]); lowc = DE[HIP == h][0]-90+LAT; res[n] = dict(hold=n in HOLD, n=int(g.sum()), of=nt, dec=float(de[g][0]), lat=float(np.median(G2[0][g])), sd=float(np.std(G2[0][g])), km=float(np.median(d2[g])*111.195), km0=float(np.median(d0[g])*111.195), lowest=float(e2[g].min()), low_calc=float(lowc), pts=np.c_[A[g, 0], a2[g], e2[g], G2[0][g], G2[1][g], lo[g], e0[g], A[g, 2], A[g, 3]].round(4).tolist())
        s = res[n]; print(f"{n:10s}{'*' if s['hold'] else ' '} {s['n']:3d}/{nt} ground lat {s['lat']:6.2f} (cat {s['dec']:6.2f}) sd {s['sd']:.2f}  ground point off {s['km']:4.0f} km (as published {s['km0']:4.0f})  lowest {s['lowest']:5.1f} (calc {s['low_calc']:5.1f})")
    json.dump(dict(files=nt, stars=res), open("track.json", "w"))
