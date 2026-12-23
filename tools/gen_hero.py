#!/usr/bin/env python3
"""Generates assets/hero-light.svg and assets/hero-dark.svg for the Nofyz profile README.

Lines of code get typed, a pixel cat climbs them like a wall, sits on one of them
and stays there watching the rain. Pure SVG + CSS keyframes, so it animates inside
GitHub's <img> sandbox (no JS, no GIF).

Story:  typing  ->  climb, one line of code per step  ->  sits down  ->  idle loop
Idle (LOOP s, forever): tail sway, looks at you, blinks, looks left, licks a paw, ear twitch.

Edit CODE (text), the pose functions (cat) or RAIN and run:
    python3 tools/gen_hero.py assets

hero_glyphs.json holds JetBrains Mono outlines (OFL), so the text looks the same on
every machine. A character missing there raises a KeyError.
"""
import json
import math
import random
import sys
from pathlib import Path

W, H = 640, 400
FS, LH = 13, 21                   # font size, line height
X0, Y0 = 16, 26                   # first baseline
PX = 3                            # size of a cat pixel
CAT_X = 204                       # left edge of the cat grid
PERCH = 10                        # line the cat sits on
LOOP = 18                         # idle loop, seconds

# k keyword  v variable  f function  n number  c comment  s string  p punctuation  b bracket
CODE = [
    "k:const |v:stage |p:= |v:scene.main.element|p:;",
    "k:const |v:zoom |p:= |b:{ |v:max|p:: |n:10|p:, |v:min|p:: |n:1|p:, |v:step|p:: |n:1 |b:}|p:;",
    "c:// rainy day, ship anyway",
    "",
    "k:if |b:(|v:scene.animated|b:) {",
    "v:  frames.|f:map|b:(|v:f |k:=> |b:{",
    "f:    draw|b:(|v:f.layers|b:)|p:;",
    "b:  })|p:;",
    "b:}",
    "",
    "k:const |v:layers |p:= |f:importLayers|b:(|v:scene.main|b:)|p:;",
    "v:scene.currentLayer |p:= |v:layers.length |p:- |n:1|p:;",
    "k:const |v:cat |p:= |v:layers.|f:find|b:(|v:l |k:=> |v:l.isSleepy|b:)|p:;",
    "",
    "v:cat.|f:climb|b:(|v:layers|p:, |b:{ |v:quietly|p:: |k:true |b:})|p:;",
    "v:cat.|f:sit|b:({ |v:facing|p:: |v:weather.window |b:})|p:;",
    "k:export default |v:cat.|f:watch|b:(|s:'rain'|b:)|p:;",
]

THEMES = {
    "dark": dict(k="#569cd6", v="#9cdcfe", f="#dcdcaa", n="#b5cea8", c="#6a9955", s="#ce9178",
                 p="#c9d1d9", b="#d7a5e0", body="#6e6158", shade="#584d46", rim="#b8aca0",
                 eye="#e8d48a", pupil="#1b1714", nose="#c98d86", tongue="#e59a97",
                 rain="#dfe7ef", ra=.75),
    "light": dict(k="#0451a5", v="#1f5f8b", f="#795e26", n="#098658", c="#3f7f3f", s="#a31515",
                  p="#57606a", b="#8b3fa0", body="#6e6158", shade="#574c45", rim="#a5978a",
                  eye="#f3dc86", pupil="#1b1714", nose="#d79a93", tongue="#ee9f9c",
                  rain="#54718f", ra=.6),
}

# (drops, width, (length), (fall seconds), opacity), far to near
RAIN = [
    (26, .8, (10, 20), (1.9, 2.5), .32),
    (18, 1.2, (20, 36), (1.35, 1.75), .55),
    (9, 1.8, (38, 60), (1.0, 1.25), .9),
]

GLYPHS = json.loads(Path(__file__).with_name("hero_glyphs.json").read_text())


# ---------------------------------------------------------------- cat
class Grid(dict):
    def ell(self, cx, cy, rx, ry, c="body"):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1:
                    self[x, y] = c

    def poly(self, pts, c="body"):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs, yc = [], y + .5
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= yc) != (y2 <= yc):
                    xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                for x in range(math.ceil(a - .5), math.ceil(b - .5)):
                    self[x, y] = c

    def line(self, pts, r=1.5, c="body"):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            m = int(max(abs(x2 - x1), abs(y2 - y1)) * 3) + 1
            for i in range(m + 1):
                self.ell(x1 + (x2 - x1) * i / m, y1 + (y2 - y1) * i / m, r, r, c)

    def dots(self, pts, c):
        for p in pts:
            self[p] = c

    def rim(self, behind=()):
        """Light coming from the rain side, except where another part sits behind."""
        for (x, y), c in list(self.items()):
            if c == "body" and (x + 1, y) not in self and (x + 1, y) not in behind:
                self[x, y] = "rim"
        return self


