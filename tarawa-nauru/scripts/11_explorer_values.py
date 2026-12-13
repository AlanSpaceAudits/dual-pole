"""Reads the KIRI-NAUR baselines that the Pacific Pair Evidence Explorer computes in the browser (app.js: sdBaseline, oneSat,
projOf, maxDr) by running its own code in headless chromium. Writes data/explorer_values.json (lengths in m, angles in deg,
epoch k = 5-min index of 1 November 2026, GPS time)."""
import json, os, re, subprocess, tempfile
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(os.path.dirname(H), "pair_explorer", "Pacific_Pair_Evidence_Explorer.html")
PROBE = r'''
try { const A="KIRI",B="NAUR",o={};
 const sd=G.spp[A].map((e,i)=>sdBaseline(A,B,i)).filter(x=>x).map(x=>x.len).sort((a,b)=>a-b); o.sd_n=sd.length; o.sd_median=sd[sd.length>>1];
 const b9=sdBaseline(A,B,108); o.sd_0900={k:108,n:b9.n,len:b9.len};
 for (const [s1,s2] of [["G28",null],["G10",null],["G28","G10"]]) { const r=oneSat(A,B,s1,s2); o["one_"+s1+(s2?"_"+s2:"")]={n:r.n,len:r.len,sig:r.sig}; }
 const r=commonView(A,B,88).rows.find(q=>q.sv==="G28"), p=projOf(r,A,B); o.proj_G28={k:88,th:p.th,proj:p.proj,dr:r.dr,el:p.el,blen:p.blen};
 const m=maxDr(A,B); o.max_dr={sv:m.r.sv,k:m.k,dr:m.r.dr,th:m.p.th,el:m.p.el};
 document.title="RES"+JSON.stringify(o);
} catch(e){document.title="ERR"+e;}
'''
h = open(EXP).read().replace("init(); selftest();", "init(); selftest();" + PROBE, 1)
with tempfile.TemporaryDirectory() as td:
    f = os.path.join(td, "probe.html"); open(f, "w").write(h)
    out = subprocess.run(["chromium", "--headless", "--disable-gpu", "--no-sandbox", "--virtual-time-budget=20000", "--dump-dom", f],
                         capture_output=True, text=True, timeout=300).stdout
t = re.search(r"<title>RES(.*?)</title>", out)
assert t, re.search(r"<title>(.*?)</title>", out)
v = json.loads(t.group(1).replace("&quot;", '"'))
json.dump(v, open(os.path.join(H, "data/explorer_values.json"), "w"), indent=1)
print(v)
