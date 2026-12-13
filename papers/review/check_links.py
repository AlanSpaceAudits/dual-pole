"""Fails (exit 1) if a link to the repository points at a page or an anchor that does not exist.
Checks every \\pg{path#anchor}{...} and \\gh{path}{...} in the main .tex and sections/*.tex against a local copy of the repository
(DUALPOLE_REPO, default: two folders up, which is the repository root when this file sits in papers/<paper>/).
An anchor must be an id="..." in the target HTML. Hash parameters (#pair=...) are handled by the page script and are checked
against the page's list of accepted keys (data-hash-keys or the text 'pair=')."""
import glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("DUALPOLE_REPO", os.path.dirname(os.path.dirname(HERE)))
_ids = {}


def ids(path):
    if path not in _ids:
        t = open(path, errors="ignore").read()
        _ids[path] = (set(re.findall(r'\bid\s*=\s*["\']([^"\']+)["\']', t)), t)
    return _ids[path]


def hash_route(text, frag):
    """A page script that reads #<prefix>-<CODE> (for example the pair explorer's /^station-(...)$/ route) and knows the code."""
    prefix, _, code = frag.partition("-")
    if not code:
        return False
    if re.search(r"\^" + re.escape(prefix) + r"-\(", text) and f'"{code}"' in text:
        return True
    # pages that route with main.startsWith("<prefix>-") and look the id up in their data
    return f'startsWith("{prefix}-")' in text and (frag in text or all(c in text for c in code.split("-")))


bad, n = [], 0
files = sorted(glob.glob(os.path.join(HERE, "*.tex"))) + sorted(glob.glob(os.path.join(HERE, "sections", "*.tex")))
for f in files:
    t = open(f).read()
    for m in re.finditer(r"\\(pg|gh)\{([^{}]*)\}", t):
        kind, target = m.group(1), m.group(2).replace(r"\#", "#")
        n += 1
        path, _, frag = target.partition("#")
        full = os.path.join(REPO, path)
        if not os.path.exists(full):
            bad.append(f"{os.path.basename(f)}: missing {path}"); continue
        if frag and kind == "pg":
            have, text = ids(full)
            if "=" in frag:
                key = frag.split("=")[0]
                if f"{key}=" not in text:
                    bad.append(f"{os.path.basename(f)}: {path} does not read #{key}=")
            elif frag not in have and not hash_route(text, frag):
                bad.append(f"{os.path.basename(f)}: no id '{frag}' in {path}")
print(f"repository links checked: {n}; problems: {len(bad)}")
for b in sorted(set(bad)):
    print("  " + b)
sys.exit(1 if bad else 0)