def head(g, cx, cy, look):
    if look == "left":
        g.ell(cx, cy, 6.2, 5.6)
        g.ell(cx - 5.2, cy + 2.2, 3.2, 2.5)
        g.poly([(cx - 4.5, cy - 3), (cx - 3.5, cy - 9.4), (cx + .8, cy - 4)])
        g.poly([(cx + .5, cy - 4), (cx + 4.4, cy - 9.4), (cx + 5.8, cy - 2)])
        g.dots([(cx - 5, cy - 1), (cx - 4, cy - 1), (cx - 4, cy)], "eye")
        g.dots([(cx - 5, cy)], "pupil")
        g.dots([(cx - 8, cy + 1)], "nose")
    elif look in ("away", "twitch"):
        tw = look == "twitch"
        g.ell(cx, cy, 6.2, 5.6)
        g.ell(cx + 5, cy + 2.2, 3, 2.5)
        g.poly([(cx - 5.8, cy - 2), (cx - (7.2 if tw else 4.4), cy - (7.6 if tw else 9.4)), (cx - .5, cy - 4)])
        g.poly([(cx - .8, cy - 4), (cx + 3.5, cy - 9.4), (cx + 4.5, cy - 3)])
    else:                         # front, blink, lick
        g.ell(cx, cy, 7.4, 5.7)
        g.poly([(cx - 7, cy - 1), (cx - 6, cy - 9.4), (cx - 1, cy - 4.4)])
        g.poly([(cx + 1, cy - 4.4), (cx + 6, cy - 9.4), (cx + 7, cy - 1)])
        g.dots([(cx - 5, cy - 6), (cx - 5, cy - 5), (cx + 4, cy - 6), (cx + 4, cy - 5)], "shade")
        for ex in (cx - 4, cx + 2):
            if look == "front":
                g.dots([(ex, cy - 1), (ex, cy)], "eye")
                g.dots([(ex + 1, cy - 1), (ex + 1, cy)], "pupil")
            else:
                g.dots([(ex, cy), (ex + 1, cy)], "pupil")
        g.dots([(cx - 1, cy + 2), (cx, cy + 2)], "nose")


def sit_body(paw_up):
    g = Grid()
    g.poly([(18, 11), (27, 11), (28.5, 20), (28, 40), (8, 40), (6, 33), (9, 24), (15, 17)])
    g.ell(14.5, 30, 9.5, 10.2)
    if paw_up:
        g.ell(25, 39, 2.6, 1.4)
    else:
        g.poly([(24, 20), (28.6, 20), (28.6, 40), (24, 40)])
        g.ell(28, 39, 2.6, 1.4)
    for a in range(-62, 76, 4):   # haunch
        t = math.radians(a)
        g[int(13.5 + 8.6 * math.cos(t)), int(31.5 + 8 * math.sin(t))] = "shade"
    return g


def sit_head(look):
    g = Grid()
    if look.startswith("lick"):
        up = look == "lick1"
        head(g, 24, 11 + (not up), "lick")
        g.line([(26, 23), (31, 24), (31.5, 18 + up)], 1.9)
        g.ell(30, 16 + up, 2.4, 1.9)
        g.dots([(26, 15), (27, 15)] if up else [(25, 15)], "tongue")
    else:
        head(g, 23, 9, look)
    return g


def tail(i, frames):
    a = math.sin(2 * math.pi * i / frames)
    b = math.sin(2 * math.pi * i / frames - 1.1)
    pts = []
    for k in range(13):
        t = k / 12
        pts.append((9 - 3 * math.sin(t * 2.2) + 1.6 * a * t + 4.2 * b * t * t,
                    36 + 20 * t - 1.2 * abs(b) * t * t))
    g = Grid()
    g.line(pts, 1.75)
    return g


def climb(i):
    """Seen from behind, clinging to the code. Two mirrored frames."""
    s, c = (1 if i else -1), 17
    g = Grid()
    g.line([(c + s, 46), (c + s * 2, 52), (c - s, 58), (c - s * 3, 62)], 1.5)
    g.line([(c + s * 5, 21), (c + s * 11, 17), (c + s * 11, 10)], 1.8)     # reaching arm
    g.line([(c - s * 5, 21), (c - s * 10, 22), (c - s * 10, 18)], 1.8)   # holding arm
    g.line([(c + s * 5, 41), (c + s * 10, 43), (c + s * 9, 48)], 2)      # stretched leg
    g.line([(c - s * 5, 40), (c - s * 10, 37), (c - s * 10, 41)], 2)     # tucked leg
    g.ell(c, 26, 6.6, 9)
    g.poly([(c - 4, 16), (c + 4, 16), (c + 6, 22), (c - 6, 22)])         # shoulders
    g.ell(c, 37, 8, 9.5)
    h = c + s
    g.ell(h, 13, 6.6, 5.6)
    g.poly([(h - 6.4, 12), (h - 5.4, 3.6), (h - .6, 8.6)])
    g.poly([(h + .6, 8.6), (h + 5.4, 3.6), (h + 6.4, 12)])
    return g


