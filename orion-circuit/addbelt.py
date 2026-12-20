import json
for l in open("/home/alan/.claude/projects/-home-alan/83427690-39cc-4b44-b6b9-dbdb81138183.jsonl"):
    if "tileBelt" not in l: continue
    try: d=json.loads(l)
    except Exception: continue
    for c in (d.get("message") or {}).get("content") or []:
        if isinstance(c,dict) and c.get("type")=="tool_use":
            s=str(c.get("input",{}).get("command",""))
            if "def r(a,b)" in s and "tileBelt" in s:
                parts=s.split("<<'EOF'\n"); 
                for q in parts[1:]:
                    q=q[:q.index("\nEOF")]
                    if "tileBelt" in q: open("addbelt.py","w").write(q); print("saved",len(q))