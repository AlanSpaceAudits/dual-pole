#!/usr/bin/env python3
"""LaTeX to HTML for the dual-pole review papers.

Usage:
  tex2html.py SRC_DIR MAIN.tex OUT.html FIG_BASE [--katex KATEX_BASE]

SRC_DIR   paper directory (MAIN.tex, sections/, figs/)
FIG_BASE  path of the figures folder relative to OUT.html (e.g. review/figs)
KATEX_BASE path of the vendored KaTeX folder relative to OUT.html (default: katex)

The paper's own macros are expanded here into LaTeX that pandoc reads, plus placeholder tokens that are
replaced by HTML after pandoc runs. Math is rendered to HTML at build time with the vendored KaTeX (node).
"""
import html, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
E = html.escape


# ------------------------------------------------------------------ small parsing helpers
def skip_ws(s, i, newlines=True):
    while i < len(s) and s[i] in " \t" + ("\n" if newlines else ""):
        i += 1
    return i


def brace(s, i):
    d = 0
    j = i
    while j < len(s):
        ch = s[j]
        if ch == "\\":
            j += 2
            continue
        if ch == "{":
            d += 1
        elif ch == "}":
            d -= 1
            if d == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ValueError("unbalanced brace at: " + s[i:i + 80])


def bracket(s, i):
    d, b = 0, 0
    j = i
    while j < len(s):
        ch = s[j]
        if ch == "\\":
            j += 2
            continue
        if ch == "{":
            b += 1
        elif ch == "}":
            b -= 1
        elif ch == "[" and b == 0:
            d += 1
        elif ch == "]" and b == 0:
            d -= 1
            if d == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ValueError("unbalanced bracket at: " + s[i:i + 80])


def args(s, i, spec):
    """spec: string of 'm' (mandatory {..}) and 'o' (optional [..]); returns (list, index)."""
    out = []
    for k in spec:
        j = skip_ws(s, i)
        if k == "o":
            if j < len(s) and s[j] == "[":
                a, i = bracket(s, j)
                out.append(a)
            else:
                out.append(None)
        else:
            if j < len(s) and s[j] == "{":
                a, i = brace(s, j)
            elif j < len(s) and s[j] == "\\":  # single control word as argument
                m = re.match(r"\\([A-Za-z@]+|.)", s[j:])
                a, i = m.group(0), j + len(m.group(0))
            else:
                a, i = s[j], j + 1
            out.append(a)
    return out, i


def strip_comments(t):
    out = []
    for line in t.split("\n"):
        m = re.search(r"(?<!\\)%", line)
        if m:
            line = line[:m.start()]
            out.append(line + "\x00")  # comment ate the newline
        else:
            out.append(line + "\n")
    s = "".join(out)
    s = re.sub(r"\x00[ \t]*", "", s)
    return s


def mix(hexcol, pct):
    """xcolor 'col!pct' = pct % of col with white."""
    r, g, b = (int(hexcol[k:k + 2], 16) for k in (0, 2, 4))
    f = pct / 100.0
    return "%02X%02X%02X" % tuple(round(255 - (255 - v) * f) for v in (r, g, b))


# ------------------------------------------------------------------ numbers and units (siunitx subset)
UNIT = [(r"\arcsecond", "″"), (r"\arcminute", "′"), (r"\degree", "°"), (r"\per", "/"), (r"\second", "s"), (r"\metre", "m"),
        (r"\kilo", "k"), (r"\nT", "nT"), (r"\percent", "%"), ("^2", "²"), ("^3", "³"), ("^{2}", "²"), ("^{3}", "³"), ("~", " ")]


def unit(u):
    u = u.strip()
    for a, b in UNIT:
        u = u.replace(a, b)
    return u.replace("{", "").replace("}", "").strip()


def fmt_num(x, mode):
    """Integer part grouped with commas from 4 digits (group-minimum-digits=4); e-notation as a power of ten."""
    x = x.strip().replace(" ", "")
    m = re.fullmatch(r"([+-]?)(\d*)(\.\d+)?(?:[eE]([+-]?\d+))?", x)
    if not m:
        return x.replace(r"\pm", " ± " if mode != "math" else r"\pm ")
    sg, ip, dp, ex = m.groups()
    if len(ip) >= 4:
        ip = f"{int(ip):,}"
    body = ip + (dp or "")
    if mode == "math":
        body = body.replace(",", "{,}")
        s = ("-" if sg == "-" else "+" if sg == "+" else "") + body
        if ex:
            s += r"\times 10^{%d}" % int(ex)
        return s
    s = ("−" if sg == "-" else "+" if sg == "+" else "") + body
    if ex:
        e = int(ex)
        s += " × 10" + (r"\textsuperscript{%s}" % (("−" if e < 0 else "") + str(abs(e))) if mode == "text" else "^{%d}" % e)
    return s


def fmt_qty(n, u, mode):
    us = unit(u)
    num = fmt_num(n, "mtext" if mode != "text" else "text")
    sep = "" if us[:1] in "″′°%" else ("\u00a0" if mode == "text" else " ")
    s = num + sep + us
    return r"\text{%s}" % s if mode == "math" else s


def fmt_ang(a, mode):
    parts = a.split(";")
    marks = ["°", "′", "″"]
    s = "".join(fmt_num(p, "mtext" if mode != "text" else "text") + marks[k] for k, p in enumerate(parts) if p.strip())
    if mode == "math":
        return r"\text{%s}" % s
    return s


