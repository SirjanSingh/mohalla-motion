"""Turns a name into outlines Blender can build, with correct Hindi shaping. Used by gali.py."""
import json
import sys
from pathlib import Path

FONT = Path(__file__).resolve().parent.parent / "fonts" / "Baloo2.ttf"


def area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def inside(pt, poly):
    x, y, hit = pt[0], pt[1], False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


class Pen:
    """Collects closed outlines and flattens the curves."""

    def __init__(s):
        s.paths, s.cur = [], []

    def move(s, x, y, _=None):
        s.cur = [(x, y)]

    def line(s, x, y, _=None):
        s.cur.append((x, y))

    def quad(s, cx, cy, x, y, _=None):
        x0, y0 = s.cur[-1]
        for i in range(1, 9):
            t = i / 8
            s.cur.append(((1 - t) ** 2 * x0 + 2 * t * (1 - t) * cx + t * t * x, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * cy + t * t * y))

    def cubic(s, a, b, c, d, x, y, _=None):
        x0, y0 = s.cur[-1]
        for i in range(1, 11):
            t = i / 10
            u = 1 - t
            s.cur.append((u**3 * x0 + 3 * u * u * t * a + 3 * u * t * t * c + t**3 * x, u**3 * y0 + 3 * u * u * t * b + 3 * u * t * t * d + t**3 * y))

    def close(s, _=None):
        p = [q for i, q in enumerate(s.cur) if i == 0 or q != s.cur[i - 1]]
        if len(p) > 1 and p[0] == p[-1]:
            p.pop()
        if len(p) > 2:
            s.paths.append(p)
        s.cur = []


def shape_line(text):
    import uharfbuzz as hb
    font = hb.Font(hb.Face(hb.Blob.from_file_path(str(FONT))))
    font.set_variations({"wght": 800})
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    funcs = hb.DrawFuncs()
    funcs.set_move_to_func(lambda x, y, p: p.move(x, y))
    funcs.set_line_to_func(lambda x, y, p: p.line(x, y))
    funcs.set_quadratic_to_func(lambda a, b, x, y, p: p.quad(a, b, x, y))
    funcs.set_cubic_to_func(lambda a, b, c, d, x, y, p: p.cubic(a, b, c, d, x, y))
    funcs.set_close_path_func(lambda p: p.close())
    pieces, x = [], 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if info.codepoint == 0:
            raise SystemExit("The font has no letter for part of %r. Use English or Hindi letters, without emoji." % text)
        pen = Pen()
        font.draw_glyph(info.codepoint, funcs, pen)
        paths = [[(px + x + pos.x_offset, py + pos.y_offset) for px, py in p] for p in pen.paths]
        if paths:
            sign = area(max(paths, key=lambda p: abs(area(p)))) > 0
            outer = [p for p in paths if (area(p) > 0) == sign]
            holes = [p for p in paths if (area(p) > 0) != sign]
            for o in outer:                              # one piece per outer shape, so overlapping strokes never cut holes
                pieces.append({"cluster": info.cluster, "paths": [o] + [h for h in holes if inside(h[0], o)]})
        x += pos.x_advance
    return pieces


def split(name):
    """One line, or two when a longer name has a space."""
    words = name.split()
    if len(name) <= 9 or len(words) < 2:
        return [" ".join(words)]
    return min(([" ".join(words[:i]), " ".join(words[i:])] for i in range(1, len(words))), key=lambda r: max(map(len, r)))


def build(name):
    lines = []
    for t in split(name):
        ps = shape_line(t)
        xs = [x for p in ps for c in p["paths"] for x, _ in c]
        ys = [y for p in ps for c in p["paths"] for _, y in c]
        lines.append({"pieces": ps, "box": [min(xs), min(ys), max(xs), max(ys)]})
    return lines


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(json.dumps(build(sys.argv[1])), encoding="utf-8")
