"""Check js/sky_ground_core.js (run in Node, the same file the sim loads) against astropy and NASA's published eclipse tables.

Usage: python3 check_core.py      (needs node, numpy, astropy)
Writes check_core_results.json next to this script.
"""
import json, subprocess, warnings
from pathlib import Path
import numpy as np
import astropy.units as u
from astropy.coordinates import SkyCoord, TETE, get_sun
from astropy.time import Time
from astropy.utils import iers

warnings.filterwarnings("ignore")
iers.conf.auto_download = False
iers.conf.iers_degraded_accuracy = "ignore"
iers.conf.auto_max_age = None


def T(ms):   # UT1 taken equal to UTC, as in the sim
    t = Time(ms / 1000, format="unix", scale="utc"); t.delta_ut1_utc = 0.0; return t
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

JS = r"""
const S = require(process.argv[1] + "/js/sky_ground_core.js"), fs = require("fs");
global.window = {}; for (const f of ["data/sky.js", "data/eclipses.js"]) eval(fs.readFileSync(process.argv[1] + "/" + f, "utf8"));
const out = {stars: [], gast: [], sun: [], ecl: {}, concorde: {}};
const times = [Date.UTC(2026, 0, 1), Date.UTC(2026, 3, 1, 6), Date.UTC(2026, 6, 1, 12), Date.UTC(2026, 9, 1, 18), Date.UTC(2026, 11, 14, 3, 30)];
const nav = window.STARS.filter(s => window.NAV[s[0]]);
for (const ms of times) {
  out.gast.push([ms, S.gast(ms)]); const s = S.sun(ms); out.sun.push([ms, s.ra, s.dec]);
  for (const st of nav) { const [ra, de] = S.apparent(st, ms); out.stars.push([ms, st[0], ra, de]); }
}
const P = JSON.parse(fs.readFileSync(process.argv[1] + "/data/nasa_path_tables.json"));
for (const [k, E] of Object.entries(window.BESSEL)) {
  let dp = 0, dd = 0, n = 0;
  for (const [ut, la, lo, w, dur] of P[k]) {
    let t = ut + E.dT / 3600 - E.t0; if (t < -12) t += 24; if (t > 12) t -= 24;
    const p = S.axisPoint(E, t); if (!p) continue;
    dp = Math.max(dp, Math.hypot((p.lat - la) * 60, S.wrap180(p.lon - lo) * 60 * Math.cos(la * S.DEG)));
    const c = S.contacts(E, p.lat, p.lon, 0, t); dd = Math.max(dd, Math.abs((c[1] - c[0]) * 3600 - dur)); n++;
  }
  out.ecl[k] = {rows: n, max_position_diff_arcmin: +dp.toFixed(3), max_duration_diff_s: +dd.toFixed(2)};
}
const E = window.BESSEL["1973 Jun 30"], tr = S.track(E, 20);
const C2 = {lat: 20 + 35 / 60, lon: -(9 + 6 / 60), h: 16170, ms: Date.UTC(1973, 5, 30, 10, 53, 14)};
const C3 = {lat: 16 + 6 / 60, lon: 14 + 15 / 60, h: 17600, ms: Date.UTC(1973, 5, 30, 12, 7, 13)};
const hms = t => new Date(Date.UTC(1973, 5, 30) + (t + E.t0 - E.dT / 3600) * 3.6e6).toISOString().slice(11, 21);
const dt = (C3.ms - C2.ms) / 1000;
out.concorde.leg = {seconds: dt, sphere_km: +S.routeKm(false, C2, C3).toFixed(1), disc_km: +S.routeKm(true, C2, C3).toFixed(1)};
out.concorde.leg.sphere_m_s = +(out.concorde.leg.sphere_km * 1000 / dt).toFixed(1); out.concorde.leg.disc_m_s = +(out.concorde.leg.disc_km * 1000 / dt).toFixed(1);
out.concorde.edge_at_c2 = hms(S.contacts(E, C2.lat, C2.lon, C2.h, S.besT(E, C2.ms) + 0.01)[0]);
out.concorde.edge_at_c3 = hms(S.contacts(E, C3.lat, C3.lon, C3.h, S.besT(E, C3.ms) - 0.01)[1]);
let vs = 1e9, vd = 1e9; for (let i = 1; i < tr.length; i++) { vs = Math.min(vs, (tr[i].G - tr[i - 1].G) / 20 * 1000); vd = Math.min(vd, (tr[i].D - tr[i - 1].D) / 20 * 1000); }
out.concorde.slowest_shadow_m_s = {sphere: +vs.toFixed(1), disc: +vd.toFixed(1)};
out.concorde.minutes_in_umbra_at_568 = {};
for (const m of "ABCD") out.concorde.minutes_in_umbra_at_568[m] = +(S.timeInUmbra(E, tr, m, C2, C3, 568, C2.ms, Date.UTC(1973, 5, 30, 10, 30), Date.UTC(1973, 5, 30, 13, 0), 1).s / 60).toFixed(2);
const atar = S.contacts(E, 20 + 30 / 60 + 17.70 / 3600, -(13 + 2 / 60 + 48.71 / 3600), 0, S.besT(E, Date.UTC(1973, 5, 30, 10, 47)));
out.concorde.atar_contacts = [hms(atar[0]), hms(atar[1])];
out.bearing_deg = {};   // a GP 10 deg east on the equator, and from the North Pole to longitude 90 E: sphere and disc must agree in sense
for (const [k, v] of Object.entries({equator_10E: [0, 0, 0, 10], pole_to_90E: [90, 0, 80, 90], equator_10N: [0, 0, 10, 0]})) out.bearing_deg[k] = {sphere: +S.sphereBearing(...v).toFixed(2), disc: +S.discBearing(...v).toFixed(2)};
console.log(JSON.stringify(out));
"""
js = json.loads(subprocess.run(["node", "-e", JS, str(ROOT)], capture_output=True, text=True, check=True).stdout)

