"""Builds ../Pacific_Pair_Evidence_Explorer.html: one self-contained file (data inlined as JSON, no network)."""
import json, os, re
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "..", "data")
DOS = "DOSSIER"
pg = json.load(open(f"{DOS}/doris_sim/data/presenter_grid.json"))
r1 = lambda A: [[round(v, 1) for v in row] for row in A]
pgrid = dict(x=r1(pg["x_km"]), y=r1(pg["y_km"]), x0s=[round(v, 1) for v in pg["x0s_km"]], y0s=[round(v, 1) for v in pg["y0s_km"]])
data = dict(gnss=open(f"{D}/gnss.json").read(), ev=open(f"{D}/evidence.json").read(), land=open(f"{D}/land.json").read(),
            pgrid=json.dumps(pgrid, separators=(",", ":")), doris=open(f"{D}/doris.json").read(), rinex=open(f"{D}/rinex.json").read(), dk=open(f"{D}/dopplerkit.json").read(), feat=open(f"{D}/featured.json").read(), passes=open(f"{D}/passes.json").read(), dopbase=open(f"{D}/dopbase.json").read(), rc=open(f"{D}/rangechange.json").read())
blocks = "".join(f'<script type="application/json" id="d-{k}">{v.replace("</", "<\\/")}</script>\n' for k, v in data.items())
html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pacific Pair Evidence Explorer</title><style>{open(f"{H}/style.css").read()}</style></head>
<body><div id="app">
<header id="top"><h1>Pacific pair evidence</h1>
<div class="pick"><label for="pa">Place A</label><input id="pa" list="places" autocomplete="off"></div>
<button id="swap" title="Swap">↔</button>
<div class="pick"><label for="pb">Place B</label><input id="pb" list="places" autocomplete="off"></div>
<datalist id="places"></datalist><select id="presets"></select>
<button id="exbtn">How the timing works</button><nav id="maps"></nav></header>
<aside id="left"><div class="grip" id="lgrip" tabindex="0" role="separator" aria-orientation="vertical" title="Drag to resize · double-click: wide/default · arrow keys"></div><h2>Evidence</h2><div id="cards"></div></aside>
<main id="mapwrap"><canvas id="map"></canvas><div id="tip"></div><div id="maplegend"></div>
<div id="mapcap"></div><button id="doptog">Doppler</button><div id="dopview" style="display:none"></div><div id="wftip"></div>
<div id="credit">Land: Made with Natural Earth</div></main>
<aside id="right"><div class="grip" id="rgrip" tabindex="0" role="separator" aria-orientation="vertical" title="Drag to resize · double-click: wide/default · arrow keys"></div><button id="widebtn" title="Right column wider / narrower">⇔ wider / narrower</button><p id="headline"></p><div id="shared" class="box"></div><div id="deriv" class="box" style="display:none"></div><div id="tiles"></div><div id="live"></div>
<details id="rawd"><summary>Raw data</summary><div id="raw"></div></details>
<details id="howd"><summary>How it's worked</summary><div id="how"></div></details>
<div id="selftest"></div></aside>
<footer id="time"><button id="play">▶</button><span id="speeds"></span><input type="range" id="scrub" min="0" max="86399" step="1"><span id="clock"></span><label id="labbox" style="font-size:15px;white-space:nowrap"><input type="checkbox" id="lab" checked> Range labels</label></footer>
</div>
<div id="bigview" style="display:none"><div class="bigin"><button class="bigclose">✕ Close (Esc)</button><div id="bigbody"></div></div></div>
{blocks}<script>{open(f"{H}/app.js").read()}</script></body></html>"""
out = os.path.join(H, "..", "Pacific_Pair_Evidence_Explorer.html")
open(out, "w").write(html)
print(round(os.path.getsize(out) / 1e6, 2), "MB")
