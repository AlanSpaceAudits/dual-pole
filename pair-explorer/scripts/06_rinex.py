"""Raw RINEX excerpts for the explorer: for each station, the header lines that define the GPS fields (RINEX VERSION / TYPE,
MARKER NAME, SYS / # / OBS TYPES for G) and the GPS observation lines of every epoch on a whole even minute (every 4 min),
exactly as in the file (trailing blanks removed). gzip + base64 per station. Writes ../data/rinex.json."""
import base64, glob, gzip, json, os
TMP = "WORK/gnssdop"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "rinex.json")
res = {}
for f in sorted(glob.glob(f"{TMP}/*_30S_MO.rnx")):
    code = os.path.basename(f)[:4]; L = open(f).read().splitlines(); hdr = []; ty = []; g = False; i = 0
    while "END OF HEADER" not in L[i]:
        l = L[i]
        if "RINEX VERSION / TYPE" in l or "MARKER NAME" in l:
            hdr.append(l.rstrip())
        if "SYS / # / OBS TYPES" in l:
            g = l[0] == "G" or (l[0] == " " and g)
            if g:
                hdr.append(l.rstrip()); ty += l[7:58].split()
        i += 1
    i += 1; out = []
    while i < len(L):
        l = L[i]
        if l[:1] == ">":
            n = int(l[32:35]); mm = int(l[16:18]); sec = float(l[19:29])
            if sec == 0.0 and mm % 4 == 0:
                out.append(l.rstrip()); out += [s.rstrip() for s in L[i + 1:i + 1 + n] if s[:1] == "G"]
            i += n + 1
        else:
            i += 1
    k = ty.index("D1C") if "D1C" in ty else ty.index("L1C")
    res[code] = dict(file=os.path.basename(f).replace(".rnx", ".crx.gz"), hdr=hdr, f=k, s=ty.index("S1C") if "S1C" in ty else None,
                     kind="D1C" if "D1C" in ty else "L1C", z=base64.b64encode(gzip.compress("\n".join(out).encode(), 9)).decode())
    print(code, res[code]["kind"], len(res[code]["z"]) // 1000, "kB", flush=True)
json.dump(res, open(OUT, "w"), separators=(",", ":"))
print("MB", round(os.path.getsize(OUT) / 1e6, 2))
