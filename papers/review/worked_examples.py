"""Worked examples for the equations in Dual_Pole_Claims_Review.tex. Every input is read from the claim-test data,
the pair explorer data or the files they read. Prints the values that the paper fills into each worked example."""
import csv, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CT = os.path.dirname(HERE); DOS = os.path.dirname(CT)
J = lambda *p: json.load(open(os.path.join(*p)))
G = J(DOS, "pair_explorer/data/gnss.json"); C = G["c"]; F1, F2 = G["f1"], G["f2"]
SAT = J(CT, "data/sat.json"); SUN = J(CT, "data/sun.json"); CMP = J(CT, "data/compass.json"); PR = J(CT, "data/pairs.json")
EV = J(DOS, "tarawa_nauru/data/explorer_values.json"); DB = J(DOS, "pair_explorer/data/dopbase.json")
RC = J(DOS, "pair_explorer/data/rangechange.json")


def rec(st, k, sv):
    e = G["spp"][st][k]
    return e, next(s for s in e["s"] if s[0] == sv)


print("== pseudorange, ionosphere-free, measured range: G28 at KIRI, epoch k=88 (07:20:00 GPS time)")
e, s = rec("KIRI", 88, "G28"); sv, c1, c2, pif, cdts, rho, res, sx, sy, sz = s
print(f"f1={F1} f2={F2} c={C}")
print(f"C1C={c1:.3f} C2W={c2:.3f} P_IF={pif:.3f} check={(F1**2*c1-F2**2*c2)/(F1**2-F2**2):.3f}")
print(f"factor f2^2/(f1^2-f2^2)={F2**2/(F1**2-F2**2):.5f}  P2-P1={c2-c1:.3f}")
print(f"c*dt_s={cdts:.3f} c*dt_r={e['clk']:.3f} measured range={pif + cdts - e['clk']:.3f} orbit rho={rho:.3f} residual={res:.3f}")
X = np.array(e["x"]); S = np.array([sx, sy, sz])
print(f"station X={X.tolist()} sat S={S.tolist()} |S-X|={np.linalg.norm(S - X):.3f}")
d = S - X; el = math.degrees(math.asin(np.dot(d / np.linalg.norm(d), X / np.linalg.norm(X))))
print(f"elevation={el:.3f} deg; up.d/|d|={np.dot(d/np.linalg.norm(d), X/np.linalg.norm(X)):.5f}")

print("== range rate from Doppler")
lam = C / F1
for nm, D in (("G19 KIRI 00:00:00 (page RINEX line)", -143.262), ("G10 KIRI 09:00:00 (raw RINEX table)", 236.324), ("G10 NAUR 09:00:00", 12.930)):
    print(f"{nm}: D={D} Hz lambda={lam:.6f} m rdot={-lam * D:.3f} m/s")
print("== integrated range change G29", {k: RC["KIRI_G29_1"][k] for k in ("shrank", "grew", "p_shrank", "p_grew", "p_tca")})

print("== single difference G10 k=108 (09:00:00 GPS time)")
ea, a = rec("KIRI", 108, "G10"); eb, b = rec("NAUR", 108, "G10")
sd = (a[3] + a[4]) - (b[3] + b[4]); dr = (a[3] + a[4] - ea["clk"]) - (b[3] + b[4] - eb["clk"])
print(f"KIRI P_IF={a[3]:.3f} cdts={a[4]:.3f} clk={ea['clk']:.3f}; NAUR P_IF={b[3]:.3f} cdts={b[4]:.3f} clk={eb['clk']:.3f}")
print(f"SD={sd:.3f} m  dr(clocks removed)={dr:.3f} m  clk diff={ea['clk'] - eb['clk']:.3f}")
print(f"sd baseline at k=108: {EV['sd_0900']}  day median {EV['sd_median']:.3f} n={EV['sd_n']}")

