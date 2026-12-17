"""Screenshots and table values for the draft sections, taken from the two sims in this repository (headless Chromium).
Usage: shots.py  (writes figs/*.png and data/sims.json)"""
import json, pathlib
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent.parent; REPO = HERE.parent.parent
SF = (REPO / "star-finder/Star_Finder_2102D_Sim.html").as_uri(); PAC = (REPO / "doris-sim/Pacific_Distance_Measurements_Simulator.html").as_uri()
F = HERE / "figs"; OUT = {}
BOOK = "t=1975-06-01T23:24:00Z&lat=34.2083&lon=-57.6667&star=Vega&side=N&grid=light"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium")
    pg = b.new_page(viewport={"width": 1700, "height": 1050}, device_scale_factor=2)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    # ---------- star finder
    def sf(h, wait=1800):
        pg.goto(SF + "#" + h); pg.reload(); pg.wait_for_timeout(wait)
    sf(BOOK + "&tmode=both"); pg.locator("#b").screenshot(path=F / "sf_base_both.png"); OUT["sf_calc_vega"] = pg.inner_text("#calc")
    sf(BOOK + "&tmode=sphere&scan=1"); pg.locator("#b").screenshot(path=F / "sf_base_scan.png")
    sf(BOOK + "&tmode=sphere&u=0"); pg.locator("#v").screenshot(path=F / "sf_3d_sphere.png")
    sf(BOOK + "&tmode=sphere&u=1", 2500); pg.locator("#v").screenshot(path=F / "sf_3d_flat.png")
    sf(BOOK + "&tab=how"); OUT["sf_how"] = pg.inner_text("#tab-how")
    sf("t=2026-12-16T03:00:00Z&tab=flat"); OUT["sf_flat"] = pg.inner_text("#tab-flat")
    sf("t=2026-12-16T03:00:00Z&lat=35&lon=-95&tab=c33"); OUT["sf_c33"] = pg.inner_text("#tab-c33")
    sf("t=2026-12-17T05:24:52Z&lat=35&lon=-95&star=Capella"); OUT["sf_calc_capella"] = pg.inner_text("#calc"); pg.locator("#calc").screenshot(path=F / "sf_reading_capella.png")
    # ---------- Pacific sim
    def pac(h, wait=3000):
        pg.goto(PAC + "#" + h); pg.reload(); pg.wait_for_timeout(wait)
    def proj(p_):
        pg.click(f'#projbtns button[data-p="{p_}"]'); pg.wait_for_timeout(2600)
    pac("tab=mapm"); proj("presenter"); pg.check("#l_focus"); pg.wait_for_timeout(2500); pg.locator("#map").screenshot(path=F / "pac_presenter_map.png"); OUT["pac_mapm"] = pg.inner_text("#dspanel") if pg.locator("#dspanel").count() else ""
    def flight(cs, day, name, centre):
        pac("tab=flown")
        row = pg.locator("#dstable tr.row").filter(has_text=cs[0]).filter(has_text=cs[1]).filter(has_text=day).first; row.click(); pg.wait_for_timeout(1500)
        OUT["fl_" + name] = pg.inner_text("#dsdetail")
        for p_ in ("globe", "presenter"):
            proj(p_)
            if p_ == "globe": pg.evaluate(f"() => {{ SIM.view.lam0 = {centre[1]}; SIM.view.phi0 = {centre[0]}; SIM.view.zoom.globe = 1; SIM.drawNow(); }}"); pg.wait_for_timeout(400)
            pg.locator("#map").screenshot(path=F / f"pac_fl_{name}_{p_}.png")
    flight(("ANZ24", "AKL-YVR"), "2026-11-29", "anz24", (2, -160))
    flight(("UAL916", "AKL-SFO"), "2026-11-30", "ual916", (2, -160))
    flight(("ANZ2", "AKL-JFK"), "2026-11-30", "anz2", (8, -140))
    flight(("QFA3", "AKL-JFK"), "2026-11-30", "qfa3a", (8, -140)); flight(("QFA3", "AKL-JFK"), "2026-12-02", "qfa3b", (8, -140))
    # DORIS chain B crossing the zone: BETB -> FUUC, on the globe and the presenter's sheet
    pac("tab=doris")
    pg.evaluate("() => { SIM.pause(); const P = window.DORIS.passes.find(p => p.code === 'BETB' && p.start < 18500); SIM.setTime(P.tca + 120); SIM.drawNow(); }")
    for p_ in ("globe", "presenter"):
        proj(p_)
        if p_ == "globe": pg.evaluate("() => { SIM.view.lam0 = -175; SIM.view.phi0 = 0; SIM.view.zoom.globe = 1; SIM.drawNow(); }"); pg.wait_for_timeout(400)
        pg.locator("#map").screenshot(path=F / f"pac_doris_{p_}.png")
    OUT["errors"] = errs; b.close()
(HERE / "data/sims.json").write_text(json.dumps(OUT, indent=1, ensure_ascii=False)); print("errors:", errs)
