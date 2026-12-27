"""The gali without Blender or a graphics card. Code moves, lights and letters over finished pictures of the lane.
Used by gali.py. The pictures in ../lane come from scene.py in "plate" mode: one lane, three moods, three lights."""
import math
import os
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

FPS = 30
LANE = Path(__file__).resolve().parent.parent / "lane"
WALL = ((.29291, .55856), (.70709, .55856), (.70051, .44567), (.29949, .44567))        # where x -2..2, z 3..5 metres is in the pictures
# camera moves: the middle of the view and its height, as parts of the picture. All of them end on the words
END = (.5, .5, .625)
CAMERAS = {"push": (.5, .5, .97), "cup": (.55, .69, .56), "lantern": (.5, .27, .52)}
SIZE = {"still": (648, 1152), "preview": (432, 768), "final": (1080, 1920)}


def ease(u):
    u = min(1, max(0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


def to_picture():
    """A function from metres on the wall (x, z) to pixels in the picture, with the right perspective."""
    a, b = [], []
    for (x, z), (u, v) in zip(((-2, 3), (2, 3), (2, 5), (-2, 5)), WALL):
        a += [[x, z, 1, 0, 0, 0, -u * x, -u * z], [0, 0, 0, x, z, 1, -v * x, -v * z]]
        b += [u, v]
    h = np.linalg.solve(np.array(a, float), np.array(b, float))
    return lambda x, z, w, t: ((h[0] * x + h[1] * z + h[2]) / (h[6] * x + h[7] * z + 1) * w, (h[3] * x + h[4] * z + h[5]) / (h[6] * x + h[7] * z + 1) * t)


class Lane:
    def __init__(self, s):
        import letters
        self.s, self.wall = s, to_picture()
        self.pics = [Image.open(LANE / ("%s-%s.webp" % (s["mood"], k))).convert("RGB") for k in ("dark", "window", "lit")]
        self.w, self.h = self.pics[0].size
        self.colour = tuple(int(int(s["colour"][i:i + 2], 16) * .62 + warm * .33) for i, warm in ((0, 240), (2, 226), (4, 210)))      # painted wood in lamp light
        self.cards = [dict(c, parts=self.place(c["letters"], letters.fit(c["letters"]))) for c in s.get("cards") or [{"at": s["beat"], "until": s["seconds"] + 9, "letters": s["letters"]}]]
        self.lit, self.drawn = (None, None), (None, None)
        r = random.Random(3)
        self.drops = [(r.random(), r.random(), r.uniform(.018, .05), r.uniform(.9, 1.5), r.randint(26, 80)) for _ in range(260)] if s["mood"] == "rain" else []

    def place(self, lines, k):
        """Every letter as (order, middle, outlines) in metres on the wall. The same layout as the Blender scene."""
        gap, out, order = .16, [], 0
        total = k * sum(l["box"][3] - l["box"][1] for l in lines) + gap * (len(lines) - 1)
        z = 4.0 + total / 2
        for l in lines:
            x0, y0, x1, y1 = l["box"]
            groups = sorted({p["cluster"] for p in l["pieces"]})
            for i, g in enumerate(groups):
                paths = [[[((x - (x0 + x1) / 2) * k, z - (y1 - y) * k) for x, y in q] for q in p["paths"]] for p in l["pieces"] if p["cluster"] == g]
                pts = [q for p in paths for q in p[0]]
                mid = [(min(v) + max(v)) / 2 for v in zip(*pts)]
                out.append((order + i, mid, paths))
            order += len(groups)
            z -= (y1 - y0) * k + gap
        self.scale = k
        return out

    def box(self, t):
        """The part of the picture the camera sees."""
        end = max(2.4, min(self.s["seconds"] - .8, self.s["beat"] + .9))
        u, a = ease(t / end), CAMERAS[self.s["camera"]]
        x, y, tall = (p + (q - p) * u for p, q in zip(a, END))
        d = max(0, t - end * .8)
        tall *= 1 - .004 * (d if d < 8 else 8 + 3 * (1 - math.exp((8 - d) / 3)))       # a slow drift that never quite stops
        h = tall * self.h
        w = h * 9 / 16
        x = min(self.w - w / 2, max(w / 2, x * self.w + 2 * math.sin(t * 1.3) * u))
        y = min(self.h - h / 2, max(h / 2, y * self.h))
        return x - w / 2, y - h / 2, x + w / 2, y + h / 2

    def background(self, window, light):
        key = (round(window, 2), round(light, 2))
        if self.lit[0] != key:
            dark, on, lit = self.pics
            self.lit = key, Image.blend(on, lit, key[1]) if key[1] else Image.blend(dark, on, key[0])     # the wall light only comes on after the window
        return self.lit[1]

    def words(self, card, t):
        """(where, colours, mask) of the letters at this moment, drawn twice as big and made smaller for clean edges."""
        n = max(i for i, _, _ in card["parts"])
        step, left = min(.05, .3 / (1 + n)), min(1, max(0, (card["until"] - .067 - t) / .12))
        sizes = []
        for i, _, _ in card["parts"]:
            u = (t - card["at"] + .067 - i * step) / .3
            sizes.append(round(left * (0 if u <= 0 else 1 if u >= 1 else 1 + 1.9 * (u - 1) ** 3 + .9 * (u - 1) ** 2), 3))
        key = (card["at"], tuple(sizes))
        if self.drawn[0] == key:
            return self.drawn[1]
        x0, y0 = map(int, self.wall(-2.3, 5.1, self.w, self.h))
        x1, y1 = map(int, self.wall(2.3, 2.9, self.w, self.h))
        big, one = (2 * (x1 - x0), 2 * (y1 - y0)), Image.new("L", (1, 1))
        mask, draw_on = Image.new("L", big), None
        for (_, (cx, cz), paths), s in zip(card["parts"], sizes):
            if s <= .02:
                continue
            for outer, *holes in paths:
                pts = [[tuple(2 * (a - b) for a, b in zip(self.wall(cx + (x - cx) * s, cz + (z - cz) * s, self.w, self.h), (x0, y0))) for x, z in q] for q in (outer, *holes)]
                bx = [int(min(p[0] for p in pts[0])) - 1, int(min(p[1] for p in pts[0])) - 1, int(max(p[0] for p in pts[0])) + 2, int(max(p[1] for p in pts[0])) + 2]
                one = Image.new("L", (bx[2] - bx[0], bx[3] - bx[1]))          # each shape on its own, so holes never cut a neighbour
                draw_on = ImageDraw.Draw(one)
                for j, q in enumerate(pts):
                    draw_on.polygon([(a - bx[0], b - bx[1]) for a, b in q], fill=0 if j else 255)
                mask.paste(255, (bx[0], bx[1]), one)
        thick = max(4, round(12 * min(1, self.scale / .0009)))
        side = mask
        for j in range(1, thick + 1):                    # the side of the letters, seen from below
            side = ImageChops.lighter(side, ImageChops.offset(mask, 0, j))
        small = (x1 - x0, y1 - y0)
        shade = ImageChops.offset(side, 0, thick * 2).filter(ImageFilter.GaussianBlur(thick * .9)).resize(small, Image.BILINEAR)
        side, face = side.resize(small, Image.BOX), mask.resize(small, Image.BOX)
        self.drawn = key, ((x0, y0), face, side, shade)
        return self.drawn[1]

    def frame(self, t, size):
        s = self.s
        first = self.cards[0]
        on = t - (first["at"] - 1.0)                     # the window: a flicker, then steady
        window = 0 if on < 0 else (.55 if on < .07 else .12 if on < .16 else .3 + .7 * ease((on - .16) / .35))
        now = max((c for c in self.cards if c["at"] - .067 <= t), key=lambda c: c["at"], default=None)
        hit = t - first["at"]
        flash = 0 if now is None or t < now["at"] else math.exp((now["at"] - t) * 4.5) * (1 if now is first else .3)
        pic = self.background(window, (min(1, hit * 15) if hit > 0 else 0) + .7 * flash).copy()
        if now is not None and t < now["until"]:
            at, face, side, shade = self.words(now, t)
            glow = .9 + .1 * flash
            pic.paste((14, 4, 6), at, shade.point(lambda v: int(v * .85)))
            pic.paste(tuple(int(c * .4) for c in self.colour), at, side)
            pic.paste(tuple(int(c * glow + (255 - c) * .5 * flash) for c in self.colour), at, face)
        out = pic.resize(size, Image.BICUBIC, box=self.box(t))
        if self.drops:
            wet = Image.new("L", size)
            d = ImageDraw.Draw(wet)
            for x, y, long, fast, a in self.drops:
                y = (y + t * fast * 1.6) % 1.1 - .05
                d.line((x * size[0], y * size[1], x * size[0] - 2, (y + long) * size[1]), fill=a, width=max(1, size[0] // 540))
            out.paste((188, 214, 236), (0, 0), wet)
        return out

    def check(self, i):
        """The words must sit inside the part of the picture Instagram's buttons leave free."""
        c = self.cards[i]
        x0, y0, x1, y1 = self.box(min(self.s["seconds"] - 1 / FPS, c["until"] - .2))
        pts = [self.wall(x, z, self.w, self.h) for _, _, ps in c["parts"] for p in ps for x, z in p[0]]
        xs, ys = [(p[0] - x0) / (x1 - x0) for p in pts], [(p[1] - y0) / (y1 - y0) for p in pts]
        ok = min(xs) > .06 and max(xs) < .94 and min(ys) > .12 and max(ys) < .75
        return "CHECK %s %s: %.0f%% to %.0f%% across, %.0f%% to %.0f%% down" % ("line %d" % (i + 1) if "cards" in self.s else "name", "PASS" if ok else "FAIL", min(xs) * 100, max(xs) * 100, min(ys) * 100, max(ys) * 100)


def run(s, out, mode, frames=None):
    """Draws the frames as files, like scene.py, and says the same things while it works."""
    lane = Lane(s)
    for i in range(len(lane.cards)):
        yield lane.check(i)
    for f in frames or range(round(s["seconds"] * FPS)):
        path = Path(out) / ("%04d.jpg" % f)
        if not (path.exists() and path.stat().st_size):
            lane.frame(f / FPS, SIZE[mode]).save(str(path) + ".part", "JPEG", quality=97 if mode == "final" else 92)
            os.replace(str(path) + ".part", path)
        yield "FRAME %d" % f
    yield "SCENE DONE"
