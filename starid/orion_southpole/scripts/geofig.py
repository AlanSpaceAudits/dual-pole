import numpy as np, cv2, itertools, json
from PIL import Image, ImageDraw, ImageFont
exec(open("work/common.py").read().split("T0, T1")[0])
z = np.load("work/geo.npz"); B, g1, d1, pk, M, cat = [z[k] for k in ("B", "g1", "d1", "pk", "M", "cat")]; M = {int(m[0]): m for m in M}
NM = {32349: "Sirius", 24436: "Rigel", 26311: "Alnilam", 26727: "Alnitak", 30324: "Mirzam", 27366: "Saiph", 25985: "Arneb", 26241: "Iota Ori", 23875: "Cursa", 25606: "Nihal", 23685: "Epsilon Lep", 24305: "Mu Lep", 25281: "Eta Ori", 27288: "Zeta Lep", 24674: "Tau Ori", 27072: "Gamma Lep", 28103: "Eta Lep", 27654: "Delta Lep", 34045: "Gamma CMa", 33347: "Iota CMa", 33160: "Theta CMa"}
SHAPE = [((200, 40, 0), [(27366, 26727), (26727, 26311), (26311, 25281), (25281, 24436), (24436, 24674), (24436, 27366), (26241, 26311), (26241, 27366)]), ((0, 90, 190), [(25985, 24305), (24305, 23685), (23685, 25606), (25606, 25985), (25606, 27072), (27072, 27654), (27654, 28103), (28103, 27288), (27288, 25985)]), ((0, 130, 60), [(32349, 30324), (32349, 33347), (33347, 34045), (34045, 33160), (33160, 33347)]), ((140, 60, 160), [(24436, 23875)])]
def v(r, d): r, d = np.radians(r), np.radians(d); return np.array([np.cos(d)*np.cos(r), np.cos(d)*np.sin(r), np.sin(d)])
def sep(a, b): return np.degrees(np.arccos(np.clip(v(*a)@v(*b), -1, 1)))
dr = np.median([(m[4]-m[1])*np.cos(np.radians(m[2])) for m in M.values()]); dd = np.median([m[5]-m[2] for m in M.values()]); res = [np.hypot((m[4]-m[1])*np.cos(np.radians(m[2]))-dr, m[5]-m[2]-dd) for m in M.values()]
P = [(a, b, sep(M[a][1:3], M[b][1:3]), sep(M[a][4:6], M[b][4:6])) for a, b in itertools.combinations(M, 2)]; e = np.array([q[3]-q[2] for q in P]); print("common shift", round(dr, 3), round(dd, 3), "| scatter median", round(np.median(res), 3), "max", round(max(res), 3), "deg |", len(P), "pairs, difference rms", round(np.sqrt((e**2).mean()), 3), "max", round(np.abs(e).max(), 2))
key = [(26727, 26311), (26727, 27366), (26727, 24436), (26311, 24436), (26311, 25281), (24436, 27366), (24436, 23875), (27366, 25985), (24436, 32349), (25985, 25606)]; T = [(NM[a], NM[b], sep(M[a][1:3], M[b][1:3]), sep(M[a][4:6], M[b][4:6])) for a, b in key]
for t in T: print(f"{t[0]}-{t[1]}: sky {t[2]:.2f} footage {t[3]:.2f}")
full = [(RA[i], DEC[i], V[i], HIP[i]) for i in range(len(RA)) if 79 < RA[i] < 87.5 and -5 < DEC[i] < 0.5]; print("stars near the belt to V 5.5+:", [(int(h), round(r, 2), round(d, 2), v_) for r, d, v_, h in full]); print("spots near the belt:", [tuple(np.round(q, 2)) for q in pk if 79 < q[0] < 87.5 and q[1] > -5])
ft = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans%s.ttf" % ("-Bold" if b else ""), s); K = 22.6; R0, R1_, D0, D1 = 66.5, 107.5, -24.6, 1.6; W, H = int((R1_-R0)*K), int((D1-D0)*K); X0 = [20, 20+W+26]; Y0 = 108
im = Image.new("RGB", (2*W+66, H+Y0+96), (247, 247, 244)); d = ImageDraw.Draw(im); EDGE = lambda de: np.interp(de, [-25, -16.7, -9.7, -8.2, -1.9, -1.2], [0, 0.05, 0.16, 0.18, 0.31, 0.31]); SS = np.interp
rr, dg = np.meshgrid(np.linspace(R0, R1_, W), np.linspace(D0, D1, H)); mp = cv2.remap(B.astype(np.float32), ((rr-g1[0]+dr)/(g1[1]-g1[0])).astype(np.float32), ((dg+EDGE(dg)+dd-d1[0])/(d1[1]-d1[0])).astype(np.float32), cv2.INTER_CUBIC, borderValue=0)
gain = np.interp(dg, [-12, -6, -3, 0], [14, 9, 5, 3.6]); I = 255-(np.clip((mp-0.05*gain)/gain, 0, 1)**0.6*255).astype(np.uint8); im.paste(Image.fromarray(I).convert("RGB"), (X0[0], Y0)); d.rectangle([X0[1], Y0, X0[1]+W, Y0+H], fill="white")
at = lambda k, r, de: (X0[k]+(r-R0)*K, Y0+(de-D0)*K)
for i in range(len(RA)):
    if R0+.3 < RA[i] < R1_-.3 and D0+.3 < DEC[i] < 0 and V[i] < 5.3: x, y = at(1, RA[i], DEC[i]); r = max(1.2, 8.5-1.45*max(V[i], -0.5)); d.ellipse([x-r, y-r, x+r, y+r], fill=(0, 0, 0))
