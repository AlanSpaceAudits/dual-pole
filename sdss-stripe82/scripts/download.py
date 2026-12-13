"""Download SDSS DR17 raw idR frames (and asTrans) for the Stripe 82 drift-scan test."""
import os, subprocess, datetime, json
BASE = "https://data.sdss.org/sas/dr17/eboss"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "raw")
# run -> (fields with all five filters, fields with r only)
PLAN = {3384: ([35, 369, 736], []), 3360: ([361], [27]), 1755: ([], [76, 376]), 94: ([], [168, 435]), 125: ([], [74, 442])}
rows = []
for run, (full, ronly) in PLAN.items():
    for fld, bands in [(f, "riuzg") for f in full] + [(f, "r") for f in ronly]:
        for cc in range(1, 7):
            for b in bands:
                name = f"idR-{run:06d}-{b}{cc}-{fld:04d}.fit.Z"
                url = f"{BASE}/photo/data/{run}/fields/{cc}/{name}"
                out = os.path.join(ROOT, "idR", name)
                if not os.path.exists(out):
                    subprocess.run(["curl", "-s", "-f", "-o", out, url], check=True)
                rows.append((name, url))
    rows.append((f"asTrans-{run:06d}.fit", f"{BASE}/photo/redux/301/{run}/astrom/asTrans-{run:06d}.fit"))
json.dump(rows, open(os.path.join(ROOT, "files.json"), "w"), indent=0)
print(len(rows), "files")
