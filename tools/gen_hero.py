#!/usr/bin/env python3
"""Generates assets/hero-light.svg and assets/hero-dark.svg for the Nofyz profile README.

Pixel-art gnome + dandelion, drawn by hand on a grid (ART below).
Pure SVG (CSS keyframes + SMIL), so it animates inside GitHub's <img> sandbox (no JS, no GIF).

  #  ink pixel        o  dandelion seed        e  eye

On load the pixels fall into place from the ground up and the seeds pop in last.
Then a 13 s story loops forever: the gnome blinks, takes a breath (little hop),
blows with his eyes shut, wind dashes cross the gap, every seed lets go and flies
off pixel by pixel, he hops twice, happy, and the dandelion grows back centre-out.

Edit ART and run:  python3 tools/gen_hero.py assets
"""
import random
import sys
from pathlib import Path

ART = """
................................................#........
...............................................##........
...............................................##........
..............................................###........
.............................................#####.......
.............................................#####.......
............................................######.......
............................................######.......
...........................................#######.......
..........................................########.......
..........................................########.......
.........................................#.#.#.#.#.......
........................................#.#.#.#.#.#......
........................................##.#.#.#.##......
.......................................##.#.#.#.#.#......
.......................................#..........#......
......................................#############......
......................................#..........#.......
......................................#..........#.......
......................................#..........#.......
......................................#..e..e....#.......
.....o.....o..........................#..........#.......
......................................#..####....#.......
...............o......................###....###.#.......
..........o..........................#..........###......
......o.............................#...........#..##....
..o................................##..........#....#....
.............o.....................##.........#......#...
.................o................#.#.........#......#...
........o.........................#.#.........#......#...
..o..o........o...................#..#...#...#.....#.#...
..................................#...#.#.#.#......#.#...
.................o................#....#...#.......#..#..
......o...o.......................#................#..#..
..o..............................#..#..............#..#..
..............o..................#..#..............#..##.
........o........................#..#..............#....#
...........#.....................#..#.............######.
...........#.....................#..#........#####.#.....
...........#......................###########......#.....
...........#.......................#......#.#......#.....
...........#...........##..........#......#.#......#.....
............#........##..#.........#......#.#......#.....
............#.......#....#.........#......#.#......#.....
............#......#.....#.........#......#.#......#.....
............#....##.#...#..........#......#.#......#.....
............#...#..#...#...........#......#.#......#.....
............#...#.#.....#.........#.......#.#......#.....
####........#.##.#......#.........#.......#.#......#.....
#...#.#.....#.#..#.....#..........#########.########.....
.#..##.#....##..#.....#..................................
..#...####..##.#.....#...................................
.#......###.#.#.......#..................................
..#.......####......##...................................
...##.......########.....................................
.....########............................................
""".strip("\n").splitlines()

C = 6                 # px per pixel (README shows it at native width, so edges stay crisp)
PAD = 8               # empty cells left/right: room for seeds to fly into, art stays centered
PAD_TOP = 6
BUILD = 1.7           # seconds for the ground-up sweep
THEMES = {"light": "#1a03be", "dark": "#8b80ff"}

# ---- the loop (seconds, relative to the start of each cycle) -------------------------------
LOOP = 13.0           # one full story
LOOP_START = 4.2      # first cycle starts once the build-in is done
GNOME_MIN_COL = 30    # everything right of this column belongs to the gnome
PUFF = (28, 10)       # (row, col) centre of the dandelion puff
WIND_ROWS = [22, 26, 24, 29, 32]
STEP = 0.10           # one pixel of seed travel


def cells():
    for r, line in enumerate(ART):
        for c, ch in enumerate(line):
            if ch != ".":
                yield r, c, ch


def timeline(events):
    """[(t, value), ...] in seconds -> (values, keyTimes) for a discrete SMIL loop of LOOP seconds."""
    ev = sorted(events)
    if ev[0][0] > 0:
        ev.insert(0, (0.0, ev[-1][1]))
    out, last_t = [], -1
    for t, v in ev:
        t = round(min(max(t, 0), LOOP * 0.999) / LOOP, 4)
        if out and t <= last_t:          # same instant: later event wins
            out[-1] = (out[-1][0], v)
            continue
        out.append((t, v)); last_t = t
    return ";".join(str(v) for _, v in out), ";".join(f"{t:g}" for t, _ in out)


def smil(attr, events, begin, transform=False):
    values, times = timeline(events)
    tag = "animateTransform" if transform else "animate"
    kind = ' type="translate"' if transform else ""
    return (f'<{tag} attributeName="{attr}"{kind} calcMode="discrete" values="{values}" keyTimes="{times}" '
            f'dur="{LOOP:g}s" begin="{begin:.2f}s" repeatCount="indefinite"/>')


