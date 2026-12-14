#!/usr/bin/env python3
"""Pixel-art link icons for the README (same ink colours as the gnome in gen_hero.py).

  #  ink pixel   .  transparent

Run:  python3 tools/gen_icons.py assets/icons
"""
import sys
from pathlib import Path

PX = 2                                   # screen px per pixel: 9 rows -> 18px tall icons
THEMES = {"light": "#1a03be", "dark": "#8b80ff"}

ICONS = {
    # rounded tile with "in" cut out
    "linkedin": [
        ".#######.",
        "#########",
        "##.######",
        "#########",
        "##.#...##",
        "##.#.#.##",
        "##.#.#.##",
        "#########",
        ".#######.",
    ],
    # rounded tile with "Be" cut out (a bit wider so the letters stay apart)
    "behance": [
        ".#########.",
        "###########",
        "##..##...##",
        "##.#.#.#.##",
        "##..##...##",
        "##.#.#.####",
        "##..##...##",
        "###########",
        ".#########.",
    ],
    # envelope with the flap cut out
    "email": [
        ".........",
        "#########",
        "#.#####.#",
        "##.###.##",
        "###.#.###",
        "####.####",
        "#########",
        "#########",
        ".........",
    ],
}


def svg(rows, color):
    w, h = len(rows[0]) * PX, len(rows) * PX
    d = "".join(f"M{c * PX} {r * PX}h{PX}v{PX}h-{PX}z"
                for r, line in enumerate(rows) for c, ch in enumerate(line) if ch == "#")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<path fill="{color}" shape-rendering="crispEdges" d="{d}"/></svg>\n')


if __name__ == "__main__":
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "assets/icons")
    dest.mkdir(parents=True, exist_ok=True)
    for name, rows in ICONS.items():
        assert all(len(r) == len(rows[0]) for r in rows), name
        for theme, color in THEMES.items():
            (dest / f"{name}-{theme}.svg").write_text(svg(rows, color), encoding="utf-8")
    print("wrote", len(ICONS) * len(THEMES), "icons to", dest)
