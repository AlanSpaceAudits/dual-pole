"""Adds the Claim and test panel to a page: the two script tags before </body> (rerunnable; an existing pair is replaced).
Usage: python3 add_claim_panel.py PAGE.html KEY [TABBAR_SELECTOR]"""
import re, sys
def tags(key, bar=""):
    b = f' data-tabbar="{bar}"' if bar else ""
    return f'<script src="../shared/claims_data.js"></script><script src="../shared/claim_panel.js" data-key="{key}"{b}></script>'
def add(page, key, bar=""):
    page = re.sub(r'<script src="\.\./shared/claims_data\.js"></script><script src="\.\./shared/claim_panel\.js"[^>]*></script>', "", page)
    i = page.rindex("</body>")
    return page[:i] + tags(key, bar) + page[i:]
if __name__ == "__main__":
    p = sys.argv[1]; s = open(p).read(); open(p, "w").write(add(s, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""))