def build(color):
    rnd = random.Random(42)
    rows, cols = len(ART), max(len(l) for l in ART)
    W = (cols + 2 * PAD) * C
    H = (rows + PAD_TOP + PAD) * C
    ox, oy = PAD * C, PAD_TOP * C
    L0 = LOOP_START

    def xy(r, c):
        return ox + c * C, oy + r * C

    # entry: one CSS keyframe per fall height, per-pixel delay inline -> small file
    def drop(x, y, t, fall):
        return f'<rect x="{x}" y="{y}" class="f{fall // C}" style="animation-delay:{t:.2f}s"/>'

    flower, gnome, seeds, eyes = [], [], [], []
    seed_t0 = 0.25 + BUILD
    for r, c, ch in cells():
        x, y = xy(r, c)
        if ch == "#":
            t = 0.25 + (rows - 1 - r) / rows * BUILD + rnd.uniform(0, 0.3)
            (gnome if c >= GNOME_MIN_COL else flower).append(drop(x, y, t, rnd.choice([2, 3, 4, 5]) * C))
        elif ch == "o":
            seeds.append((r, c, drop(x, y, seed_t0 + rnd.uniform(0, 0.7), 2 * C)))
        elif ch == "e":
            eyes.append(drop(x, y, seed_t0 + 0.9, 1 * C))

    css = [f"rect{{width:{C}px;height:{C}px;opacity:0;animation:.55s cubic-bezier(.2,.9,.3,1) both}}",
           ".w{animation:none;opacity:1}"]
    for k in (1, 2, 3, 4, 5):
        css.append(f".f{k}{{animation-name:f{k}}}@keyframes f{k}{{0%{{opacity:0;transform:translateY(-{k * C}px)}}"
                   f"30%{{opacity:1}}100%{{opacity:1;transform:none}}}}")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">',
           "<title>Pixel art of a little gnome in a pointy hat next to a dandelion. The pixels fall into place, "
           "then, on a loop, the gnome takes a breath, blows the seeds away, hops happily and the dandelion grows back.</title>",
           f"<style>{''.join(css)}</style>",
           f'<g fill="{color}" shape-rendering="crispEdges">']
    out += flower

    # ---- gnome: inhale hop, blow, double happy hop. Eyes ride along and close while blowing.
    hop = "0 -6"
    out.append("<g>" + smil("transform", [
        (0, "0 0"), (2.2, hop), (2.55, "0 0"),                    # breath in
        (6.4, hop), (6.6, "0 0"), (6.8, hop), (7.0, "0 0"),       # happy hops once the seeds are gone
    ], L0, transform=True))
    out += gnome
    out.append("<g>" + smil("opacity", [
        (0, 1), (1.0, 0), (1.12, 1),                              # blink
        (2.9, 0), (5.2, 1),                                       # eyes shut while blowing
        (8.6, 0), (8.72, 1), (11.4, 0), (11.52, 1),               # blinks
    ], L0) + "".join(eyes) + "</g>")
    out.append("</g>")

    # ---- wind: short dashes that travel from the gnome's beard to the puff, one pixel per frame
    wr = random.Random(7)
    for i, row in enumerate(WIND_ROWS):
        t0 = 3.0 + i * 0.32
        start_col, end_col = 31, 13
        x, y = xy(row, start_col)
        ev = [(0, f"0 0")]
        op = [(0, 0), (t0, 0.55)]
        for s in range(start_col - end_col + 1):
            ev.append((t0 + s * 0.055, f"{-s * C} {(-1 if s > 12 and i % 2 else 0) * C}"))
        op.append((t0 + (start_col - end_col + 1) * 0.055, 0))
        dash = "".join(f'<rect class="w" x="{x + k * C}" y="{y}"/>' for k in range(wr.choice([2, 3, 3])))
        out.append('<g opacity="0">' + smil("transform", ev, L0, transform=True) + smil("opacity", op, L0) + dash + "</g>")

    # ---- seeds: nearest to the gnome let go first, fly left pixel by pixel, fade; then regrow centre-out
    by_gnome = sorted(seeds, key=lambda s: -s[1])
    by_centre = sorted(seeds, key=lambda s: abs(s[0] - PUFF[0]) + abs(s[1] - PUFF[1]))
    for k, (r, c, el) in enumerate(by_gnome):
        sr = random.Random(100 + k)
        t_go = 3.35 + k * 0.08 + sr.uniform(0, 0.15)
        t_back = 8.9 + by_centre.index((r, c, el)) * 0.12
        dx = dy = 0
        tr = [(0, "0 0")]
        n = sr.randint(16, 24)
        step = STEP * sr.uniform(0.75, 1.5)                      # light seeds fly fast, heavy ones lag
        for s in range(1, n + 1):
            mx, my = sr.choices([(-1, 0), (-1, -1), (-1, -1), (-1, 1), (0, -1)], weights=[4, 3, 3, 1, 2])[0]
            dx, dy = dx + mx, dy + my
            tr.append((t_go + s * step, f"{dx * C} {dy * C}"))
        t_end = t_go + n * step
        tr.append((t_end + 0.05, "0 0"))                          # snap home while invisible
        op = [(0, 1), (t_end - 4 * step, 0.6), (t_end - 2 * step, 0.3), (t_end, 0),
              (t_back, 0.4), (t_back + 0.08, 1)]                  # pop back in
        out.append("<g>" + smil("transform", tr, L0, transform=True) + smil("opacity", op, L0) + el + "</g>")

    out.append("</g></svg>")
    return "\n".join(out)


