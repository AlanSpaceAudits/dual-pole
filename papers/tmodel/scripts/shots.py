"""Figures and table values for the Sky Paths claims PDF, taken from the published sim (sky-paths/Sky_Paths_Sim.html).
Run with: uv run --with playwright python scripts/shots.py  (chromium at /usr/bin/chromium)."""
import json, pathlib
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent.parent
SIM = (HERE.parent.parent / "sky-paths" / "Sky_Paths_Sim.html").as_uri()
FIG = HERE / "figs"; out = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium"); pg = b.new_page(viewport={"width": 1800, "height": 1300}, device_scale_factor=2)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    def go(h):
        pg.goto(SIM + "#" + h); pg.reload(); pg.wait_for_timeout(700)
    go("tab=ce&lat=50"); pg.evaluate("selftest()"); out["selftest"] = pg.evaluate("document.body.dataset.selftest")
    for lat, tag in [(50, "n50"), (-35, "s35")]:
        go(f"tab=ce&lat={lat}"); pg.locator("#ceSec").screenshot(path=FIG / f"sim_ce_sec_{tag}.png"); pg.locator("#ceEast").screenshot(path=FIG / f"sim_ce_east_{tag}.png")
    for lat in [20, 17, 8, 2, 0, -6.2]:
        go(f"tab=sun&lat={lat}"); t = str(lat).replace("-", "m").replace(".", "p")
        for c in ("sunSide", "sunPolar", "sunStereo"): pg.locator("#" + c).screenshot(path=FIG / f"sim_{c}_{t}.png")
    out["eps"] = pg.evaluate("EPS")
    out["sun"] = pg.evaluate("""[27, 20, 17, 8, 2, 0, -6.2, 23.44].map(p => ({p, rows: PATHS.map(([d]) => { const c = -Math.tan(p * D) * Math.tan(d * D), H0 = Math.acos(Math.max(-1, Math.min(1, c))) / D;
        return {d, noon: 90 - Math.abs(p - d), dir: Math.abs(p - d) < 0.05 ? 'zenith' : p > d ? 'S' : 'N', rise: altaz(d, -H0, p).az, len: 2 * H0 / 15}; }),
        sep: Math.max(...[-180, -135, -90, -45, 0, 45, 90, 135].map(H => Math.max(Math.abs(sep(EPS, 0, p, H) - EPS), Math.abs(sep(0, -EPS, p, H) - EPS))))}))""")
    out["pairs"] = []
    for lat in (40, -30):
        for k in pg.evaluate("Object.keys(PAIRS)"):
            go(f"tab=pair&lat={lat}&pair={k}&date=2026-12-17")
            out["pairs"].append(pg.evaluate("""(() => { const {out, cat} = pairSeries(), U = out.filter(o => o.up), r = k => U.length ? [Math.min(...U.map(o => o[k])), Math.max(...U.map(o => o[k]))] : null;
              return {pair: st.pair, lat: st.pLat, cat, hours: U.length * 5 / 60, tru: r('tru'), ref: r('ref'), pano: r('pano')}; })()"""))
    go("tab=pair&lat=40&pair=Betelgeuse–Rigel&date=2026-12-17"); pg.locator("#pPlot").screenshot(path=FIG / "sim_pair_plot.png"); pg.locator("#pPano").screenshot(path=FIG / "sim_pair_pano.png")
    out["errors"] = errs; b.close()
(HERE / "data").mkdir(exist_ok=True); (HERE / "data" / "sims.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(out["selftest"], out["errors"])