# ---- stars: astropy apparent place (TETE: true equator and equinox of date, with aberration), from the same Hipparcos rows
src = (ROOT / "data/sky.js").read_text()
stars = {s[0]: s for s in json.loads(src.split("window.STARS=")[1].split(";\n")[0])}
names = json.loads(src.split("window.NAV=")[1].split(";\n")[0])
rows = np.array(js["stars"])
seps = []
for ms in sorted(set(rows[:, 0])):
    t = T(ms)
    sub = rows[rows[:, 0] == ms]
    st = [stars[int(h)] for h in sub[:, 1]]
    c = SkyCoord(ra=[s[1] for s in st] * u.deg, dec=[s[2] for s in st] * u.deg, pm_ra_cosdec=[s[3] for s in st] * u.mas / u.yr,
                 pm_dec=[s[4] for s in st] * u.mas / u.yr, obstime=Time(1991.25, format="jyear", scale="tt"), frame="icrs")
    c = c.apply_space_motion(new_obstime=t)
    c = SkyCoord(ra=c.ra, dec=c.dec, frame="icrs")                     # direction only (no parallax, as in the sim)
    a = c.transform_to(TETE(obstime=t))
    j = SkyCoord(ra=sub[:, 2] * u.deg, dec=sub[:, 3] * u.deg, frame=TETE(obstime=t))   # the sim's numbers, read as true-of-date
    seps += list(zip(a.separation(j).arcsec, [names[str(int(h))] for h in sub[:, 1]], [Time(ms / 1000, format="unix").iso[:16]] * len(sub)))
worst = max(seps)
gast = [abs(((g - T(ms).sidereal_time("apparent", "greenwich").deg) + 180) % 360 - 180) * 240 for ms, g in js["gast"]]
sun = []
for ms, ra, de in js["sun"]:
    t = T(ms); s = get_sun(t).transform_to(TETE(obstime=t))
    sun.append(s.separation(SkyCoord(ra=ra * u.deg, dec=de * u.deg, frame=TETE(obstime=t))).deg)

res = {
    "stars": {"compared": len(seps), "dates_utc": sorted({s[2] for s in seps}), "max_diff_arcsec": round(worst[0], 2),
              "worst_star": worst[1], "median_diff_arcsec": round(float(np.median([s[0] for s in seps])), 2),
              "reference": "astropy TETE (IAU 2006/2000A precession-nutation, aberration, light deflection), proper motion from the same Hipparcos rows"},
    "gast_max_diff_s": round(max(gast), 3),
    "sun_max_diff_deg": round(max(sun), 4),
    "eclipses_vs_nasa_path_tables": js["ecl"],
    "concorde_1973": js["concorde"],
    "bearings": js["bearing_deg"],
}
(HERE / "check_core_results.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