OF = {23685: (-55, -28), 24305: (-55, 24), 25606: (-8, -62), 25985: (58, -14), 27288: (-38, 46), 28103: (56, 24), 27072: (46, -30), 27654: (60, 4), 30324: (-48, -32), 32349: (-34, 60), 33347: (-46, -48), 34045: (-24, 148), 33160: (-52, 34), 27366: (58, -24), 24436: (-58, -40), 24674: (-72, 4), 23875: (-52, 34), 26241: (112, -26), 25281: (-62, 10), 26727: (72, -18), 26311: (76, 22)}; NM[26241] = "Sword (Iota Ori)"
def point(x, y, o, name, c):
    u = np.array(o, float); u /= np.hypot(*u); ex, ey = x+o[0], y+o[1]; d.line([(x+u[0]*9, y+u[1]*9), (ex, ey)], fill=c, width=2); a = "mb" if abs(o[0]) < 40 and o[1] < 0 else "mt" if abs(o[0]) < 40 else "lm" if o[0] > 0 else "rm"; d.text((ex+(5 if a == "lm" else -5 if a == "rm" else 0), ey+(3 if a == "mt" else -3 if a == "mb" else 0)), name, font=ft(17), fill=c, anchor=a, stroke_width=3, stroke_fill="white")
for k in (0, 1):
    pos = {h: at(k, *( (m[4]-dr/np.cos(np.radians(m[2])), m[5]-dd) if k == 0 else (m[1], m[2]))) for h, m in M.items()}
    for c, L in SHAPE:
        for a, b in L:
            p0, p1 = np.array(pos[a]), np.array(pos[b]); u = (p1-p0)/np.hypot(*(p1-p0)); d.line([tuple(p0+u*13), tuple(p1-u*13)], fill=tuple(int(q*0.5+127) for q in c), width=2)
        for h in {q for ab in L for q in ab}:
            if h == 24436 and c == (140, 60, 160): continue
            point(*pos[h], OF[h], NM[h], c)
    x, y = at(k, RA[HIP == 25930][0], DEC[HIP == 25930][0])
    point(x, y, (-74, 18), "Mintaka" + (" (not clear)" if k == 0 else ""), (200, 40, 0)); yh = at(k, 70, 0.0)[1]+14; d.rectangle([X0[k], Y0, X0[k]+W, Y0+H], outline=(90, 90, 90), width=2)
d.text((20, 14), "Orion at the South Pole: the footage against the star catalogue", font=ft(30), fill=(20, 20, 20)); d.text((X0[0], 74), "The footage: hours 1 to 3 averaged (inverted). Horizon at the bottom.", font=ft(19), fill=(20, 20, 20)); d.text((X0[1], 74), "The catalogue: the same stars, same scale, same lines", font=ft(19), fill=(20, 20, 20))
d.text((20, Y0+H+16), f"{len(M)} of {len(cat)} catalogue stars (to magnitude 4.6) fall on a spot in the footage; with the pattern slid sideways, at most 4 do. Angles between stars agree to {np.sqrt((e**2).mean()):.2f}° (rms, {len(P)} pairs).", font=ft(19, False), fill=(20, 20, 20)); d.text((20, Y0+H+50), "Footage: Robert Schwarz, vimeo.com/347774393 (2019). Catalogue: Hipparcos, places of 2019.", font=ft(16, False), fill=(100, 100, 100)); im.save("work/geo.png"); print(im.size)
