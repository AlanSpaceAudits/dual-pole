# per film: clock (video seconds against hours) and the outline of the Orion patch on the original picture
from cam import *
import subprocess, shutil
OUT = {}; W_, H_ = 30, 20.7*(192/214); ra = 84.05; de = -1.0; e = np.linspace(-.5, .5, 9)
edge = [(ra-a*W_, de-.5*H_) for a in e]+[(ra+.5*-W_, de+b*H_) for b in e[1:]]+[(ra+a*W_, de+.5*H_) for a in e[1:]]+[(ra+.5*W_, de-b*H_) for b in e[1:-1]]
edge = [(ra+x*W_, de+y*H_) for x, y in [(a, -.5) for a in e]+[(.5, b) for b in e[1:]]+[(-a, .5) for a in e[1:]]+[(-.5, -b) for b in e[1:-1]]]; er, ed = np.array(edge).T
for n in ["mortlake", "mortlake16", "mtburnett", "ankara", "lipje", "serramanna", "sth", "teide", "chl", "hobbs", "landers", "hko", "mlo"]:
    c = Cam(n); J = json.load(open(f"fit_{n}.json")); p, s = np.array(J["p"]), J["s"]; f = f"pub/Relay_Film_{n}.mp4"
    if c.atlas:
        g = cv2.imread(c.fs[0][1]); h, w = g.shape[:2]; fps = 15.; T_ = np.array([q[0] for q in c.fs]); cl = [[k/fps, T_[k]] for k in np.unique(np.r_[np.arange(0, len(T_), 8), len(T_)-1])]
        if not os.path.exists(f):
            with open(f"l_{n}.txt", "w") as o: [o.write(f"file '{q[1]}'\nduration {1/fps:.5f}\n") for q in c.fs]
            subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-r", "15", "-f", "concat", "-safe", "0", "-i", f"l_{n}.txt", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2,fps=15", "-c:v", "libx264", "-crf", "17", "-g", "15", "-pix_fmt", "yuv420p", "-threads", "3", "-movflags", "+faststart", f])
        v = cv2.VideoCapture(f); cl = [[a*(v.get(7)-1)/(len(T_)-1), b] for a, b in cl]; w, h = int(v.get(3)), int(v.get(4))
    else:
        v = cv2.VideoCapture(HB+f"{n}_15.mp4"); fps = v.get(5); w, h, N = int(v.get(3)), int(v.get(4)), int(v.get(7)); q = json.load(open(f"clk_{n}.json")); cl = [[k/fps, t/3600] for k, t in q]
        if not os.path.exists(f): shutil.copy(HB+f"{n}_15.mp4", f)
    tr = []
    for t in np.arange(max(cl[0][1], c.h0), min(cl[-1][1], c.h1)+.001, 1/6):
        a, el = azel(t, er, ed, c.la, c.lo); a0, e0 = azel(t, np.array([ra]), np.array([-1.2]), c.la, c.lo)
        if e0[0] < 3: continue
        x, y = P(p, a, np.maximum(el, -3), s); tr.append([round(float(t), 3)]+[round(float(q), 4) for xy in zip(x/c.sc/w, y/c.sc/h) for q in xy])
    OUT[n] = dict(w=w, h=h, dur=round(v.get(7)/v.get(5), 2), clock=[[round(a, 3), round(b, 4)] for a, b in cl], patch=tr); print(n, w, h, v.get(5), int(v.get(7)), f"{cl[0][1]:.1f}-{cl[-1][1]:.1f} h", len(tr), f"{os.path.getsize(f)/1e6:.0f} MB", flush=True)
json.dump(OUT, open("films.json", "w"), separators=(",", ":"))
