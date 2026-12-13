"""Claim 3 (compass): measured geomagnetic field at INTERMAGNET observatories, one day of 1-minute data each
(BGS GIN web service, IAGA-2002, XYZ, adjusted or reported: definitive, quasi-definitive or provisional only; variation
data have no absolute baseline and are not used). Day means of X (north), Y (east), Z (down) in nT.
H = sqrt(X^2 + Y^2), inclination I = atan2(Z, H), declination D = atan2(Y, X) (standard definitions, IAGA).
Fetch: https://imag-data.bgs.ac.uk/GIN_V1/GINServices?Request=GetData&format=IAGA2002&observatoryIagaCode=<CODE>
&samplesPerDay=minute&publicationState=adj-or-rep&dataStartDate=<DATE>&dataDuration=1&orientation=XYZF
Raw files: ../data/raw/intermagnet/. Output: ../data/compass.json, ../figs/compass_*.png"""
import glob, json, math, os
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import importlib.util as iu
sp = iu.spec_from_file_location("st", os.path.join(HERE, "scripts", "style.py")); ST = iu.module_from_spec(sp); sp.loader.exec_module(ST)
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "data/raw/intermagnet/*.txt"))):
    L = open(f).read().splitlines()
    hd = {l[:24].strip(): l[24:69].strip() for l in L if l.endswith("|")}
    i = next(k for k, l in enumerate(L) if l.startswith("DATE"))
    a = np.array([[float(x) for x in l.split()[3:7]] for l in L[i + 1:]])
    a = a[(np.abs(a[:, :3]) < 90000).all(1)]
    X, Y, Z = (float(a[:, j].mean()) for j in range(3))
    H = math.hypot(X, Y)
    rows.append(dict(code=hd["IAGA Code"], name=hd["Station Name"], lat=float(hd["Geodetic Latitude"]), lon=float(hd["Geodetic Longitude"]),
                     type=hd["Data Type"], date=L[i + 1][:10], n=len(a), X=X, Y=Y, Z=Z, H=H, F=math.sqrt(H * H + Z * Z),
                     I=math.degrees(math.atan2(Z, H)), D=math.degrees(math.atan2(Y, X))))
rows.sort(key=lambda r: -r["lat"])
json.dump(rows, open(os.path.join(HERE, "data", "compass.json"), "w"), indent=1)

ST.apply()
fig, ax = plt.subplots(figsize=(12, 5.2))
ax.axhline(0, color="#888", lw=.8); ax.axvline(0, color="#888", lw=.8)
ax.plot([r["lat"] for r in rows], [r["I"] for r in rows], "o", color=ST.C[0], ms=7)
for r in rows:
    ax.annotate(r["code"], (r["lat"], r["I"]), textcoords="offset points", xytext=(5, 4), fontsize=9, color="#dde3ec")
ax.set_xlabel("Observatory latitude (°)"); ax.set_ylabel("Measured inclination (dip) I (°): + down, − up")
ax.set_title(f"Measured dip of the magnetic field at {len(rows)} INTERMAGNET observatories, north to south")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "compass_dip.png"), dpi=110); plt.close(fig)

# side view of the measured field at a few stations: a free (dip) needle, and a level needle
pick = [c for c in ("RES", "LER", "HON", "GUA", "HUA", "API", "CNB", "MCQ") if any(r["code"] == c for r in rows)]
fig, axs = plt.subplots(1, len(pick), figsize=(13, 3.3))
for ax, c in zip(axs, pick):
    r = next(q for q in rows if q["code"] == c)
    ax.set_xlim(-1.2, 1.2); ax.set_ylim(-1.2, 1.2); ax.set_aspect("equal"); ax.axis("off")
    ax.plot([-1.1, 1.1], [0, 0], color="#6a7890", lw=1)
    th = math.radians(r["I"]); dx, dy = math.cos(th), -math.sin(th)
    ax.annotate("", xy=(dx, dy), xytext=(-dx, -dy), arrowprops=dict(arrowstyle="-|>", color=ST.C[3], lw=2.5))
    ax.annotate("", xy=(0.9, 0.55), xytext=(-0.9, 0.55), arrowprops=dict(arrowstyle="-|>", color=ST.C[1], lw=2))
    ax.text(0, -1.15, f"{c} {abs(r['lat']):.1f}° {'N' if r['lat'] >= 0 else 'S'}\nI = {r['I']:+.1f}°", ha="center", va="top", fontsize=9)
fig.suptitle("Side view, magnetic north to the right. Red: a free dip needle (north end at the arrow). Blue: a level needle. Grey: level ground.", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "compass_needles.png"), dpi=110); plt.close(fig)
for r in rows:
    print(r["code"], r["lat"], r["type"], r["date"], round(r["H"]), round(r["Z"]), round(r["I"], 2), round(r["D"], 2))