# ---- the speech balloon that opens when someone clicks the gnome (README <details>) ---------
HELLO = ["HI! THANKS FOR", "STOPPING BY :)"]
TAIL_COL = 51         # balloon tail points up at the gnome's face (same 73-col canvas as the hero)
FONT = {              # 3x5 pixel font, variable width
    "A": ["010", "101", "111", "101", "101"], "B": ["110", "101", "110", "101", "110"],
    "F": ["111", "100", "110", "100", "100"], "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"], "I": ["111", "010", "010", "010", "111"],
    "K": ["101", "101", "110", "101", "101"], "N": ["1001", "1101", "1011", "1001", "1001"],
    "O": ["010", "101", "101", "101", "010"], "P": ["110", "101", "110", "100", "100"],
    "R": ["110", "101", "110", "101", "101"], "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"], "Y": ["101", "101", "010", "010", "010"],
    "!": ["1", "1", "1", "0", "1"], ":": ["0", "1", "0", "1", "0"], ")": ["10", "01", "01", "01", "10"],
    " ": ["000", "000", "000", "000", "000"],
}


def text_width(s):
    return sum(len(FONT[ch][0]) for ch in s) + len(s) - 1


def build_hello(color):
    cols = len(ART[0]) + 2 * PAD                         # 73, same width as the hero
    inner_w = max(text_width(l) for l in HELLO) + 6
    bw = inner_w + 2                                     # balloon width incl. border
    left = (cols - bw) // 2
    TAIL = ["...#",                                      # classic speech tail leaning up-right,
            "..##",                                      # towards the gnome's face
            ".#.#",
            "#..#"]
    tail_h = len(TAIL)
    top = tail_h + 1                                     # balloon top border row
    bh = 1 + 2 + 5 + 2 + 5 + 2 + 1
    rows = top + bh + 1
    W, H = cols * C, rows * C
    px = []                                              # (row, col, delay)

    # tail first (tip down to base), then the border sweeps out from it both ways
    for k, line in enumerate(TAIL):
        for j, ch in enumerate(line):
            if ch == "#":
                px.append((top - tail_h + k, TAIL_COL - 1 + j, 0.04 * k))
    border = []
    for c in range(left + 1, left + bw - 1):
        if c not in (TAIL_COL, TAIL_COL + 1):            # the tail opens into the balloon here
            border.append((top, c))
        border.append((top + bh - 1, c))
    for r in range(top + 1, top + bh - 1):
        border += [(r, left), (r, left + bw - 1)]
    for r, c in border:                                  # delay = distance travelled from the tail
        if r == top + bh - 1:                            # bottom edge closes last, from both ends inward
            d = max(TAIL_COL - left, left + bw - 1 - TAIL_COL) + bh + min(c - left, left + bw - 1 - c)
        else:
            d = abs(c - TAIL_COL) + (r - top)
        px.append((r, c, 0.15 + d * 0.008))

    # text, typed letter by letter
    t = 0.75
    for li, line in enumerate(HELLO):
        x0 = left + 1 + (inner_w - text_width(line)) // 2
        y0 = top + 1 + 2 + li * 7
        for ch in line:
            g = FONT[ch]
            for gy, bits in enumerate(g):
                for gx, b in enumerate(bits):
                    if b == "1":
                        px.append((y0 + gy, x0 + gx, t))
            x0 += len(g[0]) + 1
            t += 0.0 if ch == " " else 0.055
        t += 0.25

    # smooth easing on purpose: steps() timing freezes half-way inside an <img> in Chrome
    css = [f"rect{{width:{C}px;height:{C}px;opacity:0;animation:.3s cubic-bezier(.2,.9,.3,1) both}}",
           ".p{animation-name:p}@keyframes p{0%{opacity:0;transform:translateY(-6px)}30%{opacity:1}"
           "100%{opacity:1;transform:none}}"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">',
           "<title>Pixel speech balloon from the gnome: HI! THANKS FOR STOPPING BY :)</title>",
           f"<style>{''.join(css)}</style>",
           f'<g fill="{color}" shape-rendering="crispEdges">']
    for r, c, d in px:
        out.append(f'<rect x="{c * C}" y="{r * C}" class="p" style="animation-delay:{d:.2f}s"/>')
    out.append("</g></svg>")
    return "\n".join(out)


if __name__ == "__main__":
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "assets")
    dest.mkdir(parents=True, exist_ok=True)
    for name, color in THEMES.items():
        (dest / f"hero-{name}.svg").write_text(build(color), encoding="utf-8")
        (dest / f"hello-{name}.svg").write_text(build_hello(color), encoding="utf-8")
        print("wrote", dest / f"hero-{name}.svg", dest / f"hello-{name}.svg")