print("== double difference G28 - G10 at k=88")
ea, a28 = rec("KIRI", 88, "G28"); eb, b28 = rec("NAUR", 88, "G28"); _, a10 = rec("KIRI", 88, "G10"); _, b10 = rec("NAUR", 88, "G10")
sd28 = (a28[3] + a28[4]) - (b28[3] + b28[4]); sd10 = (a10[3] + a10[4]) - (b10[3] + b10[4])
print(f"SD28={sd28:.3f} SD10={sd10:.3f} DD={sd28 - sd10:.3f}; one_G28_G10={EV['one_G28_G10']}")

print("== projection", EV["proj_G28"], "check", EV["proj_G28"]["blen"] * math.cos(math.radians(EV["proj_G28"]["th"])))
print("== max dr", EV["max_dr"])

print("== zero crossings / Gauss-Newton")
p = next(q for q in DB["pairs"] if q["sv"] == "G05")
h = lambda t: f"{int(t)//3600:02d}:{int(t)%3600//60:02d}:{t%60:06.3f}"
print(f"G05 tK={h(p['tK'])} tN={h(p['tN'])} dTmeas={p['dTmeas']:.3f} dTpred={p['dTpred']:.3f} resid={p['resid']:.3f} sK={p['sK']} sN={p['sN']}")
for i, it in enumerate(DB["iters"]):
    print(i + 1, {k: round(v, 6) for k, v in it.items()})
print({k: DB[k] for k in ("n", "lat", "lon", "lat_survey", "lon_survey", "tau_s", "base_km", "sigma_km", "s0", "rms_s", "survey_km", "shift_from_survey_km", "h_held_m")})

print("== laser", SAT["slr"]["with_elev"][0], "flat h=", SAT["slr"]["with_elev"][0]["km"] * math.sin(math.radians(SAT["slr"]["with_elev"][0]["el"])))
print("   one-way time for shortest range (ms):", SAT["slr"]["min"]["km"] / 299792.458 * 1e3, "round trip ms:", 2 * SAT["slr"]["min"]["km"] / 299792.458 * 1e3)

print("== Sun: Fort Peck 2023-03-19")
r = next(r for r in SUN["years"]["fpk"]["2023"]["march"]["rows"] if r["date"] == "2023-03-19"); lat = SUN["stations"]["fpk"]["lat"]; h0 = SUN["years"]["fpk"]["2023"]["h0"]
L = r["L"]; H0 = L / 60 * 7.5; R = math.radians
print(f"L={L} min H0={H0:.3f} deg lat={lat} h0={h0:.4f} dec(page)={r['dec']:.4f}")
dd = r["dec"]; print(f"lhs cosH0={math.cos(R(H0)):.5f} rhs={(math.sin(R(h0)) - math.sin(R(lat)) * math.sin(R(dd))) / (math.cos(R(lat)) * math.cos(R(dd))):.5f}")

print("== compass RES")
c = next(c for c in CMP if c["code"] == "RES")
print(c, "H=", math.hypot(c["X"], c["Y"]), "I=", math.degrees(math.atan2(c["Z"], math.hypot(c["X"], c["Y"]))), "D=", math.degrees(math.atan2(c["Y"], c["X"])))

print("== sheet distance 1N/1S on 180")
sys.path.insert(0, os.path.join(DOS, "doris_sim", "scripts"))
from presenter_proj import proj
for a_, b_ in (((1, 180), (-1, 180)), ((1, 0), (-1, 0))):
    p_, q_ = proj(*a_), proj(*b_); print(a_, b_, [round(v, 1) for v in p_], [round(v, 1) for v in q_], round(math.dist(p_, q_), 1))
print(PR["dateline"])

print("== speed BETB-FUUC", next(d_ for d_ in PR["doris"] if d_["a"] == "BETB" and d_["b"] == "FUUC"))
print("== cot delta at 49 deg 17 min:", 1 / math.tan(math.radians(49 + 17 / 60)))
print("== ping bound: (35.68+105.49)/2 ms * c =", (35.68 + 105.49) / 2 / 1000 * 299792.458, "km")
