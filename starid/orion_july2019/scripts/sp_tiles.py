exec(open("common.py").read())
import cv2, numpy as np, json
c = cv2.VideoCapture(F); fps = c.get(cv2.CAP_PROP_FPS); N = 100; tiles = []; ts = []
u, v = np.meshgrid(np.linspace(0, 1, 310), np.linspace(0, 1, 214)); ra = 84.05 + (0.5 - u) * 30; de = -1 + (0.5 - v) * 20.7
for i in range(N):
    t = T0 + (T1 - T0) * i / (N - 1); c.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps)); ok, f = c.read()
    if not ok: continue
    X, Y = proj(t, ra, de - refr(-de)); tile = cv2.remap(f, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC); tile[de > 0.6] = (tile[de > 0.6] * 0.35).astype(np.uint8)
    tiles.append(cv2.resize(tile, (194, 134), interpolation=cv2.INTER_AREA)); ts.append(round(p[7] * (t - T0) / 15.0411, 4))
rows = (len(tiles) + 5) // 6; S = np.zeros((rows * 134, 6 * 194, 3), np.uint8)
for i, tl in enumerate(tiles): S[(i // 6) * 134:(i // 6 + 1) * 134, (i % 6) * 194:(i % 6 + 1) * 194] = tl
O = ""; cv2.imwrite(O + "southpole2019_sprite.jpg", S, [cv2.IMWRITE_JPEG_QUALITY, 88]); json.dump({"elapsed_h": ts}, open(O + "southpole2019.json", "w")); print(len(tiles), ts[-1])