def crouch():
    g = Grid()
    g.line([(5, 35), (0, 33), (-3, 28), (-2, 24)], 1.6)
    g.ell(13, 32, 10.5, 7.6)
    g.ell(20, 33, 8, 6)
    g.poly([(5, 34), (12, 34), (13, 40), (5, 40)])
    g.poly([(22, 32), (28, 32), (28, 40), (23, 40)])
    head(g, 27, 25, "away")
    return g


def paths(g):
    """One <path> per colour, horizontal runs merged."""
    out = []
    for col in dict.fromkeys(g.values()):
        d = ""
        for y in sorted({y for (_, y), c in g.items() if c == col}):
            xs = sorted(x for (x, yy), c in g.items() if yy == y and c == col)
            while xs:
                m = 1
                while m < len(xs) and xs[m] == xs[0] + m:
                    m += 1
                d += f"M{xs[0]} {y}h{m}v1h-{m}z"
                xs = xs[m:]
        out.append(f'<path class="{col}" d="{d}"/>')
    return "".join(out)


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- scene
def build(theme):
    T = THEMES[theme]
    rnd = random.Random(7)
    css = [f".{'t' * (len(k) == 1)}{k}{{fill:{v}}}" for k, v in T.items() if k not in ("rain", "ra")]
    css.append(".t use{animation:a .12s both}@keyframes a{0%{opacity:0}}")

    # code, typed character by character, lines overlapping a little
    ids, lines, t0 = {}, [], .15
    for row, src in enumerate(CODE):
        col, out = 0, ""
        for tok in filter(None, src.split("|")):
            cls, txt = tok.split(":", 1)
            seg = ""
            for ch in txt:
                if ch != " ":
                    gid = ids.setdefault(ch, f"g{len(ids)}")
                    seg += f'<use href="#{gid}" x="{col * 60}" style="animation-delay:{n(t0 + col * .011)}s"/>'
                col += 1
            if seg:
                out += f'<g class="t{cls}">{seg}</g>'
        if out:
            lines.append((row, out))
            t0 += .07 + col * .0035

    def base(row):
        return Y0 + row * LH

    # climb: one line of code per step
    rows, step = 9, .27
    sit_y = base(PERCH) - 10 - 40 * PX
    y_start = sit_y + rows * LH + 6
    t_climb = t0 + .7
    t_crouch = t_climb + rows * step
    t_sit = t_crouch + .3

    # each line gives in a little when the cat grabs it
    css.append(".l{animation:d .34s ease-out}@keyframes d{35%{transform:translateY(2px)}}")
    body = []
    for row, txt in lines:
        hit = ""
        if row >= PERCH:
            at = t_crouch if row == PERCH else t_climb + max((y_start + 12 * PX - base(row)) / LH, 0) * step
            hit = f' class="l" style="animation-delay:{n(at)}s"'
        body.append(f'<g{hit}><g class="t" transform="translate({X0} {base(row)}) scale({FS / 100})">{txt}</g></g>')

    dur = rows * step
    kf = ""
    for i in range(1, rows + 1):
        y = i * LH if i < rows else y_start - sit_y
        kf += f"{n(100 * (i - .38) / rows)}%,{n(100 * i / rows)}%{{transform:translateY({-y}px)}}"
    css.append(f"@keyframes u{{0%{{transform:translateY(0)}}{kf}}}"
               f".u{{animation:u {n(dur)}s {n(t_climb)}s ease-out both}}"
               "@keyframes on{0%,to{opacity:1}}"
               "@keyframes o0{0%{opacity:1}50%,to{opacity:0}}@keyframes o1{0%{opacity:0}50%,to{opacity:1}}"
               f".q{{opacity:0;animation:on {n(dur)}s {n(t_climb)}s}}"
               f".c0{{animation:o0 {n(2 * step)}s {n(t_climb)}s step-end infinite}}"
               f".c1{{animation:o1 {n(2 * step)}s {n(t_climb)}s step-end infinite}}"
               f".r{{opacity:0;animation:on .3s {n(t_crouch)}s}}"
               f".s{{animation:a .01s {n(t_sit)}s both}}")

    def place(y):
        return f'transform="translate({CAT_X} {n(y)}) scale({PX})"'

    cat = [f'<g class="q"><g class="u"><g {place(y_start)}><g class="c0">{paths(climb(0).rim())}</g>'
           f'<g class="c1">{paths(climb(1).rim())}</g></g></g></g>',
           f'<g class="r" {place(sit_y)}>{paths(crouch().rim())}</g>']

    # idle timeline: (start second, pose)
    tl = [(0, "away"), (4, "front"), (5.3, "blink"), (5.45, "front"), (6.8, "away"), (7.4, "left"),
          (9.4, "away"), (11, "lick0")]
    tl += [(11.3 + i * .3, "lick0" if i % 2 else "lick1") for i in range(9)]
    tl += [(14, "blink"), (14.3, "front"), (15.2, "away"), (16.4, "twitch"), (16.52, "away"),
           (16.7, "twitch"), (16.82, "away")]

    def track(name, on):
        k, last = "", None
        for t, p in tl:
            v = int(on(p))
            if v != last:
                k += f"{n(100 * t / LOOP)}%{{opacity:{v}}}"
                last = v
        css.append(f"@keyframes {name}{{{k}to{{opacity:{int(on(tl[0][1]))}}}}}"
                   f".{name}{{animation:{name} {LOOP}s {n(t_sit)}s step-end infinite both}}")

    frames, ft = 14, .24
    css.append(f"@keyframes y{{0%{{opacity:1}}{n(100 / frames)}%,to{{opacity:0}}}}"
               f".y{{opacity:0;animation:y {n(frames * ft)}s step-end infinite}}")
    parts = [f'<g class="y" style="animation-delay:{n(t_sit + (i - frames) * ft)}s">{paths(tail(i, frames))}</g>'
             for i in range(frames)]
    for name, up in (("b0", False), ("b1", True)):
        track(name, lambda p, up=up: p.startswith("lick") == up)
        parts.append(f'<g class="{name}">{paths(sit_body(up).rim())}</g>')
    for i, look in enumerate(dict.fromkeys(p for _, p in tl)):
        track(f"h{i}", lambda p, look=look: p == look)
        parts.append(f'<g class="h{i}">{paths(sit_head(look).rim(sit_body(look.startswith("lick"))))}</g>')
    cat.append(f'<g class="s" {place(sit_y)}>{"".join(parts)}</g>')

    # rain, thinner towards the code; the nearer drops leave a ripple
    css.append("@keyframes f{0%{transform:translateY(0);opacity:0}14%,78%{opacity:1}"
               "to{transform:translateY(var(--d));opacity:0}}"
               "@keyframes w{0%,1%{transform:scale(.1);opacity:0}4%{opacity:.7}30%,to{transform:scale(1);opacity:0}}"
               ".f{animation:f linear infinite}"
               ".w{animation:w ease-out infinite;transform-box:fill-box;transform-origin:center;"
               f"fill:none;stroke:{T['rain']};stroke-width:.8}}")
    rain = []
    for count, w, ln, du, op in RAIN:
        for i in range(count):
            x = 356 + 276 * ((i + rnd.random()) / count) ** .8
            L, D = rnd.uniform(*ln), rnd.uniform(*du)
            top, end = rnd.uniform(-L - 10, 50), rnd.uniform(330, 388)
            o = op * (.45 + .55 * min(1, (x - 350) / 90))
            tm = f"animation-duration:{n(D)}s;animation-delay:{n(-rnd.uniform(0, D))}s"
            drop = (f'<rect class="f" x="{n(x)}" y="{n(top)}" width="{w}" height="{n(L)}" '
                    f'style="--d:{n(end - top - L)}px;{tm}"/>')
            if w > 1:
                drop += f'<ellipse class="w" cx="{n(x + w / 2)}" cy="{n(end)}" rx="9" ry="2.2" style="{tm}"/>'
            rain.append(f'<g opacity="{n(o)}">{drop}</g>')

    css.append("@media (prefers-reduced-motion:reduce){*{animation-duration:.01s!important;"
               "animation-delay:0s!important;animation-iteration-count:1!important}"
               ".f{animation:none!important}.y:first-child{opacity:1}}")

    defs = "".join(f'<path id="{gid}" d="{GLYPHS[ch]}"/>' for ch, gid in ids.items())
    grad = (f'<linearGradient id="r" x2="0" y2="1"><stop stop-color="{T["rain"]}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{T["rain"]}"/></linearGradient>')
    title = ("Lines of code being typed. A pixel cat climbs them like a wall, sits on one and watches "
             "the rain, swaying its tail, looking around and licking its paw.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">\n'
            f"<title>{title}</title>\n<style>{''.join(css)}</style>\n<defs>{grad}{defs}</defs>\n"
            f'<g fill="url(#r)" opacity="{T["ra"]}">{"".join(rain)}</g>\n' + "\n".join(body)
            + '\n<g shape-rendering="crispEdges">\n' + "\n".join(cat) + "\n</g>\n</svg>\n")


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "assets")
    for th in THEMES:
        f = out / f"hero-{th}.svg"
        f.write_text(build(th))
        print(f, f.stat().st_size)
