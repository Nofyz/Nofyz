#!/usr/bin/env python3
"""Generates assets/hero-light.svg and assets/hero-dark.svg for the Nofyz profile README.

The code on screen is the script of the scene: each line is typed and then does what it
says. Ground, rain, the cat peeks in, walks in, jumps on the line that says so, sits.
Then the while loop runs forever, with the line being executed highlighted.
Pure SVG + CSS keyframes, so it animates inside GitHub's <img> sandbox (no JS, no GIF).

Edit CODE / LOOP_CUES (script), the pose functions (cat) or RAIN and run:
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
X0, Y0 = 16, 40                   # first baseline
PX = 3                            # size of a cat pixel
CAT_X = 204                       # left edge of the cat grid once seated
GROUND = 388
TYPE = .022                       # seconds per typed character

# k keyword  v variable  f function  n number  c comment  s string  p punctuation  b bracket
CODE = [
    "k:const |v:scene |p:= |k:new |f:Scene|b:()|p:;",
    "v:scene.rain.|f:start|b:()|p:;",
    "",
    "k:const |v:cat |p:= |k:new |f:Cat|b:()|p:;",
    "k:await |v:cat.|f:walkIn|b:()|p:;",
    "k:await |v:cat.|f:jump|b:({ |v:to|p:: |s:\"this line\" |b:})|p:;",
    "v:cat.|f:sit|b:()|p:;",
    "",
    "k:while |b:(|v:scene.rain.falling|b:) {",
    "v:  cat.|f:swayTail|b:()|p:;",
    "k:  await |v:cat.|f:look|b:(|s:\"at you\"|b:)|p:;",
    "k:  await |v:cat.|f:look|b:(|s:\"left\"|b:)|p:;",
    "k:  await |v:cat.|f:lickPaw|b:()|p:;",
    "k:  await |v:cat.|f:twitchEar|b:()|p:;",
    "b:}",
]
SCENE, RAIN_ON, NEW, WALK, PERCH, SIT = 0, 1, 3, 4, 5, 6
WHILE, SWAY, YOU, LEFT, LICK, EAR, END = range(8, 15)

# when each line of the while loop runs, in seconds from the start of an iteration
LOOP_CUES = {WHILE: 0, SWAY: .9, YOU: 3.2, LEFT: 7, LICK: 10.4, EAR: 15.4, END: 17.8}
LOOP = 18.6

STRIDE, DUTY = 13, .62           # walk: cat pixels per step, share of time on the ground

THEMES = {
    "dark": dict(k="#569cd6", v="#9cdcfe", f="#dcdcaa", n="#b5cea8", c="#6a9955", s="#ce9178",
                 p="#c9d1d9", b="#d7a5e0", body="#6e6158", shade="#584d46", rim="#b8aca0",
                 eye="#e8d48a", pupil="#1b1714", nose="#c98d86", tongue="#e59a97",
                 rain="#dfe7ef", ra=.75, hi="#58a6ff"),
    "light": dict(k="#0451a5", v="#1f5f8b", f="#795e26", n="#098658", c="#3f7f3f", s="#a31515",
                  p="#57606a", b="#8b3fa0", body="#6e6158", shade="#574c45", rim="#a5978a",
                  eye="#f3dc86", pupil="#1b1714", nose="#d79a93", tongue="#ee9f9c",
                  rain="#54718f", ra=.6, hi="#0969da"),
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


def mirror(g):
    """Sprites are drawn facing right; the cat arrives facing left."""
    m = Grid()
    for (x, y), c in g.items():
        m[33 - x, y] = c
    return m


def leg(g, hip, foot, bend, c="body"):
    knee = ((hip[0] + foot[0]) / 2 + bend, (hip[1] + foot[1]) / 2)
    g.line([hip, knee, foot], 1.5, c)
    g.ell(foot[0] + .9, foot[1] + .2, 2, 1.2, c)


def walk(i, frames):
    """Four-beat walk, feet stay put on the ground while they carry weight."""
    ph = i / frames
    bob = .6 * math.sin(4 * math.pi * ph)
    g = Grid()

    def foot(off, x):
        q = (ph + off) % 1
        if q < DUTY:
            return x + STRIDE * (.5 - q / DUTY), 38.6
        q = (q - DUTY) / (1 - DUTY)
        return x - STRIDE * (.5 - q), 38.6 - 3.2 * math.sin(math.pi * q)

    y = 25 + bob
    leg(g, (9, y + 3), foot(.5, 8.5), -1.6, "shade")
    leg(g, (25, y + 3), foot(.75, 25), .8, "shade")
    sw = 1.6 * math.sin(2 * math.pi * ph)
    g.line([(5, y - 2), (0, y - 4), (-3.5, y - 8), (-4.5 + sw * .6, y - 13), (-2.5 + sw, y - 16)], 1.5)
    g.line([(10, y), (18, y + .6), (25, y - .4)], 5.2)
    g.ell(9.5, y + .6, 6, 6)
    g.ell(25.5, y, 5.4, 6.2)
    g.line([(26, y - 2), (30, y - 7)], 3.6)
    leg(g, (9, y + 4), foot(0, 8.5), -1.6)
    leg(g, (25.5, y + 4), foot(.25, 25), .8)
    head(g, 31.5, y - 9 + .4 * bob, "away")
    return g


def leap(deg, tuck=0.0):
    """Airborne. deg: body pitch, tuck: 0 stretched .. 1 legs gathered to land."""
    a = math.radians(-deg)

    def r(x, y):
        return 17 + x * math.cos(a) - y * math.sin(a), 26 + x * math.sin(a) + y * math.cos(a)

    def mix(p, q):
        return r(p[0] + (q[0] - p[0]) * tuck, p[1] + (q[1] - p[1]) * tuck)

    g = Grid()
    g.line([r(-11, 1), mix((-15, 5), (-9, 9)), mix((-21, 6), (-6, 12))], 1.6, "shade")
    g.line([r(9, 2), mix((15, 3), (13, 7)), mix((20, 1), (14, 12))], 1.5, "shade")
    g.line([r(-12, -2), r(-18, -3), r(-23, -1), r(-27, -3)], 1.5)
    g.line([r(-8, 0), r(0, .5), r(8, -.5)], 4.9)
    g.ell(*r(-8.5, .5), 5.6, 5.6)
    g.line([r(-10, 2), mix((-14, 7), (-11, 9)), mix((-20, 9), (-9, 13))], 1.8)
    g.line([r(8, 2), mix((14, 5), (11, 7)), mix((19, 4), (12, 13))], 1.7)
    g.line([r(9, -1), r(13, -4)], 3.6)
    hx, hy = r(16, -6)
    head(g, hx, hy, "away")
    return g


def crouch(low=0):
    g = Grid()
    g.line([(5, 35), (0, 35), (-5, 33), (-8, 29)], 1.5)
    g.ell(10, 32.5, 8.5, 7.2)
    g.line([(12, 32), (24, 33 + low)], 5)
    g.poly([(4, 34), (13, 34), (14, 40), (4, 40)])
    g.poly([(22, 32), (28, 32), (28, 40), (23, 40)])
    g.ell(27.5, 39, 2.6, 1.4)
    head(g, 29, 24 + low, "away")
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
    css = [f".{'t' * (len(k) == 1)}{k}{{fill:{v}}}" for k, v in T.items() if k not in ("rain", "ra", "hi")]
    css.append(".t use{animation:a .12s both}@keyframes a{0%{opacity:0}}")

    # code, typed character by character; cue[row] is when typing starts, done[row] when it runs
    ids, lines, length = {}, {}, {}
    for row, src in enumerate(CODE):
        col, out = 0, ""
        for tok in filter(None, src.split("|")):
            cls, txt = tok.split(":", 1)
            seg = ""
            for ch in txt:
                if ch != " ":
                    gid = ids.setdefault(ch, f"g{len(ids)}")
                    seg += f'<use href="#{gid}" x="{col * 60}" style="animation-delay:@{col}@s"/>'
                col += 1
            if seg:
                out += f'<g class="t{cls}">{seg}</g>'
        if out:
            lines[row], length[row] = out, col

    def base(row):
        return Y0 + row * LH

    # ---- timeline
    cue, done = {}, {}

    def type_at(row, t):
        cue[row] = t
        done[row] = t + length[row] * TYPE + .12
        return done[row]

    frames_w, cyc = 12, .66
    px_cycle = STRIDE / DUTY * PX
    cycles = 4.5
    x_peek = 604
    x_jump = x_peek - px_cycle * cycles
    air, squat = .62, .34

    type_at(SCENE, .4)
    type_at(RAIN_ON, done[SCENE] + .7)
    type_at(NEW, done[RAIN_ON] + 1.5)
    t_peek = done[NEW]
    type_at(WALK, t_peek + 1.1)
    t_walk = done[WALK]
    t_stop = t_walk + cycles * cyc
    type_at(PERCH, t_stop + .15)
    t_squat = done[PERCH]
    t_air = t_squat + squat
    t_land = t_air + air
    type_at(SIT, t_land + .45)
    t_sit = done[SIT]
    t_loop = t_sit + 1.3
    for row, c in LOOP_CUES.items():
        type_at(row, t_loop + c)

    def act(row):
        """Seconds into the loop at which the action of a line starts."""
        return done[row] - t_loop

    # ---- line being executed
    def bar(name, cues, start, length_s, extra):
        k = "".join(f"{n(100 * (c - start) / length_s)}%{{transform:translateY({r * LH}px);opacity:1}}" for r, c in cues)
        css.append(f"@keyframes {name}{{0%{{opacity:0}}{k}}}.{name}{{opacity:0;animation:{name} {n(length_s)}s {n(start)}s step-end {extra}}}")
        return (f'<g class="{name}"><g fill="{T["hi"]}"><rect x="6" y="{Y0 - 15}" width="346" height="{LH}" rx="3" opacity=".11"/>'
                f'<rect x="6" y="{Y0 - 15}" width="2" height="{LH}" opacity=".8"/></g></g>')

    body = [bar("x1", [(r, cue[r]) for r in (SCENE, RAIN_ON, NEW, WALK, PERCH, SIT)], 0, t_loop, ""),
            bar("x2", [(r, t_loop + c) for r, c in LOOP_CUES.items()], t_loop, LOOP, "infinite")]

    # ---- code; the line gives in a little when the cat lands on it
    css.append(".l{animation:d .4s ease-out}@keyframes d{30%{transform:translateY(3px)}70%{transform:translateY(-1px)}}")
    for row, txt in lines.items():
        for col in range(length[row]):
            txt = txt.replace(f"@{col}@", n(cue[row] + col * TYPE))
        hit = f' class="l" style="animation-delay:{n(t_land)}s"' if row == PERCH else ""
        body.append(f'<g{hit}><g class="t" transform="translate({X0} {base(row)}) scale({FS / 100})">{txt}</g></g>')

    # ---- cat arrives
    sit_y = base(PERCH) - 10 - 40 * PX
    gy = GROUND - 40 * PX
    css.append("@keyframes on{0%,to{opacity:1}}")

    def show(name, a, b):
        css.append(f".{name}{{opacity:0;animation:on {n(b - a)}s {n(a)}s}}")

    def sprite(g, x, y):
        return f'<g transform="translate({n(x)} {n(y)}) scale({PX})">{paths(mirror(g).rim())}</g>'

    show("v1", t_peek, t_walk)
    show("v2", t_walk, t_stop)
    show("v3", t_stop, t_squat)
    show("v4", t_squat, t_air)
    show("v5", t_land, t_land + .16)
    show("v6", t_land + .16, t_sit)
    css.append(f"@keyframes pk{{0%{{transform:translateX(66px)}}}}.pk{{animation:pk .5s {n(t_peek)}s ease-out both}}"
               f"@keyframes wx{{0%{{transform:translateX({n(x_peek - x_jump)}px)}}}}"
               f".wx{{animation:wx {n(t_stop - t_walk)}s {n(t_walk)}s linear both}}"
               f"@keyframes wk{{0%{{opacity:1}}{n(100 / frames_w)}%,to{{opacity:0}}}}"
               f".wk{{opacity:0;animation:wk {cyc}s step-end infinite}}")
    steps = "".join(f'<g class="wk" style="animation-delay:{n(t_walk + i * cyc / frames_w)}s">'
                    f"{sprite(walk(i, frames_w), x_jump, gy)}</g>" for i in range(frames_w))
    still = walk(frames_w * cycles % frames_w, frames_w)
    cat = [f'<g class="v1"><g class="pk">{sprite(walk(0, frames_w), x_peek, gy)}</g></g>',
           f'<g class="v2"><g class="wx">{steps}</g></g>',
           f'<g class="v3">{sprite(still, x_jump, gy)}</g>',
           f'<g class="v4">{sprite(crouch(2), x_jump, gy)}</g>']

    # jump: ballistic, a little higher than the line, then down onto it
    rise, top = gy - sit_y, 26
    k1, k2 = math.sqrt(rise + top), math.sqrt(top)
    kf = ""
    for i in range(13):
        q = i / 12
        h = rise + top - (k1 - (k1 + k2) * q) ** 2
        kf += f"{n(100 * q)}%{{transform:translate({n((x_jump - CAT_X) * (1 - q))}px,{n(rise - h)}px)}}"
    css.append(f"@keyframes ju{{{kf}}}.ju{{animation:ju {air}s {n(t_air)}s linear both}}")
    poses = [(0, 62, 0), (.3, 48, .1), (.52, 28, .35), (.7, 6, .7), (.86, -14, 1)]
    fly = ""
    for i, (a, deg, tuck) in enumerate(poses):
        b = poses[i + 1][0] if i + 1 < len(poses) else 1
        show(f"j{i}", t_air + a * air, t_air + b * air)
        fly += f'<g class="j{i}">{sprite(leap(deg, tuck), CAT_X, sit_y)}</g>'
    cat += [f'<g class="ju">{fly}</g>',
            f'<g class="v5">{sprite(crouch(3), CAT_X, sit_y)}</g>',
            f'<g class="v6">{sprite(crouch(), CAT_X, sit_y)}</g>']

    # ---- while loop: every pose starts when its line has been typed
    you, left, lick, ear = act(YOU), act(LEFT), act(LICK), act(EAR)
    tl = [(0, "away"), (you, "front"), (you + 1.2, "blink"), (you + 1.35, "front"), (you + 2.5, "away"),
          (left, "left"), (left + 2.2, "away"), (lick, "lick0")]
    tl += [(lick + .3 + i * .3, "lick0" if i % 2 else "lick1") for i in range(12)]
    tl += [(lick + 4, "away"), (ear, "twitch"), (ear + .13, "away"), (ear + .3, "twitch"), (ear + .43, "away"),
           (ear + 1.1, "twitch"), (ear + 1.23, "away")]

    def track(name, on):
        k, last = "", None
        for t, p in tl:
            v = int(on(p))
            if v != last:
                k += f"{n(100 * t / LOOP)}%{{opacity:{v}}}"
                last = v
        css.append(f"@keyframes {name}{{{k}to{{opacity:{int(on(tl[0][1]))}}}}}"
                   f".{name}{{animation:{name} {LOOP}s {n(t_loop)}s step-end infinite both}}")

    frames, ft = 14, .24
    t_tail = done[SWAY]
    css.append(f"@keyframes y{{0%{{opacity:1}}{n(100 / frames)}%,to{{opacity:0}}}}"
               f".y{{opacity:0;animation:y {n(frames * ft)}s step-end infinite}}"
               f".s{{animation:a .01s {n(t_sit)}s both}}")
    show("yp", 0, t_tail)
    parts = [f'<g class="yp">{paths(tail(0, frames))}</g>']
    parts += [f'<g class="y" style="animation-delay:{n(t_tail + i * ft)}s">{paths(tail(i, frames))}</g>'
              for i in range(frames)]
    for name, up in (("b0", False), ("b1", True)):
        track(name, lambda p, up=up: p.startswith("lick") == up)
        parts.append(f'<g class="{name}">{paths(sit_body(up).rim())}</g>')
    for i, look in enumerate(dict.fromkeys(p for _, p in tl)):
        track(f"h{i}", lambda p, look=look: p == look)
        parts.append(f'<g class="h{i}">{paths(sit_head(look).rim(sit_body(look.startswith("lick"))))}</g>')
    cat.append(f'<g class="s" transform="translate({CAT_X} {sit_y}) scale({PX})">{"".join(parts)}</g>')

    # ---- ground
    css.append(f"@keyframes gr{{0%{{transform:scaleX(0);opacity:0}}}}"
               f".gr{{transform-origin:{W}px 0;animation:gr .9s {n(done[SCENE])}s ease-out both}}")
    ground = f'<rect class="gr" x="250" y="{GROUND}" width="{W - 250}" height="1" fill="url(#g)"/>'

    # rain, thinner towards the code; the nearer drops leave a ripple
    css.append("@keyframes f{0%{transform:translateY(0);opacity:0}14%,78%{opacity:1}"
               "to{transform:translateY(var(--d));opacity:0}}"
               "@keyframes w{0%,1%{transform:scale(.1);opacity:0}4%{opacity:.7}30%,to{transform:scale(1);opacity:0}}"
               ".f{opacity:0;animation:f linear infinite}"
               ".w{opacity:0;animation:w ease-out infinite;transform-box:fill-box;transform-origin:center;"
               f"fill:none;stroke:{T['rain']};stroke-width:.8}}")
    rain = []
    for count, w, ln, du, op in RAIN:
        for i in range(count):
            x = 356 + 276 * ((i + rnd.random()) / count) ** .8
            L, D = rnd.uniform(*ln), rnd.uniform(*du)
            top, end = rnd.uniform(-L - 10, 50), rnd.uniform(330, 388)
            o = op * (.45 + .55 * min(1, (x - 350) / 90))
            tm = f"animation-duration:{n(D)}s;animation-delay:{n(done[RAIN_ON] + rnd.uniform(0, D))}s"
            drop = (f'<rect class="f" x="{n(x)}" y="{n(top)}" width="{w}" height="{n(L)}" '
                    f'style="--d:{n(end - top - L)}px;{tm}"/>')
            if w > 1:
                drop += f'<ellipse class="w" cx="{n(x + w / 2)}" cy="{n(end)}" rx="9" ry="2.2" style="{tm}"/>'
            rain.append(f'<g opacity="{n(o)}">{drop}</g>')

    if theme == "dark":
        print("cues", {k: round(v, 2) for k, v in cue.items()}, "walk", round(t_walk, 2), "stop", round(t_stop, 2),
              "air", round(t_air, 2), "land", round(t_land, 2), "sit", round(t_sit, 2), "loop", round(t_loop, 2))
    css.append("@media (prefers-reduced-motion:reduce){*{animation-duration:.01s!important;"
               "animation-delay:0s!important;animation-iteration-count:1!important}"
               ".f{animation:none!important;opacity:.8;transform:translateY(calc(var(--d)*.5))}"
               ".yp{animation:none!important;opacity:1}}")

    defs = "".join(f'<path id="{gid}" d="{GLYPHS[ch]}"/>' for ch, gid in ids.items())
    grad = (f'<linearGradient id="r" x2="0" y2="1"><stop stop-color="{T["rain"]}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{T["rain"]}"/></linearGradient>'
            f'<linearGradient id="g"><stop stop-color="{T["rain"]}" stop-opacity="0"/>'
            f'<stop offset=".35" stop-color="{T["rain"]}" stop-opacity=".45"/>'
            f'<stop offset="1" stop-color="{T["rain"]}" stop-opacity=".25"/></linearGradient>')
    title = ("Lines of code being typed, each one doing what it says: rain starts, a pixel cat walks in from "
             "the corner, jumps on a line, sits and watches the rain, swaying its tail, looking around "
             "and licking its paw.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">\n'
            f"<title>{title}</title>\n<style>{''.join(css)}</style>\n<defs>{grad}{defs}</defs>\n"
            f'<g fill="url(#r)" opacity="{T["ra"]}">{ground}{"".join(rain)}</g>\n' + "\n".join(body)
            + '\n<g shape-rendering="crispEdges">\n' + "\n".join(cat) + "\n</g>\n</svg>\n")


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "assets")
    for th in THEMES:
        f = out / f"hero-{th}.svg"
        f.write_text(build(th))
        print(f, f.stat().st_size)
