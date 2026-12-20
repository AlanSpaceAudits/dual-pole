# builds data.js and the picture sheets of the Orion circuit sim
import json, numpy as np, cv2, sys
O = sys.argv[1]; TZ = dict(mortlake=11, mtburnett=11, ankara=3, lipje=1, serramanna=1, sth=2, teide=0, chl=-3, hobbs=-6, landers=-8, hko=-10, mlo=-10)
C = [("mortlake", "Mortlake, Australia", "#ffcd5a", -38.07, 142.68), ("mtburnett", "Mount Burnett, Australia", "#ffa046", -37.97, 145.49), ("ankara", "Ankara, Türkiye", "#ff7878", 40.17, 31.92), ("lipje", "Malo Lipje, Slovenia", "#f082c8", 45.80, 14.92), ("serramanna", "Serramanna, Sardinia", "#c896ff", 39.42, 8.92), ("sth", "Sutherland, South Africa", "#96a0ff", -32.38, 20.81), ("teide", "Tenerife, Spain", "#6ebeff", 28.25, -16.83), ("chl", "El Sauce, Chile", "#5ae1eb", -30.47, -70.77), ("hobbs", "Wisconsin, USA", "#64ebaa", 44.82, -91.27), ("landers", "California, USA", "#96eb64", 34.29, -116.38), ("hko", "Haleakala, Hawaii", "#d7eb5a", 20.71, -156.26), ("mlo", "Mauna Loa, Hawaii", "#f0f0aa", 19.54, -155.58)]
cams, pts = [], []
for i, (n, name, col, la, lo) in enumerate(C):
    z = np.load(f"crop_{n}.npz"); im, t = z["im"], z["t"]; S = [json.load(open(f"meas_{n}.json"))["stars"]]
    if n == "mortlake": z = np.load("crop_mortlake16.npz"); im = np.concatenate([im, z["im"]]); t = np.r_[t, z["t"]]; S.append(json.load(open("meas_mortlake16.json"))["stars"])
    if n == "lipje": im = np.array([np.clip((cv2.GaussianBlur(q, (0, 0), 1.5).astype(np.float32)-62)*2.1, 0, 255).astype(np.uint8) for q in im])
    seen = np.array(sorted(q[0] for s in S for q in s["Alnilam"])); keep, last = [], -9
    for j, x in enumerate(t):
        if x-last >= .24 and len(seen) and np.abs(seen-x).min() < .13: keep.append(j); last = x
    sh = np.zeros((((len(keep)+5)//6)*134, 6*194, 3), np.uint8)
    for k, j in enumerate(keep): y, x = (k//6)*134, (k % 6)*194; sh[y:y+134, x:x+194] = cv2.resize(im[j], (194, 134), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f"{O}/img/{n}.jpg", sh, [cv2.IMWRITE_JPEG_QUALITY, 80]); cams.append(dict(id=n, name=name, col=col, la=la, lo=lo, tz=TZ[n], pic=[round(float(t[j]), 3) for j in keep], seen=[round(float(x), 3) for x in seen if x <= 37]))
    for b, star in enumerate(("Alnitak", "Alnilam", "Mintaka")):
        for s in S:
            for q in s[star]:
                if 11.2 <= q[0] <= 36.3: pts.append([round(q[0], 3), i, b, round(q[6], 2), round(q[7], 2), round(q[9])])
pts.sort(); land = [[[round(x, 1), round(y, 1)] for x, y in p[0]] for f in json.load(open("data/land.json"))["features"] for p in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"])]
open(f"{O}/data.js", "w").write("window.CAMS="+json.dumps(cams, ensure_ascii=False, separators=(",", ":"))+";\nwindow.PTS="+json.dumps(pts, separators=(",", ":"))+";\nwindow.LAND="+json.dumps(land, separators=(",", ":"))+";\n"); print(len(pts), "points", [len(c["pic"]) for c in cams], "median km", np.median([p[5] for p in pts]))
