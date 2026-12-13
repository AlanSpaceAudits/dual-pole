"""Screenshots of the magnetic field globe page for the paper, in headless chromium at 1920 wide (DevTools protocol).
Each shot is clipped to the page content (the map stage or the check-panel scatter): no browser chrome, no address bar.
Writes figs/mag_*.png. Run by hand when the page changes; build.sh does not run it."""
import base64, json, os, socket, subprocess, tempfile, time, urllib.request
import websocket
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(os.path.dirname(HERE), "magnetic_globe", "Magnetic_Field_Globe.html")
OUT = os.path.join(HERE, "figs")


def free_port():
    s = socket.socket(); s.bind(("localhost", 0)); p = s.getsockname()[1]; s.close(); return p


port = free_port(); prof = tempfile.mkdtemp()
proc = subprocess.Popen(["nice", "-n", "19", "chromium", "--headless=new", f"--remote-debugging-port={port}", f"--user-data-dir={prof}",
                         "--window-size=1920,1080", "--hide-scrollbars", "--disable-gpu", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                         "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(100):
    try:
        tabs = json.load(urllib.request.urlopen(f"http://localhost:{port}/json")); break
    except Exception:
        time.sleep(0.2)
ws = websocket.create_connection(next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"], timeout=120)
mid = 0


def cdp(method, **params):
    global mid
    mid += 1; ws.send(json.dumps(dict(id=mid, method=method, params=params)))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid:
            return r.get("result", {})


def js(expr):
    return cdp("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True).get("result", {}).get("value")


cdp("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
cdp("Page.enable"); cdp("Page.navigate", url="file://" + PAGE); time.sleep(4)


def click(g, v):
    js(f"document.querySelector('button[data-g={g}][data-v={v}]').click()"); time.sleep(1.5)


def rect(sel):
    return js(f"(()=>{{const r=document.querySelector('{sel}').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height]}})()")


def shot(name, sel):
    x, y, w, h = rect(sel)
    d = cdp("Page.captureScreenshot", format="png", captureBeyondViewport=True, clip=dict(x=x, y=y, width=w, height=h, scale=1))
    open(os.path.join(OUT, f"mag_{name}.png"), "wb").write(base64.b64decode(d["data"])); print(name, round(w), round(h))


click("mode", "globe"); click("field", "full")
for v, name in (("def", "globe_default"), ("north", "globe_north"), ("south", "globe_south"), ("pac", "globe_pacific")):
    click("view", v); shot(name, "#cv")
click("view", "def"); click("field", "dip"); shot("globe_dipole", "#cv")
click("field", "full"); click("mode", "sheet"); time.sleep(1); shot("sheet", "#cv")
click("mode", "globe")
js("document.querySelector('#check').scrollIntoView()"); time.sleep(1); shot("check_scatter", "svg.sc")
ws.close(); proc.terminate()