# ------------------------------------------------------------------ the converter
class Conv:
    def __init__(self, src, main, figbase):
        self.src, self.figbase = src, figbase.rstrip("/")
        pre, body = self.load(main)
        self.pre = pre
        self.colors = {"white": "FFFFFF", "black": "000000"}
        for n, h in re.findall(r"\\definecolor\{(\w+)\}\{HTML\}\{([0-9A-Fa-f]{6})\}", pre):
            self.colors[n] = h.upper()
        self.boxes = {}
        for m in re.finditer(r"\\newtcolorbox\{(\w+)\}(\[1\])?\{rbox,colback=([^,]+),colframe=([^,]+),title=", pre):
            t, _ = brace(pre, m.end())
            self.boxes[m.group(1)] = dict(arg=bool(m.group(2)), back=m.group(3), frame=m.group(4), title=t)
        self.badges = {n: (c, t) for n, c, t in re.findall(r"\\newcommand\{\\(\w+)\}\{\\badge\{(\w+)\}\{((?:[^{}]|\{\})*)\}\}", pre)}
        self.urls = dict(re.findall(r"\\newcommand\{\\(pagesurl|repourl)\}\{([^}]*)\}", pre))
        self.vids = {}
        for m in re.finditer(r"\\defvid", pre + body):
            (code, vid, title, date), _ = args(pre + body, m.end(), "mmmm")
            self.vids[code] = (vid, title, date)
        bd = os.path.join(src, "sections", "builddate.tex")
        self.builddate = re.search(r"\\builddate\}\{([^}]*)\}", open(bd).read()).group(1) if os.path.exists(bd) else ""
        self.body = body
        self.labels = {}

    def load(self, main):
        t = strip_comments(open(os.path.join(self.src, main)).read())

        def inc(m):
            p = os.path.join(self.src, m.group(1) + ("" if m.group(1).endswith(".tex") else ".tex"))
            return strip_comments(open(p).read())
        for _ in range(4):
            t = re.sub(r"\\input\{([^}]*)\}", inc, t)
        pre, rest = t.split(r"\begin{document}", 1)
        return pre, rest.split(r"\end{document}", 1)[0]

    # ---------------------------------------------------------- tokens
    def tok(self, h):
        self.toks.append(h)
        return "ZQX%dXQZ" % (len(self.toks) - 1)

    def block(self, h):
        return "\n\n" + self.tok(h) + "\n\n"

    def pclass(self, cls):
        return "\n\n" + self.tok(("P", cls)) + " "

    def col(self, spec):
        spec = spec.strip()
        if "!" in spec:
            n, p = spec.split("!")[:2]
            return mix(self.col(n), float(p))
        return self.colors.get(spec, "888888")

    def aid(self, label):
        return re.sub(r"[^A-Za-z0-9_-]", "-", label)

    # ---------------------------------------------------------- numbering
    def reset(self):
        self.toks = []
        self.n = dict(section=0, subsection=0, figure=0, table=0, equation=0)

    def setlabel(self, label, num):
        self.labels[label] = num

    def ref(self, label):
        return str(self.labels.get(label, "??"))

    # ---------------------------------------------------------- expansion
    def run(self):
        self.reset()
        self.ex(self.body, "text")  # first pass: label numbers
        self.reset()
        return self.ex(self.body, "text")

    def ex(self, s, mode):
        out = []
        i = 0
        L = len(s)
        while i < L:
            ch = s[i]
            if ch == "$" and mode in ("text", "mtext"):
                j = s.index("$", i + 1)
                while s[j - 1] == "\\":
                    j = s.index("$", j + 1)
                inner = self.ex(s[i + 1:j], "math")
                out.append("$" + inner + "$")
                i = j + 1
                continue
            if ch != "\\":
                if ch == "~" and mode == "math":
                    out.append(r"\ ")
                else:
                    out.append(ch)
                i += 1
                continue
            m = re.match(r"\\([A-Za-z@]+\*?|.)", s[i:])
            name = m.group(1)
            j = i + len(m.group(0))
            if name in ("(", "[") and mode in ("text", "mtext"):
                close = "\\)" if name == "(" else "\\]"
                k = s.index(close, j)
                inner = self.ex(s[j:k], "math")
                out.append("$" + inner + "$" if name == "(" else "\n\n\\[" + inner + "\\]\n\n")
                i = k + 2
                continue
            if name == "begin":
                (env,), j = args(s, j, "m")
                end, endpos = self.find_end(s, j, env)
                out.append(self.env(env, s[j:end], mode))
                i = endpos
                continue
            h = getattr(self, ("m_" if mode == "math" else "t_") + name.replace("*", "_s").replace("@", "_"), None)
            if h is None and mode == "mtext":
                h = getattr(self, "t_" + name.replace("*", "_s"), None) if name in self.MTEXT_OK else None
            if h is not None:
                r, i = h(s, j, mode)
                out.append(r)
                continue
            if name == "\\" and mode != "math":
                k = skip_ws(s, j, False)
                if k < L and s[k] == "[":
                    _, k = bracket(s, k)
                    j = k
                out.append("\\\\")
                i = j
                continue
            if mode == "text" and name in self.DROP0:
                i = j
                continue
            if mode == "text" and name in self.DROP1:
                k = skip_ws(s, j)
                if s[k:k + 1] == "*":
                    k += 1
                _, i = args(s, k, "m" * self.DROP1[name])
                continue
            if name in self.BADGE_NAMES and name in self.badges:
                c, t = self.badges[name]
                t = self.ex(t, "mtext").replace(r"\HO{}", "H₀").replace(r"\HI{}", "H₁")
                out.append(self.tok(f'<span class="badge" style="background:#{self.col(c)}">{E(t)}</span>'))
                i = j
                continue
            out.append(m.group(0))
            i = j
        return "".join(out)

    MTEXT_OK = {"qty", "num", "ang", "qtyrange", "me", "sh", "mo", "cmpc", "HO", "HI", "textbf", "emph"}
    BADGE_NAMES = {"FALSE", "TRUE", "OPEN", "FTF", "HZF"}
    DROP0 = {"noindent", "centering", "smallskip", "medskip", "bigskip", "clearpage", "newpage", "hfill", "small", "footnotesize",
             "scriptsize", "normalsize", "large", "Large", "LARGE", "huge", "sffamily", "bfseries", "ttfamily", "RaggedRight",
             "raggedright", "justifying", "selectfont", "vfill", "begingroup", "endgroup", "allowbreak", "nobreak", "protect",
             "relax", "upshape", "itshape", "normalfont", "nopagebreak", "pagebreak", "ignorespaces"}
    DROP1 = {"vspace": 1, "addvspace": 1, "thispagestyle": 1, "pagestyle": 1, "setlength": 2, "fontsize": 2, "addcontentsline": 3,
             "needspace": 1, "renewcommand": 2, "captionsetup": 1, "phantomsection": 0}

    def find_end(self, s, j, env):
        d = 1
        pat = re.compile(r"\\(begin|end)\{" + re.escape(env) + r"\}")
        for m in pat.finditer(s, j):
            d += 1 if m.group(1) == "begin" else -1
            if d == 0:
                return m.start(), m.end()
        raise ValueError("no \\end{%s}" % env)

    # ---------------------------------------------------------- environments
    def env(self, env, body, mode):
        if mode == "math":
            return "\\begin{%s}%s\\end{%s}" % (env, self.ex(body, "math"), env)
        if env in ("equation", "equation*"):
            return self.equation(body, env == "equation")
        if env in ("align", "align*"):
            return self.align(body, env == "align")
        if env in self.boxes:
            b = self.boxes[env]
            title, back, frame = b["title"], b["back"], b["frame"]
            if b["arg"]:
                (a,), k = args(body, 0, "m")
                body = body[k:]
                title, back, frame = (x.replace("#1", a) for x in (title, back, frame))
            return self.box(env, title, back, frame, body)
        if env == "tcolorbox":
            opts = None
            k = skip_ws(body, 0)
            if body[k:k + 1] == "[":
                opts, k = bracket(body, k)
                body = body[k:]
            o = opts or ""
            t = re.search(r"title=\{([^}]*)\}", o)
            back = (re.search(r"colback=([\w!]+)", o) or [None, "white"])[1]
            frame = (re.search(r"colframe=([\w!]+)", o) or [None, "claimframe"])[1]
            west = re.search(r"borderline west=\{[^}]*\}\{[^}]*\}\{([\w!]+)\}", o)
            if west:
                return (self.block(f'<div class="tcb west" style="border-left-color:#{self.col(west.group(1))};background:#{self.col(back)}">')
                        + self.ex(body, "text") + self.block("</div>"))
            return self.box("tcb", t.group(1) if t else "", back, frame, body)
        if env == "titlepage":
            return self.titlepage(body)
        if env == "minipage":
            (pos, w), k = args(body, 0, "om")
            body = body[k:]
            pct = self.width(w)
            st = f' style="width:calc({pct:.0f}% - .6em)"' if pct else ""
            return self.block(f'<div class="mp"{st}>') + self.ex(body, "text") + self.block("</div>")
        if env == "tbl":
            (cap, lab), k = args(body, 0, "mm")
            self.n["table"] += 1
            n = self.n["table"]
            self.setlabel(lab, n)
            return (self.block(f'<div class="tbl" id="{self.aid(lab)}">') + self.pclass("tcap")
                    + self.tok('<span class="cl">Table %d.</span>' % n) + " " + self.ex(cap, "text") + "\n\n"
                    + self.ex(body[k:], "text") + self.block("</div>"))
        if env in ("tabularx", "tabular", "tabular*"):
            k = 0
            if env != "tabular":
                (_,), k = args(body, 0, "m")
            (spec,), k = args(body, k, "m")
            rows = self.ex(body[k:], "text")
            rows = re.sub(r"\\cmidrule(\([a-z]*\))?\{[^}]*\}", "", rows)
            rows = re.sub(r"\\addlinespace(\[[^]]*\])?", "", rows)
            rows = re.sub(r"\\(rowcolor|cellcolor)(\[[^]]*\])?\{[^}]*\}", "", rows)
            rows = re.sub(r"\\multicolumn\{(\d+)\}\{([^{}]*(?:\{[^}]*\}[^{}]*)*)\}",
                          lambda m: "\\multicolumn{%s}{%s}" % (m.group(1), self.colspec(m.group(2))[:1] or "l"), rows)
            rows = re.sub(r"\\arrayrulecolor\{[^}]*\}", "", rows)
            tab = "\n\n\\begin{tabular}{%s}%s\\end{tabular}\n\n" % (self.colspec(spec), rows)
            if "|" in spec:  # full-grid table (sub-claims): rules on every cell
                return self.block('<div class="gridtbl">') + tab + self.block("</div>")
            return tab
        if env == "where":
            return (self.block('<div class="where">') + self.pclass("wh") + r"\emph{where}" + "\n\n\\begin{itemize}"
                    + self.ex(body, "text") + "\\end{itemize}" + self.block("</div>"))
        if env in ("itemize", "enumerate"):
            k = skip_ws(body, 0)
            if body[k:k + 1] == "[":
                _, k = bracket(body, k)
                body = body[k:]
            return "\n\n\\begin{%s}%s\\end{%s}\n\n" % (env, self.ex(body, "text"), env)
        if env == "center":
            return self.block('<div class="center">') + self.ex(body, "text") + self.block("</div>")
        return "\\begin{%s}%s\\end{%s}" % (env, self.ex(body, "text"), env)

    def colspec(self, spec):
        out, i = [], 0
        while i < len(spec):
            c = spec[i]
            if c in "@!><":
                _, i = brace(spec, i + 1)
                continue
            if c == "*":
                (n, sub), i = args(spec, i + 1, "mm")
                out.append(self.colspec(sub) * int(n))
                continue
            if c in "pmbP":
                _, i = brace(spec, i + 1)
                out.append("r" if c == "P" else "l")
                continue
            if c in "lcr":
                out.append(c)
            elif c in "XL":
                out.append("l")
            elif c == "R":
                out.append("r")
            elif c == "C":
                out.append("c")
            i += 1
        return "".join(out)

    def width(self, w):
        if not w:
            return None
        m = re.fullmatch(r"\s*([\d.]*)\s*\\(linewidth|textwidth|columnwidth)\s*", w)
        if m:
            return 100 * float(m.group(1) or 1)
        return None

    def box(self, cls, title, back, frame, body):
        fr, bk = self.col(frame), self.col(back)
        t = self.ex(title, "text").replace(r"\HO{}", "H₀").replace(r"\HI{}", "H₁")
        head = self.pclass("boxtitle") + t + "\n\n" if title else ""
        return (self.block(f'<div class="box {cls}" style="border-color:#{fr};background:#{bk};--fr:#{fr}">') + head
                + self.ex(body, "text") + self.block("</div>"))

    def equation(self, body, numbered):
        labs = re.findall(r"\\label\{([^}]*)\}", body)
        body = re.sub(r"\\label\{[^}]*\}", "", body)
        tag, anchor = "", ""
        if numbered and not re.search(r"\\(notag|nonumber)\b", body):
            self.n["equation"] += 1
            tag = r"\tag{%d}" % self.n["equation"]
            for l in labs:
                self.setlabel(l, self.n["equation"])
            anchor = "".join(self.tok(f'<span class="anchor" id="{self.aid(l)}"></span>') for l in labs)
        body = re.sub(r"\\(notag|nonumber)\b", "", body)
        return "\n\n" + anchor + "\\[" + self.ex(body, "math").strip() + tag + "\\]\n\n"

    def align(self, body, numbered):
        rows = self.split_rows(body)
        outr, anchors = [], ""
        for r in rows:
            labs = re.findall(r"\\label\{([^}]*)\}", r)
            r = re.sub(r"\\label\{[^}]*\}", "", r)
            if numbered and not re.search(r"\\(notag|nonumber)\b", r):
                self.n["equation"] += 1
                for l in labs:
                    self.setlabel(l, self.n["equation"])
                    anchors += self.tok(f'<span class="anchor" id="{self.aid(l)}"></span>')
                r = r + r"\tag{%d}" % self.n["equation"]
            elif numbered:
                r = re.sub(r"\\(notag|nonumber)\b", "", r) + r"\notag"
            outr.append(self.ex(r, "math"))
        envn = "align" if numbered else "aligned"
        return "\n\n" + anchors + "\\[\\begin{%s}%s\\end{%s}\\]\n\n" % (envn, "\\\\".join(outr), envn)

    def split_rows(self, body):
        rows, d, cur, i = [], 0, [], 0
        while i < len(body):
            if body.startswith("\\\\", i) and d == 0:
                rows.append("".join(cur))
                cur = []
                i += 2
                continue
            c = body[i]
            if c == "\\":
                cur.append(body[i:i + 2])
                i += 2
                continue
            d += c == "{"
            d -= c == "}"
            cur.append(c)
            i += 1
        if "".join(cur).strip():
            rows.append("".join(cur))
        return rows

    def titlepage(self, body):
        def cls(c):
            return lambda m: self.pclass(c) + m.group(1).replace("\\\\[2pt]", "\\\\") + "\n\n"
        body = re.sub(r"\{\\sffamily\\bfseries\\fontsize\{[^}]*\}\{[^}]*\}\\selectfont(.*?)\\par\}", cls("tp-title"), body, flags=re.S)
        body = re.sub(r"\{\\sffamily\\Large(.*?)\\par\}", cls("tp-sub"), body, flags=re.S)
        body = re.sub(r"\{\\large(.*?)\\par\}", cls("tp-date"), body, flags=re.S)
        body = re.sub(r"\{\\small(.*?)\\par\}", cls("tp-org"), body, flags=re.S)
        return self.block('<div class="titlepage">') + self.ex(body, "text") + self.block("</div>")

    # ---------------------------------------------------------- text-mode commands (return (text, index))
    def t_par(self, s, j, mode):
        return "\n\n", j

    def t_newline(self, s, j, mode):
        return self.tok("<br>"), j

    def t_HO(self, s, j, mode):
        if s[j:j + 2] == "{}":
            j += 2
        return "H₀", j

    def t_gridsetup(self, s, j, mode):
        return "", j

    def t_gridend(self, s, j, mode):
        return "", j

    def t_HI(self, s, j, mode):
        if s[j:j + 2] == "{}":
            j += 2
        return "H₁", j

    m_HO = lambda self, s, j, mode: (r"\text{H}_0", j + (2 if s[j:j + 2] == "{}" else 0))
    m_HI = lambda self, s, j, mode: (r"\text{H}_1", j + (2 if s[j:j + 2] == "{}" else 0))

    def t_builddate(self, s, j, mode):
        if s[j:j + 2] == "{}":
            j += 2
        return self.builddate, j

    def t_tableofcontents(self, s, j, mode):
        return self.block("@@TOC@@"), j

    def t_resizebox(self, s, j, mode):
        (_, _, c), j = args(s, j, "mmm")
        return self.ex(c, mode), j

    def t_hspace(self, s, j, mode):
        k = skip_ws(s, j)
        if s[k:k + 1] == "*":
            k += 1
        _, j = args(s, k, "m")
        return " ", j

    def t_qty(self, s, j, mode):
        (n, u), j = args(s, j, "mm")
        return fmt_qty(n, u, mode), j

    def t_qtyrange(self, s, j, mode):
        (a, b, u), j = args(s, j, "mmm")
        us = unit(u)
        r = fmt_num(a, "text" if mode == "text" else "mtext") + " to " + fmt_num(b, "text" if mode == "text" else "mtext") + ("" if us[:1] in "″°" else " ") + us
        return (r"\text{%s}" % r if mode == "math" else r), j

    def t_num(self, s, j, mode):
        (n,), j = args(s, j, "m")
        return fmt_num(n, mode), j

    def t_ang(self, s, j, mode):
        (a,), j = args(s, j, "m")
        return fmt_ang(a, mode), j

    m_qty, m_qtyrange, m_num, m_ang = t_qty, t_qtyrange, t_num, t_ang

    def colmacro(cname, bold):
        def f(self, s, j, mode):
            (a,), j = args(s, j, "m")
            hx = self.col(cname)
            if mode == "text":
                inner = self.ex(a, "text")
                return self.tok(f'<span style="color:#{hx}"{" class=b" if bold else ""}>') + inner + self.tok("</span>"), j
            inner = self.ex(a, "mtext" if mode == "mtext" else "math")
            if mode == "math":
                return r"\textcolor{#%s}{%s}" % (hx, (r"\boldsymbol{%s}" % inner) if bold else inner), j
            return r"\textcolor{#%s}{%s}" % (hx, (r"\textbf{%s}" % inner) if bold else inner), j
        return f

    t_me = m_me = colmacro("meas", True)
    t_sh = m_sh = colmacro("sheetred", False)
    t_mo = m_mo = colmacro("coordblue", False)
    t_cmpc = m_cmpc = colmacro("hybgold", False)

    def m_text(self, s, j, mode):
        (a,), j = args(s, j, "m")
        return r"\text{%s}" % self.ex(a, "mtext"), j

    def m_label(self, s, j, mode):
        (a,), j = args(s, j, "m")
        return "", j

    def t_textcolor(self, s, j, mode):
        (c, a), j = args(s, j, "mm")
        if mode == "text":
            return self.tok(f'<span style="color:#{self.col(c)}">') + self.ex(a, "text") + self.tok("</span>"), j
        return r"\textcolor{#%s}{%s}" % (self.col(c), self.ex(a, mode)), j

    m_textcolor = t_textcolor

    def link(self, url, text_tex, mode="text"):
        url = url.replace(r"\#", "#").replace(r"\%", "%").replace(r"\&", "&").replace(r"\_", "_").replace(r"\string", "").replace("~", "%7E")
        return self.tok(f'<a href="{E(url, quote=True)}">') + self.ex(text_tex, "text") + self.tok("</a>")

    def t_href(self, s, j, mode):
        (u, t), j = args(s, j, "mm")
        u = u.replace(r"\pagesurl", self.urls.get("pagesurl", "")).replace(r"\repourl", self.urls.get("repourl", "")).replace(" ", "")
        return self.link(u, t), j

    def t_url(self, s, j, mode):
        (u,), j = args(s, j, "m")
        clean = u.replace(r"\#", "#").replace(r"\%", "%").replace(r"\&", "&").replace(r"\_", "_")
        return self.tok(f'<a class="url" href="{E(clean, quote=True)}">{E(clean)}</a>'), j

    def t_pg(self, s, j, mode):
        (p, t), j = args(s, j, "mm")
        return self.link(self.urls.get("pagesurl", "") + p.strip(), t), j

    def t_gh(self, s, j, mode):
        (p, t), j = args(s, j, "mm")
        return self.link(self.urls.get("repourl", "") + p.strip(), t), j

    def yt_url(self, vid, sec):
        return f"https://www.youtube.com/watch?v={vid}&t={sec.strip()}s"

    def t_yt(self, s, j, mode):
        (code, sec, lab), j = args(s, j, "mmm")
        vid = self.vids.get(code, (code,))[0]
        return self.link(self.yt_url(vid, sec), lab), j

    def t_ytx(self, s, j, mode):
        (vid, sec, lab), j = args(s, j, "mmm")
        return self.link(self.yt_url(vid, sec), lab), j

    def t_vtitle(self, s, j, mode):
        (c,), j = args(s, j, "m")
        return r"\emph{%s}" % self.vids[c][1], j

    def t_vdate(self, s, j, mode):
        (c,), j = args(s, j, "m")
        return self.vids[c][2], j

    def t_vsrc(self, s, j, mode):
        (c,), j = args(s, j, "m")
        return r"Video: \emph{%s} (%s)" % (self.vids[c][1], self.vids[c][2]), j

    def t_defvid(self, s, j, mode):
        _, j = args(s, j, "mmmm")
        return "", j

    def t_ref(self, s, j, mode):
        (l,), j = args(s, j, "m")
        return self.tok(f'<a class="ref" href="#{self.aid(l)}">') + self.ref(l) + self.tok("</a>"), j

    t_pageref = t_ref

    def t_hyperref(self, s, j, mode):
        (l, t), j = args(s, j, "om")
        return self.tok(f'<a href="#{self.aid(l)}">') + self.ex(t, "text") + self.tok("</a>"), j

    def t_label(self, s, j, mode):
        (l,), j = args(s, j, "m")
        return self.tok(f'<span class="anchor" id="{self.aid(l)}"></span>'), j

    def follow_label(self, s, j):
        k = skip_ws(s, j)
        if s.startswith(r"\label{", k):
            (l,), k = args(s, k + 6, "m")
            return l, k
        return None, j

    def sec(level):
        def f(self, s, j, mode):
            star = s[j:j + 1] == "*"
            if star:
                j += 1
            (opt, t), j = args(s, j, "om")
            lab, j = self.follow_label(s, j)
            if not star:
                if level == "section":
                    self.n["section"] += 1
                    self.n["subsection"] = 0
                    num = str(self.n["section"])
                else:
                    self.n["subsection"] += 1
                    num = "%d.%d" % (self.n["section"], self.n["subsection"])
                if lab:
                    self.setlabel(lab, num)
            cmd = "\\" + level + ("*" if star else "")
            return "\n\n%s{%s}%s\n\n" % (cmd, self.ex(t, "text"), ("\\label{%s}" % self.aid(lab)) if lab else ""), j
        return f

    t_section = sec("section")
    t_subsection = sec("subsection")
    t_subsubsection = sec("subsubsection")

    def img(self, path, style=""):
        p = path.strip()
        if p.startswith("figs/"):
            p = p[5:]
        return f'<img src="{E(self.figbase + "/" + p, quote=True)}" alt="" loading="lazy"{style}>'

    def t_includegraphics(self, s, j, mode):
        (opt, p), j = args(s, j, "om")
        st = ""
        if opt:
            m = re.search(r"width=([\d.]*)\\(linewidth|textwidth)", opt)
            if m:
                st = f' style="width:{100 * float(m.group(1) or 1):.0f}%"'
            m = re.search(r"width=([\d.]+)mm", opt)
            if m:
                st = f' style="width:{float(m.group(1)) * 3.78:.0f}px"'
        return self.tok(self.img(p, st)), j

    def caption(self, kind, cap, lab):
        self.n[kind] += 1
        n = self.n[kind]
        if lab:
            self.setlabel(lab, n)
        return self.pclass("figcap") + self.tok('<span class="cl">%s %d.</span>' % ("Figure" if kind == "figure" else "Table", n)) + " " + self.ex(cap, "text") + "\n\n"

    def t_captionof(self, s, j, mode):
        (kind, cap), j = args(s, j, "mm")
        lab, j = self.follow_label(s, j)
        anchor = self.tok(f'<span class="anchor" id="{self.aid(lab)}"></span>') if lab else ""
        return anchor + self.caption(kind, cap, lab), j

    def t_fig(self, s, j, mode):
        (f, w, cap, lab), j = args(s, j, "mmmm")
        pct = 100 * float(w)
        return (self.block(f'<figure id="{self.aid(lab)}">{self.img(f, f" style=\"width:{pct:.0f}%\"")}')
                + self.caption("figure", cap, lab) + self.block("</figure>")), j

    def t_triple(self, s, j, mode):
        (_, a, b, c, cap, lab), j = args(s, j, "ommmmm")
        imgs = "".join(self.img(x) for x in (a, b, c))
        return (self.block(f'<figure id="{self.aid(lab)}"><div class="row3">{imgs}</div>') + self.caption("figure", cap, lab)
                + self.block("</figure>")), j

    def t_spherepair(self, s, j, mode):
        (stem, cred, lab), j = args(s, j, "mmm")
        cap = ("Sky sphere from the same run: left, inside (observer at the centre, looking at the fitted pole); right, outside "
               "(the observer and the one fitted axis). Each pixel is placed at its direction on the sky by the fitted lens rule. "
               "Source: Star Trails app." + cred)
        m = re.search(r"\\newcommand\{\\spherepair\}.*?captionof\{figure\}\{(.*?)#2\}", self.pre, re.S)
        if m:
            cap = m.group(1) + cred
        imgs = self.img(f"sph_{stem}_inside.jpg") + self.img(f"sph_{stem}_outside.jpg")
        return (self.block(f'<figure id="{self.aid(lab)}"><div class="row2">{imgs}</div>') + self.caption("figure", cap, lab)
                + self.block("</figure>")), j

    def t_q(self, s, j, mode):
        (qt, sp, src), j = args(s, j, "mmm")
        return (self.block('<div class="q">') + self.pclass("qt") + self.ex(qt, "text") + "\n\n" + self.pclass("qsrc")
                + self.ex(sp, "text") + ". " + self.ex(src, "text") + self.block("</div>")), j

    def t_ahead(self, s, j, mode):
        (t,), j = args(s, j, "m")
        return self.pclass("ahead") + self.ex(t, "text") + "\n\n", j

    def t_bhead(self, s, j, mode):
        (t,), j = args(s, j, "m")
        return self.pclass("bhead") + self.ex(t, "text") + "\n\n", j

    def t_worked(self, s, j, mode):
        return "\n\n\\textbf{Worked example.} ", j

    def t_Hone(self, s, j, mode):
        (t,), j = args(s, j, "m")
        return self.pclass("hyp") + r"\textbf{H₁:} " + self.ex(t, "text") + "\n\n", j

    def t_Hzero(self, s, j, mode):
        (t,), j = args(s, j, "m")
        return self.pclass("hyp") + r"\textbf{H₀:} " + self.ex(t, "text") + "\n\n", j

    def t_Hconc(self, s, j, mode):
        return self.pclass("hconc") + r"\textbf{H₁ cannot be true.}" + "\n\n", j

    def t_boxkey(self, s, j, mode):
        br = self.tok("<br>")
        return (self.pclass("boxkey") + "Result boxes:" + br
                + r"$\mbx{\text{green}}$ coordinate-independent: from measurements alone." + br
                + r"$\hbx{\text{gold}}$ hybrid: measured data with one position, orbit or map input that is checked against the measurement." + br
                + r"$\cbx{\text{blue}}$ coordinate-dependent: from coordinates, an orbit or a map alone." + "\n\n"), j

    def t_minipage(self, s, j, mode):  # never reached; minipage is an environment
        return "", j

    # ---------------------------------------------------------- KaTeX macros for the result boxes
    def katex_macros(self):
        def fb(c, p):
            return r"\fcolorbox{##%s}{##%s}{$#1$}" % (self.col(c), mix(self.col(c), p))
        return {r"\mbx": fb("meas", 9), r"\hbx": fb("hybgold", 12), r"\cbx": fb("coordblue", 8),
                r"\cbxmc": fb("hybgold", 12) + r"\ \text{\scriptsize(measured $-$ computed)}",
                r"\arcsecond": "″", r"\nT": r"\text{nT}"}


