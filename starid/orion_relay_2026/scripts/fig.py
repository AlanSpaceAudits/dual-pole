import json, math, sys, os, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from cam import C, RA, DE, HIP, gmst
H0 = os.getcwd(); sys.path.insert(0, "presenter_proj_folder"); os.chdir(sys.path[0]); from presenter_proj import proj; os.chdir(H0)
N = {"Rigel": 24436, "Saiph": 27366, "Alnitak": 26727, "Alnilam": 26311, "Mintaka": 25930, "Bellatrix": 25336, "Betelgeuse": 27989, "Sirius": 32349}; D = np.pi/180; R = []; K = []
for n in C:
    if not os.path.exists(f"meas_{n}.json"): continue
    la, lo = C[n][:2]; n_, n = n, n.replace("16", ""); s = json.load(open(f"meas_{n_}.json"))["stars"]
    for k in s:
        de = DE[HIP == N[k]][0]
        for q in s[k]:
            e = q[5]-.97/np.tan(np.radians(q[5]+7.31/(q[5]+4.4)))/60; g = math.degrees(math.acos(min(1, math.sin(la*D)*math.sin(de*D)+math.cos(la*D)*math.cos(de*D)*math.cos((lo-q[8])*D))))*111.195; R.append((e, g/1000, math.dist(proj(la, lo), proj(de, q[8]))/1000, n)); K.append(q[9])
e, g, d = np.array([r[:3] for r in R]).T; nm = np.array([r[3] for r in R]); print(len(R), "measurements", len(set(nm)), "cameras; ground point median km", np.median(K), "90%", np.percentile(K, 90))
for b in (20, 30, 40, 50, 60): q = abs(e-b) < .5; print(f"height {b}: n {q.sum()} cameras {len(set(nm[q]))} globe {g[q].min()*1000:.0f}-{g[q].max()*1000:.0f} sheet {d[q].min()*1000:.0f}-{d[q].max()*1000:.0f}")
gg = [(n, round(float(np.median([k for k, m in zip(K, nm) if m == n])), 1), int((nm == n).sum())) for n in C if n in nm]; print(gg)
q = [math.dist(proj(90, 0), proj(-1.19, l)) for l in range(-180, 180)]; print("belt path from North Pole: globe", round(91.19*111.195), "sheet", round(min(q)), round(max(q)))
COL = dict(zip(["mortlake", "mtburnett", "ankara", "lipje", "serramanna", "sth", "teide", "chl", "hobbs", "landers", "hko", "mlo"], ["#b45309", "#d97706", "#b91c1c", "#be185d", "#7e22ce", "#3730a3", "#1d4ed8", "#0e7490", "#047857", "#4d7c0f", "#a16207", "#57534e"])); LB = dict(mortlake="Mortlake, Australia", mtburnett="Mount Burnett, Australia", ankara="Ankara, Türkiye", lipje="Malo Lipje, Slovenia", serramanna="Serramanna, Sardinia", sth="Sutherland, South Africa", teide="Tenerife, Spain", chl="El Sauce, Chile", hobbs="Wisconsin, USA", landers="California, USA", hko="Haleakala, Hawaii", mlo="Mauna Loa, Hawaii")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13}); BG = "#f7f7f4"; fig, ax = plt.subplots(1, 2, figsize=(16, 9), dpi=120, facecolor=BG, sharey=True); fig.subplots_adjust(left=.055, right=.985, top=.78, bottom=.2, wspace=.06); b = abs(e-30) < .5
for a, x, t in ((ax[0], g, "Globe"), (ax[1], d, "Presenter's map")):
    a.set_facecolor(BG)
    for n in COL: k = nm == n; a.plot(x[k], e[k], ".", ms=4, color=COL[n], label=LB[n])
    a.plot([x[b].min(), x[b].max()], [30, 30], color="#b91c1c", lw=5, solid_capstyle="butt"); a.set(xlim=(0, 40), ylim=(0, 90), xlabel="Distance from the camera to the star's ground point, thousand km"); a.grid(color="#ddd", lw=.8); a.set_axisbelow(True); [a.spines[s].set_visible(False) for s in ("top", "right")]; a.text(0, 1.075, t, transform=a.transAxes, fontsize=18, weight="bold"); a.text(0, 1.025, f"At 30°, every camera and star: {x[b].min()*1000:,.0f} to {x[b].max()*1000:,.0f} km", transform=a.transAxes, color="#444")
ax[0].set_ylabel("Measured height above the horizon, °"); fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=6, frameon=False, markerscale=3, fontsize=11.5, bbox_to_anchor=(.52, .035)); fig.text(.02, .935, "Twelve cameras, eight countries, one line", fontsize=25, weight="bold"); fig.text(.02, .89, f"{len(R):,} measured heights of Orion and Sirius, 15 to 16 December 2026", fontsize=14.5, color="#444"); fig.text(.02, .012, "Orion and Sirius are left out of every lens calibration. Heights corrected for refraction. Map distances: the presenter's sheet. Red bar: everything measured at 29.5° to 30.5°.", fontsize=10.5, color="#777"); fig.savefig("data/rfig.png")
