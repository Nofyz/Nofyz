#!/usr/bin/env python3
"""Generates assets/hero-light.svg and assets/hero-dark.svg for the Nofyz profile README.

Pixel-art gnome + dandelion, drawn by hand on a grid (ART below).
Pure SVG (CSS keyframes + SMIL), so it animates inside GitHub's <img> sandbox (no JS, no GIF).

  #  ink pixel        o  dandelion seed        e  eye

On load the pixels fall into place from the ground up, seeds pop in last,
then the gnome blinks and a few seeds detach and drift away, pixel by pixel.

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
PAD = 8               # empty cells left/right: room for seeds to drift into, art stays centered
PAD_TOP = 6
PAD_RIGHT = PAD
BUILD = 1.7           # seconds for the ground-up sweep
THEMES = {"light": "#1a03be", "dark": "#8b80ff"}

# seeds (row, col) that detach and drift away in the idle loop
DRIFTERS = [(26, 2), (21, 11), (32, 17)]


def cells():
    for r, line in enumerate(ART):
        for c, ch in enumerate(line):
            if ch != ".":
                yield r, c, ch


def build(color):
    rnd = random.Random(42)
    rows, cols = len(ART), max(len(l) for l in ART)
    W = (cols + PAD + PAD_RIGHT) * C
    H = (rows + PAD_TOP + PAD) * C
    ox, oy = PAD * C, PAD_TOP * C

    def xy(r, c):
        return ox + c * C, oy + r * C

    # entry: one CSS keyframe per fall height (4 classes), per-pixel delay inline -> small file
    def drop(x, y, t, fall):
        return f'<rect x="{x}" y="{y}" class="f{fall // C}" style="animation-delay:{t:.2f}s"/>'

    ink, seeds, eyes = [], [], []
    seed_t0 = 0.25 + BUILD
    for r, c, ch in cells():
        x, y = xy(r, c)
        if ch == "#":
            t = 0.25 + (rows - 1 - r) / rows * BUILD + rnd.uniform(0, 0.3)
            ink.append(drop(x, y, t, rnd.choice([2, 3, 4, 5]) * C))
        elif ch == "o":
            t = seed_t0 + rnd.uniform(0, 0.7)
            el = drop(x, y, t, 2 * C)
            if (r, c) in DRIFTERS:
                seeds.append((r, c, el))
            else:
                seeds.append((None, None, el))
        elif ch == "e":
            eyes.append(drop(x, y, seed_t0 + 0.9, 1 * C))

    css = [f"rect{{width:{C}px;height:{C}px;opacity:0;animation:.55s cubic-bezier(.2,.9,.3,1) both}}"]
    for k in (1, 2, 3, 4, 5):
        css.append(f".f{k}{{animation-name:f{k}}}@keyframes f{k}{{0%{{opacity:0;transform:translateY(-{k * C}px)}}"
                   f"30%{{opacity:1}}100%{{opacity:1;transform:none}}}}")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">',
           "<title>Pixel art of a little gnome in a pointy hat standing next to a dandelion. "
           "The pixels fall into place from the ground up, the gnome blinks, and seeds drift away in the wind.</title>",
           f"<style>{''.join(css)}</style>",
           f'<g fill="{color}" shape-rendering="crispEdges">']
    out += ink
    # seeds: the drifters get an idle loop that steps them across the grid, one pixel at a time
    idle0 = seed_t0 + 2.2
    for i, (r, c, el) in enumerate(seeds):
        if r is None:
            out.append(el)
            continue
        k = DRIFTERS.index((r, c))
        path, (dx, dy) = [(0, 0)], (0, 0)
        steps = random.Random(k).choices([(1, 0), (1, -1), (1, -1), (0, -1), (1, 1)], k=18)
        for sx, sy in steps:
            dx, dy = dx + sx, dy + sy
            path.append((dx, dy))
        n = len(path)
        hold = 6                                   # frames resting in place before letting go
        vals = ["0 0"] * hold + [f"{px * C} {py * C}" for px, py in path] + [f"{path[-1][0] * C} {path[-1][1] * C}"] * 4
        m = len(vals)
        times = ";".join(f"{j / m:.4f}" for j in range(m))
        step = 0.22
        dur = m * step
        opa = ["1"] * (hold + n - 5) + ["0.6", "0.35", "0.15", "0"] + ["0"] * 5
        opa = opa[:m]
        begin = idle0 + k * 2.6
        out.append(f'<g><animateTransform attributeName="transform" type="translate" calcMode="discrete" '
                   f'values="{";".join(vals)}" keyTimes="{times}" dur="{dur:.2f}s" begin="{begin:.2f}s" '
                   f'repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" calcMode="discrete" values="{";".join(opa)}" '
                   f'keyTimes="{times}" dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
                   f'{el}</g>')
    # eyes: blink every few seconds
    out.append(f'<g><animate attributeName="opacity" calcMode="discrete" values="1;0;1;1;0;1" '
               f'keyTimes="0;0.90;0.925;0.95;0.965;0.99" dur="5.5s" begin="{seed_t0 + 1.6:.2f}s" '
               f'repeatCount="indefinite"/>{"".join(eyes)}</g>')
    out.append("</g></svg>")
    return "\n".join(out)


if __name__ == "__main__":
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "assets")
    dest.mkdir(parents=True, exist_ok=True)
    for name, color in THEMES.items():
        (dest / f"hero-{name}.svg").write_text(build(color), encoding="utf-8")
        print("wrote", dest / f"hero-{name}.svg")