# ------------------------------------------------------------------ math rendering with the vendored KaTeX
NODE = r"""
const fs = require('fs'); const katex = require(process.argv[2]);
const job = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const out = job.items.map(([t, d]) => { try { return [katex.renderToString(t, {displayMode: d, throwOnError: true, strict: false, macros: Object.assign({}, job.macros), trust: false}), null]; }
  catch (e) { return [katex.renderToString(t, {displayMode: d, throwOnError: false, strict: false, macros: Object.assign({}, job.macros)}), String(e.message)]; } });
fs.writeFileSync(process.argv[4], JSON.stringify(out));
"""


def render_math(items, macros, katex_js):
    with tempfile.TemporaryDirectory() as td:
        js, inp, outp = (os.path.join(td, n) for n in ("r.js", "in.json", "out.json"))
        open(js, "w").write(NODE)
        json.dump({"items": items, "macros": macros}, open(inp, "w"))
        subprocess.run(["node", js, katex_js, inp, outp], check=True)
        return json.load(open(outp))


CSS = """
:root{--ink:#1d2330;--mute:#5f6670;--link:#1F4E8C}
body{margin:0;background:#fafafa;color:var(--ink);font:16px/1.55 "STIX Two Text","Times New Roman",Georgia,serif}
main{max-width:860px;margin:0 auto;padding:1.5em 1.4em 4em;background:#fff;box-shadow:0 0 12px #0001}
h1,h2,h3,.boxtitle,.ahead,.bhead,.cl,.badge,.tp-title,.tp-sub,nav{font-family:"TeX Gyre Heros",Helvetica,Arial,sans-serif}
h1{font-size:1.5em;margin:1.8em 0 .5em;border-bottom:1px solid #ccd;padding-bottom:.2em} h2{font-size:1.2em;margin:1.4em 0 .4em}
.header-section-number{margin-right:.5em}
a{color:var(--link)} a.url{word-break:break-all}
.titlepage{text-align:center;padding:2em 0 2.5em;border-bottom:2px solid #ccd;margin-bottom:1.5em}
.titlepage img{max-width:160px} .tp-title{font-size:2em;font-weight:700;line-height:1.2;margin:.8em 0 .3em}
.tp-sub{font-size:1.25em;margin:.2em 0} .tp-date{font-size:1.1em} .tp-org{font-size:.9em;color:var(--mute)}
.titlepage .mp{margin:1em auto;text-align:justify;width:auto!important;max-width:100%}
.box{border:1.2px solid var(--fr);border-radius:3px;margin:1em 0;padding:0 .9em .5em;overflow-x:auto}
.box>.boxtitle{background:var(--fr);color:#fff;font-weight:700;margin:0 -.9em .6em;padding:.25em .9em}
.tcb.west{border-left:3px solid;padding:.3em .8em;margin:.6em 0}
.badge{display:inline-block;color:#fff;font-weight:700;font-size:.72em;padding:.08em .45em;border-radius:3px;vertical-align:middle;letter-spacing:.02em}
.b{font-weight:700}
.ahead{color:#0F766E;font-weight:700;margin:1.1em 0 .3em} .bhead{font-weight:700;margin:.8em 0 .2em}
.hyp{margin:.4em 0} .hconc{margin:.6em 0 .2em}
.q{border-left:2px solid #A5AAB2;padding:.1em .2em .1em .8em;margin:.6em 0} .q .qt{font-style:italic;margin:.2em 0} .q .qsrc{font-size:.88em;margin:.2em 0}
figure{margin:1em 0;text-align:center} figure img{max-width:100%;height:auto} .row2,.row3{display:flex;gap:.6em;justify-content:center}
.row2 img{width:49%} .row3 img{width:32%;object-fit:contain}
.figcap,.tcap{font-size:.9em;text-align:justify;margin:.3em 0} .cl{font-weight:700;margin-right:.25em}
.mp{display:inline-block;vertical-align:top;margin:0 .25em} .mp img{max-width:100%}
.tbl{margin:1em 0;overflow-x:auto} .gridtbl table{font-size:.8em;border:1px solid #c8ccd2} .gridtbl td,.gridtbl th{border:1px solid #c8ccd2;padding:.3em .45em;vertical-align:top} .gridtbl thead th{background:#f3f4f6} .gridtbl .badge,.gridtbl span[class*=badge]{white-space:nowrap} table{border-collapse:collapse;font-size:.86em;margin:.3em auto;border-top:1.5px solid #333;border-bottom:1.5px solid #333}
thead th{border-bottom:1px solid #333} th,td{padding:.18em .4em;vertical-align:top}
.where p{margin:.2em 0} .where ul{list-style:none;margin:.1em 0;padding-left:1.4em}
.boxkey{font-size:.92em}
.katex{font-size:1.05em} .katex-display{overflow-x:auto;overflow-y:hidden;padding:.2em 0}
nav#TOC{font-size:.92em} nav#TOC ul{list-style:none;padding-left:1.1em} nav#TOC>ul{padding-left:0}
nav#TOC .badge{font-size:.62em}
.anchor{position:relative;top:-.5em}
@media print{main{box-shadow:none}}
"""


