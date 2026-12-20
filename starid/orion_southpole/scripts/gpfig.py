import json, numpy as np, sys, math
sys.path.insert(0, "../../../doris_sim/scripts"); import os; os.chdir(sys.path[0]); from presenter_proj import proj
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from PIL import Image
g = json.load(open("work/gpcirc.json")); b = json.load(open("work/gpbelt.json")); g["Alnilam"] = b["Alnilam"]; hr = 2.2194/15.0411
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "text.color": "#1a1a1a", "axes.labelcolor": "#444", "xtick.color": "#555", "ytick.color": "#555"})
fig = plt.figure(figsize=(16, 8.4), dpi=120, facecolor="#f7f7f4"); ax = fig.add_axes([0.055, 0.17, 0.42, 0.63], facecolor="#f7f7f4"); C = {"Sirius": "#1f5fad", "Saiph": "#8a5a00", "Rigel": "#c2410c", "Sword": "#6b7280", "Alnitak": "#9d174d"}
for n, c in C.items():
    q = np.array(g[n]["pts"]); ax.plot((q[:, 0]-5.94)*hr, -q[:, 1], "o", ms=5, color=c); ax.axhline(-g[n]["lat"], color=c, lw=1, alpha=.45); ax.text(25.4, -g[n]["lat"], f"{n}\n{-g[n]['lat']:.1f}° S", color=c, va="center", fontsize=12.5, weight="bold")
ax.set(xlim=(0, 25.2), ylim=(0, 19), xlabel="Hours of film", ylabel="Height above the horizon = latitude of the ground path, °S"); ax.grid(axis="y", color="#ddd", lw=.8); ax.set_axisbelow(True); [ax.spines[s].set_visible(False) for s in ("top", "right")]
bx = fig.add_axes([0.56, 0.115, 0.43, 0.70]); im = Image.open("../../sources/website/assets/normal_68f2fdff8e2aa.jpg").convert("L"); W, H = im.size; bx.imshow(im.resize((W//3, H//3)), cmap="gray", extent=[0, W, H, 0], vmin=-60, vmax=215); bx.axis("off"); K = 11.818777679362267; P = lambda la, lo: (2258+proj(la, lo)[0]/K, 1649-proj(la, lo)[1]/K); pole = P(-90, 0); d = g["Sirius"]["lat"]; R = [(l, math.dist(proj(-90, 0), proj(d, l))) for l in range(-180, 180)]; lo, hi = min(R, key=lambda q: q[1]), max(R, key=lambda q: q[1])
xy = np.array([P(d, l) for l in range(-180, 181)]); bx.plot(*xy.T, color="#1f5fad", lw=3.2); bx.text(2258, 3470, "ground path of Sirius on the presenter's map", color="#1f5fad", weight="bold", ha="center", va="top", fontsize=13)
for (l, r), c, al, dx, dy in ((lo, "#15803d", "left", 60, 40), (hi, "#b91c1c", "right", 330, 330)):
    q = P(d, l); bx.annotate("", q, pole, arrowprops=dict(arrowstyle="-|>", color=c, lw=3.4)); m = ((q[0]+pole[0])/2+dx, (q[1]+pole[1])/2+dy); bx.text(*m, f"{r:,.0f} km", color=c, weight="bold", fontsize=15, ha=al, va="center", bbox=dict(fc="white", ec="none", alpha=.85, pad=2.5))
bx.plot(*pole, "o", color="black", ms=9); bx.set_xlim(330, 4250); bx.set_ylim(3560, 0)
s = g["Sirius"]; km = (90+s["lat"])*111.195; fig.text(0.02, 0.945, "One height for 25 hours means one distance from the South Pole", fontsize=23, weight="bold"); fig.text(0.02, 0.862, "Measured at the South Pole: each star holds its height\nall the way round", fontsize=14.5, weight="bold", color="#333"); fig.text(0.56, 0.862, f"Sirius, globe: {km:,.0f} km, steady to {s['sd']*111:.0f} km.\nPresenter's map: {lo[1]:,.0f} to {hi[1]:,.0f} km", fontsize=14.5, weight="bold", color="#333")
fig.text(0.02, 0.035, f"Film: Robert Schwarz, vimeo.com/347774393 (2019). Heights corrected for refraction; the lens was calibrated without Orion and its neighbours. Map: the presenter's sheet, 11.82 km per pixel.", fontsize=11, color="#777")
fig.savefig("work/gp.png"); print(lo, hi, km)
