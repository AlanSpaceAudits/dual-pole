import urllib.request, gzip, numpy as np, datetime as dt, sys, os, re, hashlib
from concurrent.futures import ThreadPoolExecutor
U = "https://data.phys.ucalgary.ca/sort_by_project/GO-Canada/REGO/stream0/%Y/%m/%d/resu_rego-655/ut%H/%Y%m%d_%H%M_resu_rego-655_6300.pgm.gz"; O = "data/f/"; R = "data/raw_pgm/"
T = [dt.datetime(2017, 12, 20, 20)+dt.timedelta(minutes=3*i) for i in range(501)]
def one(t):
    o = O+t.strftime("%Y%m%d_%H%M.npz")
    if os.path.exists(o): return None
    u = t.strftime(U); loc = R+u.split("/")[-1]
    for k in range(3):
        try:
            z = open(loc, "rb").read() if os.path.exists(loc) else urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read(); d = gzip.decompress(z); n = 512*512*2; im = []; ts = []; i = 0
            while True:
                j = d.find(b"P5", i)
                if j < 0: break
                e = d.find(b"65535\n", j)
                if e < 0: break
                h = d[j:e].decode("latin1"); m = re.search(r"Image request start: (\S+ \S+)", h); ts.append(m[1] if m else ""); e += 6; im.append(np.frombuffer(d[e:e+n], ">u2").reshape(512, 512).astype(np.float32)); i = e+n
            a = np.array(im); med = np.median(a, 0); s = np.abs(a-med); a[s > 2500] = np.nan; np.savez_compressed(o, m=np.nanmean(a, 0).astype(np.float32), n=len(im), t0=ts[0], t1=ts[-1], url=u, sha256=hashlib.sha256(z).hexdigest(), size=len(z)); return None
        except Exception as x: err = repr(x)
    return t.isoformat()+" "+err
if __name__ == "__main__":
    if len(sys.argv) > 1: print(one(T[int(sys.argv[1])])); sys.exit()
    with ThreadPoolExecutor(4) as p: bad = [b for b in p.map(one, T) if b]
    print("missing", len(bad), bad[:5])
