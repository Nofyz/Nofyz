#!/usr/bin/env python3
"""Generates assets/terminal-dark.svg and assets/terminal-light.svg for the Nofyz profile README.

Pure SVG + SMIL (works inside GitHub's <img> sandbox, no JS, no external fonts).
Edit the CONTENT section to change texts; run: python3 gen_terminal.py <out_dir>
"""
import random
import sys
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape

random.seed(7)

# ---------------------------------------------------------------- layout
W = 860
FS = 16
CW = 9.6            # monospace advance at 16px
LH = 24
PADX = 28
BAR = 40            # title bar height
FIRST_Y = BAR + 32
CLEAR_BEFORE_END = 0.7

THEMES = {
    "dark": dict(
        bg="#0b0b0e", border="#26262c", bar="#121216", text="#e8e6e3", bright="#ffffff",
        dim="#6c6c75", faint="#3a3a42", accent="#ff4d3d", accent2="#ff8a7a", pink="#ffb7c5",
        torii_top="#c7362a", petal="#ffb7c5", petal_op="0.3", glow=True,
        blocks=["#ff4d3d", "#ff8a7a", "#ffb7c5", "#f5c542", "#e8e6e3", "#9a9aa3", "#3a3a42", "#16161a"],
    ),
    "light": dict(
        bg="#fbfaf8", border="#e1dcd4", bar="#f2efea", text="#24292f", bright="#0b0b0e",
        dim="#8b8f96", faint="#cfcac2", accent="#d93a2b", accent2="#e8665a", pink="#d6587a",
        torii_top="#a82a20", petal="#f19bb0", petal_op="0.35", glow=False,
        blocks=["#d93a2b", "#e8665a", "#f19bb0", "#d9a520", "#24292f", "#8b8f96", "#cfcac2", "#ffffff"],
    ),
}


