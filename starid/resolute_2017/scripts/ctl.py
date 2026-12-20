# clock moved, lens left as it is: how many held-out stars still land on their place
from track import *
from multiprocessing import Pool
def sh(q): return one(*q)
J = json.load(open("track.json"))["stars"]; Pt = np.array(sum([s["pts"] for s in J.values()], [])); X, Y = Pt[:, 7], Pt[:, 8]; tu, tv = uv(Pt[:, 1], Pt[:, 2]); bu, bv = qh(X, Y)@iu, qh(X, Y)@iv; F = lambda a, b: np.stack([a**i*b**j for i in range(4) for j in range(4-i)], -1); au = np.linalg.lstsq(F(bu/90, bv/90), tu-bu, rcond=None)[0]; av = np.linalg.lstsq(F(bu/90, bv/90), tv-bv, rcond=None)[0]; H = [N[n] for n in HOLD]; fs = files()[::10]
with Pool(6) as p:
    for m in (0, 4, 10, 20, 40, 90, 180, 360, 720):
        A = np.array(sum(p.map(sh, [(f, m) for f in fs], 4), [])); b1, b2 = qh(A[:, 2], A[:, 3])@iu, qh(A[:, 2], A[:, 3])@iv; U2, W2 = b1+F(b1/90, b2/90)@au, b2+F(b1/90, b2/90)@av; c = uv(A[:, 4], A[:, 5]); r = np.hypot(U2-c[0], W2-c[1]) < .3; h = np.isin(A[:, 1].astype(int), H); print(m, "min: held-out stars on their place", int((r & h).sum()), "all", int(r.sum()))