def build(src, main, out_html, figbase, katex_base="katex"):
    c = Conv(src, main, figbase)
    latex = c.run()
    toks = c.toks
    with tempfile.TemporaryDirectory() as td:
        tin = os.path.join(td, "in.tex")
        tpl = os.path.join(td, "tpl.html")
        open(tin, "w").write("\\begin{document}\n" + latex + "\n\\end{document}\n")
        open(tpl, "w").write("$toc$\nZQXSPLITXQZ\n$body$\n")
        r = subprocess.run(["pandoc", "-f", "latex", "-t", "html5", "--number-sections", "--toc", "--toc-depth=2",
                            "--wrap=none", "--math-method=katex", "--template", tpl, tin], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr)
        for w in r.stderr.splitlines():
            print("pandoc:", w, file=sys.stderr)
        toc, body = r.stdout.split("ZQXSPLITXQZ", 1)
    # tokens back to HTML
    def tokhtml(k):
        t = toks[k]
        return t
    # paragraph-class tokens
    body = re.sub(r"<p>ZQX(\d+)XQZ\s*", lambda m: f'<p class="{toks[int(m.group(1))][1]}">' if isinstance(toks[int(m.group(1))], tuple)
                  else m.group(0), body)
    toc = re.sub(r"ZQX(\d+)XQZ", lambda m: "" if isinstance(toks[int(m.group(1))], tuple) else m.group(0), toc)
    # block tokens alone in a paragraph
    body = re.sub(r"<p>ZQX(\d+)XQZ</p>", lambda m: tokhtml(int(m.group(1))) if not isinstance(toks[int(m.group(1))], tuple) else "", body)
    def inline(t):
        def f(m):
            v = toks[int(m.group(1))]
            return "" if isinstance(v, tuple) else v
        prev = None
        while prev != t:
            prev, t = t, re.sub(r"ZQX(\d+)XQZ", f, t)
        return t
    body, toc = inline(body), inline(toc)
    # links inside TOC entries: drop nested anchors from the section titles
    toc = re.sub(r'<a href="(?!#)[^"]*">(.*?)</a>', r"\1", toc)
    # stable ids for the claim sections
    body = re.sub(r'(<h1[^>]*id="sec-c(\d)"[^>]*>)', r'\1<span class="anchor" id="claim\2"></span>', body)
    # math
    spans = list(re.finditer(r'<span class="math (inline|display)">(.*?)</span>', body, re.S))
    items = [[html.unescape(m.group(2)), m.group(1) == "display"] for m in spans]
    kjs = os.path.join(HERE, "..", "katex", "katex.js")
    res = render_math(items, c.katex_macros(), os.path.abspath(kjs)) if items else []
    errs = [(items[k][0], e) for k, (h, e) in enumerate(res) if e]
    for t, e in errs:
        print("KaTeX error:", e, "in:", t[:120], file=sys.stderr)
    parts, last = [], 0
    for m, (h, e) in zip(spans, res):
        parts += [body[last:m.start()], f'<span class="math {m.group(1)}">{h}</span>']
        last = m.end()
    body = "".join(parts) + body[last:]
    # table of contents where the LaTeX asked for it
    body = body.replace("@@TOC@@", f'<nav id="TOC"><h2 class="unnumbered">Contents</h2>{toc}</nav>')
    title = re.search(r"pdftitle=\{([^}]*)\}", c.pre)
    title = title.group(1) if title else os.path.splitext(main)[0]
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="author" content="Aether Cosmology Research Group">
<link rel="stylesheet" href="{katex_base}/katex.min.css">
<style>{CSS}</style></head>
<body><main>
{body}
</main></body></html>
"""
    left = re.findall(r"ZQX\d+XQZ|@@TOC@@", page)
    assert not left, f"tokens left: {left[:5]}"
    for bad in ("/home/", "file://", "\u2014"):
        assert bad not in page, f"forbidden text in page: {bad!r}"
    open(out_html, "w").write(page)
    # report raw LaTeX left outside math
    text = re.sub(r'<span class="math (inline|display)">.*?</span></span>', "", page, flags=re.S)
    text = re.sub(r"<style>.*?</style>", "", text, flags=re.S)
    raw = sorted(set(re.findall(r"\\[A-Za-z]+", re.sub(r'<span class="katex.*?</span>', "", text, flags=re.S))))
    figs = re.findall(r'<img src="([^"]+)"', page)
    miss = [f for f in figs if not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(out_html)), html.unescape(f)))]
    ids = set(re.findall(r'id="([^"]+)"', page))
    dangling = sorted({h for h in re.findall(r'href="#([^"]+)"', page) if h not in ids})
    unres = sorted(k for k in re.findall(r'href="#([^"]+)">\?\?', page))
    print(json.dumps({"out": out_html, "math": len(items), "katex_errors": len(errs), "figures": len(figs), "missing_figures": miss[:20],
                      "dangling_links": dangling[:20], "unresolved_refs": unres[:20], "raw_latex_commands": raw[:40]}, indent=1))
    return not errs and not miss and not dangling


if __name__ == "__main__":
    a = sys.argv[1:]
    kb = "katex"
    if "--katex" in a:
        k = a.index("--katex")
        kb = a[k + 1]
        del a[k:k + 2]
    if len(a) != 4:
        sys.exit(__doc__)
    ok = build(a[0], a[1], a[2], a[3], kb)
    sys.exit(0 if ok else 1)