def cols(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def is_narrow(s):
    return all(unicodedata.east_asian_width(c) not in "WF" for c in s)


# ---------------------------------------------------------------- timeline model
class Screen:
    def __init__(self):
        self.items = []      # (kind, data)
        self.row = 0
        self.t = 0.0
        self.cursor = []     # (t, col, row, visible)

    def y(self, row):
        return FIRST_Y + row * LH

    # a line of segments [(text, role, bold)] appearing at time t
    def line(self, segs, t=None, col=0, row=None, keep_row=False):
        t = self.t if t is None else t
        r = self.row if row is None else row
        self.items.append(("line", dict(segs=segs, t=t, col=col, row=r)))
        if not keep_row and row is None:
            self.row += 1
        return r

    def prompt_and_type(self, cmd, pre_delay=0.35):
        r = self.row
        prompt = [("➜ ", "accent", True), ("~/dev", "bright", True), (" git:(", "dim", False),
                  ("main", "pink", False), (") ", "dim", False)]
        pcols = sum(cols(s) for s, _, _ in prompt)
        self.line(prompt, t=self.t, row=r)
        self.cursor.append((self.t, pcols, r, True))
        t = self.t + pre_delay + 0.45
        chars = []
        for ch in cmd:
            t += random.uniform(0.055, 0.13) + (0.12 if ch == " " else 0)
            chars.append((ch, t))
        self.items.append(("typed", dict(prefix=prompt, chars=chars, row=r, t0=self.t)))
        for i, (_, ct) in enumerate(chars):
            self.cursor.append((ct, pcols + i + 1, r, True))
        self.t = t + 0.38                                  # "enter"
        self.cursor.append((self.t, 0, r + 1, False))
        self.row = r + 1

    def gap(self, n=1):
        self.row += n

    def wait(self, s):
        self.t += s


# ---------------------------------------------------------------- CONTENT
TORII = [
    "▄▄                    ▄▄",
    " ▀████████████████████▀ ",
    "   ▀▀█▀▀▀▀▀▀▀▀▀▀▀▀█▀▀   ",
    "     █     ██     █     ",
    " ▄▄▄▄█▄▄▄▄▄▄▄▄▄▄▄▄█▄▄▄▄ ",
    "     █            █     ",
    "     █            █     ",
    "     █            █     ",
    "    ▄█▄          ▄█▄    ",
]
for r in TORII:
    assert cols(r) == 24, (r, cols(r))

INFO = [  # (key, value)
    ("role", "front-end developer"),
    ("craft", "web design · motion design"),
    ("edu", "systems analysis & development"),
    ("award", "1st place · interfatecs programming"),
    ("stack", "react · typescript · next.js · three.js"),
    ("design", "figma · after effects · blender"),
    ("now", "shipping faster with ai tooling"),
    ("also", "mentoring programming students"),
]

ROUTES = [  # (route, type)
    ("/nofyz.dev", "portfolio"),
    ("/copythief", "ai saas platform"),
    ("/agent-village", "desktop app"),
    ("/fatonalata", "landing page"),
    ("/interfatecs", "1st place ★"),
]

MOTTO = "front-end with presence. digital products with clarity."


def build_script():
    random.seed(7)
    s = Screen()
    s.wait(0.5)
    s.prompt_and_type("neofetch")

    # --- neofetch block
    s.gap(0)
    top = s.row
    info_col = 29
    t = s.t
    for i, r in enumerate(TORII):
        role = "torii_top" if i < 2 else "accent"
        s.items.append(("pixels", dict(text=r, role=role, t=t + i * 0.06, col=0, row=top + i)))
    # katakana under the torii (separate element: wide glyphs)
    s.items.append(("cjk", dict(text="ノ フ ィ ズ", role="dim", t=t + 0.45, col=5, row=top + len(TORII) + 1)))

    s.line([("gabriel", "accent", True), ("@", "text", False), ("nofyz", "bright", True)],
           t=t, col=info_col, row=top)
    s.line([("─" * 13, "faint", False)], t=t + 0.045, col=info_col, row=top + 1)
    for i, (k, v) in enumerate(INFO):
        s.line([(f"{k:<7} ", "accent", True), (v, "text", False)], t=t + 0.09 + i * 0.045,
               col=info_col, row=top + 2 + i)
    st_row = top + 2 + len(INFO)
    s.line([(f"{'status':<7} ", "accent", True)], t=t + 0.09 + len(INFO) * 0.045, col=info_col, row=st_row)
    s.items.append(("cjk", dict(text="大好き日本", role="pink", t=t + 0.09 + len(INFO) * 0.045,
                                col=info_col + 8, row=st_row)))
    s.items.append(("blocks", dict(t=t + 0.6, col=info_col, row=st_row + 2)))
    s.row = st_row + 4
    s.t = t + 0.7
    s.wait(2.2)

    # --- npm run build
    s.prompt_and_type("npm run build")
    s.line([("> nofyz@2026.12.0 build", "dim", False)], t=s.t)
    s.line([("> next build", "dim", False)], t=s.t + 0.15)
    s.wait(0.6)
    s.gap()
    s.line([("   ▲ Next.js 16", "bright", True)])
    s.wait(0.35)
    s.line([("   Creating an optimized production build ...", "text", False)])
    s.wait(0.25)
    bar_row = s.row
    s.items.append(("progress", dict(t=s.t, col=3, row=bar_row, n=34, dur=1.7)))
    s.row += 1
    s.wait(1.9)
    s.line([(" ✓ ", "accent", True), ("Compiled successfully in 1.7s", "text", False)])
    s.wait(0.3)
    s.line([(" ✓ ", "accent", True), ("Generating static pages (5/5)", "text", False)])
    s.wait(0.45)
    s.gap()
    s.line([("Route (app)", "bright", True), (" " * 28, "dim", False), ("Type", "bright", True)])
    for i, (route, typ) in enumerate(ROUTES):
        branch = "┌" if i == 0 else ("└" if i == len(ROUTES) - 1 else "├")
        s.wait(0.13)
        s.line([(branch + " ", "faint", False), ("○ ", "dim", False), (f"{route:<35}", "text", False),
                (typ, "pink" if i == len(ROUTES) - 1 else "dim", i == len(ROUTES) - 1)])
    s.wait(0.25)
    s.gap()
    s.line([("○  (Static)  prerendered as static content", "dim", False)])
    s.gap()
    s.wait(2.0)

    # --- motto
    s.prompt_and_type('echo "$MOTTO"')
    s.line([(MOTTO, "bright", True)])
    s.wait(0.9)

    # --- final prompt with blinking cursor
    r = s.row
    prompt = [("➜ ", "accent", True), ("~/dev", "bright", True), (" git:(", "dim", False),
              ("main", "pink", False), (") ", "dim", False)]
    s.line(prompt, row=r)
    pcols = sum(cols(x) for x, _, _ in prompt)
    s.row = r + 1
    hold = 6.0
    end = s.t + hold
    tt = s.t
    on = True
    while tt < end:
        s.cursor.append((tt, pcols, r, on))
        on = not on
        tt += 0.53
    s.t = end + CLEAR_BEFORE_END
    return s


# ---------------------------------------------------------------- SVG writer
def kt(t, T):
    return f"{max(0.0, min(1.0, t / T)):.5f}"


def show_anim(t, T, end_t=None):
    end = (T - CLEAR_BEFORE_END) if end_t is None else end_t
    return (f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{kt(t, T)};{kt(end, T)}" '
            f'calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>')


def seg_tspans(segs, th):
    out = []
    for text, role, bold in segs:
        fw = ' font-weight="700"' if bold else ""
        out.append(f'<tspan fill="{th[role]}"{fw}>{escape(text)}</tspan>')
    return "".join(out)


def render(theme_name):
    th = THEMES[theme_name]
    s = build_script()
    T = s.t
    H = FIRST_Y + s.row * LH + 4
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
             f'font-family="\'JetBrains Mono\',\'Fira Code\',\'Cascadia Code\',\'SF Mono\',Menlo,Consolas,'
             f'\'DejaVu Sans Mono\',\'Liberation Mono\',monospace" font-size="{FS}" role="img">')
    o.append("<title>Animated terminal. neofetch shows a torii gate and: Gabriel (nofyz), front-end developer, "
             "web and motion designer, systems analysis and development student, 1st place at the Interfatecs "
             "programming contest, stack react, typescript, next.js, three.js, design tools figma, after effects, "
             "blender, status: daisuki nihon. Then npm run build lists the projects nofyz.dev, copythief, "
             "agent-village, fatonalata and interfatecs. Motto: front-end with presence, digital products with "
             "clarity.</title>")
    o.append("<defs>")
    if th["glow"]:
        o.append('<filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="1.3" '
                 'result="b"/><feComponentTransfer in="b" result="c"><feFuncA type="linear" slope="0.45"/>'
                 '</feComponentTransfer><feMerge><feMergeNode in="c"/><feMergeNode in="SourceGraphic"/></feMerge>'
                 '</filter>')
    o.append(f'<clipPath id="win"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12"/></clipPath>')
    o.append('<path id="petal" d="M0,-6 C4,-6 6,-1 0,6 C-6,-1 -4,-6 0,-6Z"/>')
    o.append("</defs>")

    # window
    o.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="{th["bg"]}" stroke="{th["border"]}" stroke-width="1.5"/>')
    o.append(f'<g clip-path="url(#win)"><rect x="1" y="1" width="{W-2}" height="{BAR}" fill="{th["bar"]}"/>'
             f'<line x1="1" y1="{BAR+1}" x2="{W-1}" y2="{BAR+1}" stroke="{th["border"]}"/></g>')
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        o.append(f'<circle cx="{24 + i*20}" cy="{BAR/2+1}" r="6" fill="{c}"/>')
    o.append(f'<text x="{W/2}" y="{BAR/2+6}" text-anchor="middle" font-size="13" fill="{th["dim"]}">'
             f'gabriel@nofyz: ~/dev — zsh</text>')
    o.append(f'<text x="{W-22}" y="{BAR/2+6}" text-anchor="end" font-size="13" fill="{th["pink"]}">桜</text>')

    # sakura petals (behind text)
    o.append(f'<g clip-path="url(#win)" fill="{th["petal"]}" opacity="{th["petal_op"]}">')
    rnd = random.Random(42)
    for i in range(9):
        x0 = rnd.uniform(120, W + 120)
        y0 = rnd.uniform(-40, -10)
        dx = -rnd.uniform(160, 420)
        dy = H + 80
        dur = rnd.uniform(11, 19)
        begin = -rnd.uniform(0, dur)
        sc = rnd.uniform(0.7, 1.35)
        sway = rnd.uniform(25, 60)
        path = (f"M{x0:.0f},{y0:.0f} C{x0+sway:.0f},{y0+dy*0.3:.0f} {x0+dx-sway:.0f},{y0+dy*0.6:.0f} "
                f"{x0+dx:.0f},{y0+dy:.0f}")
        rot_d = rnd.uniform(3, 6)
        o.append(f'<g><animateMotion path="{path}" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
                 f'<use href="#petal" transform="scale({sc:.2f})">'
                 f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="{rot_d:.1f}s" '
                 f'repeatCount="indefinite" additive="sum"/></use></g>')
    o.append("</g>")

    g_open = '<g filter="url(#glow)">' if th["glow"] else "<g>"
    o.append(g_open)
    for kind, d in s.items:
        if kind == "line":
            x = PADX + d["col"] * CW
            y = s.y(d["row"])
            text = "".join(t for t, _, _ in d["segs"])
            tl = f' textLength="{cols(text)*CW:.1f}" lengthAdjust="spacingAndGlyphs"' if is_narrow(text) else ""
            o.append(f'<text x="{x:.1f}" y="{y}"{tl} opacity="0" xml:space="preserve">{seg_tspans(d["segs"], th)}'
                     f'{show_anim(d["t"], T)}</text>')
        elif kind == "typed":
            pc = sum(cols(t) for t, _, _ in d["prefix"])
            x = PADX + pc * CW
            y = s.y(d["row"])
            n = len(d["chars"])
            spans = []
            for ch, ct in d["chars"]:
                spans.append(f'<tspan fill="{th["bright"]}" opacity="0">{escape(ch)}{show_anim(ct, T)}</tspan>')
            o.append(f'<text x="{x:.1f}" y="{y}" textLength="{n*CW:.1f}" lengthAdjust="spacingAndGlyphs" '
                     f'xml:space="preserve">{"".join(spans)}</text>')
        elif kind == "cjk":
            x = PADX + d["col"] * CW
            y = s.y(d["row"])
            o.append(f'<text x="{x:.1f}" y="{y}" fill="{th[d["role"]]}" font-weight="700" opacity="0" '
                     f'xml:space="preserve">{escape(d["text"])}{show_anim(d["t"], T)}</text>')
        elif kind == "blocks":
            x = PADX + d["col"] * CW
            y = s.y(d["row"]) - FS + 3
            for i, c in enumerate(th["blocks"]):
                o.append(f'<rect x="{x + i*3*CW:.1f}" y="{y}" width="{3*CW-3:.1f}" height="{LH-6}" rx="2" '
                         f'fill="{c}" stroke="{th["faint"]}" stroke-width="{1 if c in ("#ffffff","#16161a") else 0}" '
                         f'opacity="0">{show_anim(d["t"] + i*0.06, T)}</rect>')
        elif kind == "pixels":
            # block-character art drawn as crisp rects (no font seams)
            top_y = s.y(d["row"]) - 18
            x0 = PADX + d["col"] * CW
            runs = []  # (col_start, length, kind)
            for c, ch in enumerate(d["text"]):
                k = {"█": "f", "▀": "t", "▄": "b"}.get(ch)
                if runs and k and runs[-1][2] == k and runs[-1][0] + runs[-1][1] == c:
                    runs[-1][1] += 1
                elif k:
                    runs.append([c, 1, k])
            rects = []
            for c, ln, k in runs:
                yy = top_y + (LH / 2 if k == "b" else 0)
                hh = LH if k == "f" else LH / 2
                rects.append(f'<rect x="{x0 + c*CW:.1f}" y="{yy:.1f}" width="{ln*CW:.1f}" height="{hh:.1f}"/>')
            o.append(f'<g fill="{th[d["role"]]}" shape-rendering="crispEdges" opacity="0">{"".join(rects)}'
                     f'{show_anim(d["t"], T)}</g>')
        elif kind == "progress":
            x = PADX + d["col"] * CW
            y = s.y(d["row"])
            n, t0, dur = d["n"], d["t"], d["dur"]
            bw = n * CW
            by, bh = y - 14, 16
            # piecewise schedule with stalls, shared by bar and counter
            pts = [(t0, 0.0)]
            acc_t, acc_p = t0, 0.0
            weights = [random.uniform(0.3, 1.7) for _ in range(6)]
            fracs = sorted(random.uniform(0.08, 0.92) for _ in range(5)) + [1.0]
            for wgt, f in zip(weights, fracs):
                acc_t += wgt / sum(weights) * dur
                pts.append((acc_t, f))
            end = T - CLEAR_BEFORE_END
            key = [0.0] + [p[0] for p in pts] + [end, end + 0.01, T]
            val = [0.0] + [p[1] * bw for p in pts] + [bw, 0.0, 0.0]
            o.append(f'<rect x="{x:.1f}" y="{by}" width="{bw:.1f}" height="{bh}" rx="3" fill="{th["faint"]}" '
                     f'opacity="0">{show_anim(t0, T)}</rect>')
            o.append(f'<rect x="{x:.1f}" y="{by}" width="0" height="{bh}" rx="3" fill="{th["accent"]}">'
                     f'<animate attributeName="width" values="{";".join(f"{v:.1f}" for v in val)}" '
                     f'keyTimes="{";".join(kt(k_, T) for k_ in key)}" dur="{T:.2f}s" repeatCount="indefinite"/></rect>')

            def pct_at(tt):
                for (ta, pa), (tb, pb) in zip(pts, pts[1:]):
                    if ta <= tt <= tb:
                        return pa + (pb - pa) * (tt - ta) / (tb - ta)
                return 1.0
            px = x + bw + 2 * CW
            step = 0.06
            tt = t0
            while tt < pts[-1][0] - 1e-9:
                te = min(tt + step, pts[-1][0])
                pct = int(pct_at(tt) * 100)
                o.append(f'<text x="{px:.1f}" y="{y}" fill="{th["dim"]}" font-weight="700" opacity="0">{pct:>3}%'
                         f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{kt(tt, T)};{kt(te, T)}" '
                         f'calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/></text>')
                tt = te
            o.append(f'<text x="{px:.1f}" y="{y}" fill="{th["bright"]}" font-weight="700" opacity="0">100%'
                     f'{show_anim(pts[-1][0], T)}</text>')
    o.append("</g>")

    # cursor
    ev = sorted(s.cursor, key=lambda e: e[0])
    ev = [(0.0, ev[0][1], ev[0][2], False)] + ev + [(T - CLEAR_BEFORE_END, 0, 0, False)]
    # de-dup equal times (keep last)
    dedup = []
    for e in ev:
        if dedup and abs(dedup[-1][0] - e[0]) < 1e-6:
            dedup[-1] = e
        else:
            dedup.append(e)
    ev = dedup
    keys = ";".join(kt(e[0], T) for e in ev)
    xs = ";".join(f"{PADX + e[1]*CW:.1f}" for e in ev)
    ys = ";".join(f"{s.y(e[2]) - FS + 2}" for e in ev)
    ops = ";".join("1" if e[3] else "0" for e in ev)
    o.append(f'<rect width="{CW:.1f}" height="{FS+3}" fill="{th["accent"]}" opacity="0">'
             f'<animate attributeName="x" values="{xs}" keyTimes="{keys}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>'
             f'<animate attributeName="y" values="{ys}" keyTimes="{keys}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="{ops}" keyTimes="{keys}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>'
             f'</rect>')
    o.append("</svg>")
    return "".join(o), T, H


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "assets")
    out.mkdir(parents=True, exist_ok=True)
    for name in THEMES:
        svg, T, H = render(name)
        (out / f"terminal-{name}.svg").write_text(svg, encoding="utf-8")
        print(name, f"loop={T:.2f}s", f"height={H}", f"{len(svg)/1024:.1f}KB")
