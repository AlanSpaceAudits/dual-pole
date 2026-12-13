"""Star detection and second-moment shapes on raw SDSS idR drift-scan frames (own code).

Per frame: bias from the prescan/overscan columns, column response from the column sky median (TDI flat is 1-D),
background from a block median, detection on a smoothed image, adaptive Gaussian-weighted second moments.
Output: data/derived/stars.csv (one row per measured source) and data/derived/frames.csv (one row per frame).
"""
import csv, glob, os, re, subprocess, sys
from multiprocessing import Pool
import numpy as np
from scipy import ndimage as ndi
from astropy.io import fits

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RAW = f"{ROOT}/data/raw"
DER = f"{ROOT}/data/derived"
PIX = 0.396          # arcsec per pixel (Gunn et al. 1998)
NCOL, NROW = 2048, 1361
SAT_RAW = 50000      # raw ADU; the converter saturates near 61,000
os.makedirs(DER, exist_ok=True)


def read_idr(path):
    raw = subprocess.run(["gzip", "-dc", path], capture_output=True, check=True).stdout
    hdr, i = {}, 0
    while True:
        c = raw[i:i + 80].decode("ascii", "replace"); i += 80
        k = c[:8].strip()
        if c[8:10] == "= ":
            v = c[10:].split("/")[0].strip().strip("'").strip()
            hdr.setdefault(k, v)
        if k == "END":
            break
    off = ((i + 2879) // 2880) * 2880
    d = np.frombuffer(raw[off:off + 2128 * NROW * 2], ">u2").reshape(NROW, 2128).astype(np.float64)
    return hdr, d


def calibrate(d):
    """Bias per half from prescan+overscan, column response from the column sky median, block-median background."""
    left = d[:, 40:1064] - np.median(d[:, 0:40])
    right = d[:, 1064:2088] - np.median(d[:, 2088:2128])
    img = np.hstack([left, right])
    rawdata = d[:, np.r_[40:1064, 1064:2088]]
    col = np.median(img, axis=0)
    resp = col / np.median(col)
    resp[resp < 0.2] = np.nan  # dead columns
    img = img / resp
    b = 64
    blk = np.nanmedian(img[: NROW // b * b].reshape(NROW // b, b, NCOL // b, b).transpose(0, 2, 1, 3).reshape(NROW // b, NCOL // b, -1), axis=2)
    bg = ndi.zoom(blk, (NROW / blk.shape[0], NCOL / blk.shape[1]), order=1)
    img = img - bg
    bad = ~np.isfinite(img)
    img[bad] = 0
    return img, rawdata, bad


def adaptive_moments(st, x0, y0, iters=40):
    """Gaussian-weighted moments, weight matched to the source; returns centroid and covariance (pixels)."""
    n = st.shape[0]
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    C = np.array([[2.0, 0.0], [0.0, 2.0]])
    xc, yc = x0, y0
    for _ in range(iters):
        Ci = np.linalg.inv(C)
        dx, dy = xx - xc, yy - yc
        w = np.exp(-0.5 * (Ci[0, 0] * dx * dx + 2 * Ci[0, 1] * dx * dy + Ci[1, 1] * dy * dy))
        f = st * w
        s = f.sum()
        if s <= 0:
            return None
        nxc, nyc = (f * xx).sum() / s, (f * yy).sum() / s
        dx, dy = xx - nxc, yy - nyc
        M = np.array([[(f * dx * dx).sum(), (f * dx * dy).sum()], [(f * dx * dy).sum(), (f * dy * dy).sum()]]) / s
        Cn = 2.0 * M
        if np.linalg.det(Cn) <= 0 or Cn[0, 0] <= 0 or Cn[1, 1] <= 0:
            return None
        done = np.abs(Cn - C).max() < 1e-4 and abs(nxc - xc) < 1e-4 and abs(nyc - yc) < 1e-4
        C, xc, yc = Cn, nxc, nyc
        if abs(xc - x0) > 3 or abs(yc - y0) > 3 or C.max() > 400:
            return None
        if done:
            return xc, yc, C
    return None


def shape(C):
    """Elongation 1 - b/a and position angle of the major axis from the scan (row) direction, degrees."""
    cxx, cyy, cxy = C[0, 0], C[1, 1], C[0, 1]
    tr, det = cxx + cyy, cxx * cyy - cxy * cxy
    disc = np.sqrt(max(tr * tr / 4 - det, 0))
    a2, b2 = tr / 2 + disc, tr / 2 - disc
    pa = 0.5 * np.degrees(np.arctan2(2 * cxy, cyy - cxx))  # 0 = along scan (rows), +90 = across scan
    return 1 - np.sqrt(max(b2, 0) / a2), pa


def measure_frame(path):
    name = os.path.basename(path)
    m = re.match(r"idR-(\d{6})-([ugriz])(\d)-(\d{4})", name)
    run, band, cc, fld = int(m.group(1)), m.group(2), int(m.group(3)), int(m.group(4))
    hdr, d = read_idr(path)
    img, rawdata, bad = calibrate(d)
    noise = 1.4826 * np.median(np.abs(img[~bad] - np.median(img[~bad])))
    sm = ndi.gaussian_filter(img, 1.5)
    nsm = 1.4826 * np.median(np.abs(sm - np.median(sm)))
    mx = ndi.maximum_filter(sm, 7)
    pk = (sm == mx) & (sm > 5 * nsm)
    ys, xs = np.nonzero(pk)
    strong = sm[ys, xs] > 10 * nsm
    allpk = np.c_[xs, ys]
    bigsat = ndi.binary_dilation(rawdata > SAT_RAW, iterations=25)
    badd = ndi.binary_dilation(bad, iterations=12)
    out, R = [], 15
    for x, y in allpk[strong]:
        if x < 25 or y < 25 or x >= NCOL - 25 or y >= NROW - 25 or bigsat[y, x] or badd[y, x]:
            continue
        dd = np.hypot(allpk[:, 0] - x, allpk[:, 1] - y)
        if np.sum(dd < 20) > 1:
            continue
        st = img[y - R:y + R + 1, x - R:x + R + 1]
        res = adaptive_moments(st, R, R)
        if res is None:
            continue
        xc, yc, C = res
        flux = st.sum()
        snr = flux / (noise * np.sqrt(np.pi * 4 * max(np.sqrt(np.linalg.det(C)), 1)))
        e, pa = shape(C)
        out.append(dict(run=run, field=fld, camcol=cc, band=band, x=x - R + xc, y=y - R + yc, flux=flux, snr=snr,
                        cxx=C[0, 0], cyy=C[1, 1], cxy=C[0, 1], e=e, pa=pa,
                        fwhm_along=2.3548 * np.sqrt(C[1, 1]) * PIX, fwhm_across=2.3548 * np.sqrt(C[0, 0]) * PIX,
                        peak_raw=float(rawdata[y - 3:y + 4, x - 3:x + 4].max())))
    fr = dict(run=run, field=fld, camcol=cc, band=band, tai=float(hdr["TAI"]), ra_bore=float(hdr["RA"]), dec_bore=float(hdr["DEC"]),
              alt=float(hdr["ALT"]), az=float(hdr["AZ"]), c_obs=float(hdr["C_OBS"]), taihms=hdr.get("TAIHMS", ""),
              strip=hdr.get("STRIP") or "", exptime=float(hdr.get("EXPTIME") or 2048 * float(hdr["C_OBS"]) / 1e6), noise=noise, nsrc=len(out))
    return fr, out


if __name__ == "__main__":
    files = sorted(glob.glob(f"{RAW}/idR/idR-*.fit.Z"))
    with Pool(12) as p:
        res = p.map(measure_frame, files, chunksize=1)
    frames = [r[0] for r in res]
    stars = [s for r in res for s in r[1]]
    with open(f"{DER}/frames.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(frames[0])); w.writeheader(); w.writerows(frames)
    with open(f"{DER}/stars.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(stars[0])); w.writeheader(); w.writerows(stars)
    print(len(frames), "frames", len(stars), "sources")
