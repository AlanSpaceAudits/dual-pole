"""Doppler Kit outputs for the explorer (KIRI and NAUR, 1 November 2026): the app's waterfall and S-curve renders cropped to the
plot panel (x >= 548 px of 1400; the left panel is not embedded), the per-pass trace CSVs of every KIRI-NAUR satellite pair and the
KIRI_NAUR_comparison table. Writes ../data/dopplerkit.json."""
import base64, csv, glob, io, json, os
from PIL import Image
DK = "DOSSIER/measurements/gnss_doppler/doppler_kit"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "dopplerkit.json")
img = {}
for f in []:  # the per-satellite featured renders carry the waterfalls

    im = Image.open(f).convert("RGB"); im = im.crop((548, 0, im.width, im.height))
    b = io.BytesIO(); im.save(b, "JPEG", quality=88); img[os.path.basename(f)[:-4]] = base64.b64encode(b.getvalue()).decode()
    im.save(f"WORK/dk_crop_{os.path.basename(f)[:-4]}.jpg", quality=88)
rows = list(csv.DictReader(open(f"{DK}/KIRI_NAUR_comparison.csv")))
def trace(st, sv, p):
    r = list(csv.DictReader(open(f"{DK}/{st}_{sv}_p{p}_trace.csv")))
    return [[round(float(x["t_s"]), 1), round(float(x["f_offset_Hz"]), 2), float(x["snr_dB"]) if x["snr_dB"] else None] for x in r]
num = lambda v: None if v in ("", None) else float(v)
comp = []
for r in rows:
    comp.append(dict(sv=r["sat"], kp=r["kiri_pass"], np=r["naur_pass"], ks=r["kiri_span_utc"], ns=r["naur_span_utc"],
                     tk=r["cubic_tca_kiri_utc"][11:23], tn=r["cubic_tca_naur_utc"][11:23], dt=num(r["dt_cubic_s"]),
                     t0k=r["free_t0_kiri_utc"][11:23], t0n=r["free_t0_naur_utc"][11:23], vk=num(r["free_v_kiri_m_s"]), vn=num(r["free_v_naur_m_s"]),
                     dk=num(r["free_d_kiri_km"]), dn=num(r["free_d_naur_km"]),
                     ))
json.dump(dict(img=img, comp=comp), open(OUT, "w"), separators=(",", ":"))
print(len(comp), "pairs", round(os.path.getsize(OUT) / 1e6, 2), "MB")
