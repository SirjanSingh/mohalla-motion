"""Draws a vertical 3D Reel out of small cubes with code only: Python, numpy and Pillow. No graphics card, Blender or browser.
Made for the code tool inside an AI chat, and for any computer.

  python code_reel.py sheet film.py        film-sheet.jpg: three pictures of every shot
  python code_reel.py still film.py 4.2    film-still.png: one moment, full size
  python code_reel.py final film.py        film.mp4: 1080 x 1920, 30 fps. Stops after about 100 seconds; run it again until it says DONE

film.py is the film:

  from code_reel import *
  def wait(s, u, t):                       # u goes 0 to 1 in the shot, t is seconds since the shot began
      s.sky("night"); s.ground("#3d4663")
      s.person(0, 0, turn=20, shirt="#d8443c", arms=(20 * ease(t), 0))
      s.words("AAJA", 0, 2.6, 1, height=.6, show=ease(t / .5))
      s.look((0, 1.6, -5 + u), (0, 1.2, 0))
  FILM = [(3, wait), (4, meet)]            # seconds and function, in order
  LINES = lyrics("words.txt", 42)          # optional, at the top: the user's lines as [(second in the Reel, text), ...]
  SONG, SONG_START = "song.mp3", 42        # leave out for a silent video

The world: metres, x right, y up, z away from the camera. turn=0 faces the camera, 90 faces right, 180 shows the back.
Every frame starts empty, so draw everything a shot needs from u and t only. Use rnd(number), never random.
"""
import contextlib, functools, hashlib, importlib.util, math, multiprocessing, os, re, shutil, subprocess, sys, time, unicodedata
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")  # many helpers, little memory
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, features

FPS, W, H = 30, 1080, 1920
SKIES = {  # top, middle, horizon, sunlight, shade, where the light comes from
    "night": ("#070b26", "#1b2458", "#4a4f8c", "#9fb2ff", "#4a5590", (-.5, .8, -.6)),
    "sunset": ("#3b2a6b", "#d9617a", "#ffb66b", "#ffd09a", "#8a6a9c", (.8, .5, -.5)),
    "dawn": ("#5b7fc4", "#f3b7b4", "#ffe3b8", "#ffe9cf", "#8f93bd", (-.7, .6, -.6)),
    "day": ("#2f86dc", "#7cc0f2", "#dff2ff", "#fff6e0", "#8ea6c9", (-.4, .9, -.6)),
    "storm": ("#1b2430", "#3b4a5a", "#74828c", "#c3d0dc", "#5d6b7b", (-.3, .9, -.5)),
}
SIDES = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
CORNERS = np.array([[[1, -1, -1], [1, 1, -1], [1, 1, 1], [1, -1, 1]], [[-1, -1, -1], [-1, -1, 1], [-1, 1, 1], [-1, 1, -1]],
                    [[-1, 1, -1], [-1, 1, 1], [1, 1, 1], [1, 1, -1]], [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1]],
                    [[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], [[-1, -1, -1], [-1, 1, -1], [1, 1, -1], [1, -1, -1]]], float)


FOLDER = Path(".")


def ease(x):
    """0 to 1 with a soft start and end. ease((t - 1) / .6) starts at 1 second and takes .6."""
    x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def mix(a, b, u): return a + (b - a) * u
def wave(t, speed=1, size=1): return size * math.sin(t * speed * 2 * math.pi)
def rnd(n):
    """A number from 0 to 1 that is always the same for the same n."""
    x = math.sin(n * 127.1 + 11.7) * 43758.5453; return x - math.floor(x)
def rgb(c): return np.array([int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]) if isinstance(c, str) else np.array(c, float)
def spin(yaw=0, tilt=0, roll=0):
    a, b, c = (math.radians(v) for v in (yaw, tilt, roll))
    y = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    x = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return y @ x @ z


LINES = []
def lyrics(file, start=0):
    """The user's lines from a text file, one each, as [(second in the Reel, text), ...]. A line may begin with its time
    in the song, [0:42.5] or 42.5, and start is where the Reel begins in the song. Without times the second is None.
    sheet and final then check that every line really is in the picture."""
    LINES.clear()
    path = Path(file) if Path(file).is_file() else FOLDER / file
    for row in path.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"\s*(?:\[(\d+):(\d+(?:\.\d+)?)\]|(\d+\.\d+|\d+)(?=\s))?\s*(.*\S)", row)
        if m:
            at = float(m[1]) * 60 + float(m[2]) if m[1] else float(m[3]) if m[3] else None
            LINES.append((None if at is None else round(at - start, 3), m[4]))
    return list(LINES)
def bare(text): return ["".join(c for c in w if c.isalnum() or unicodedata.category(c)[0] == "M") for w in unicodedata.normalize("NFC", text).lower().split()]


def missing(film):
    """The user's lines that are not completely in the picture while they are sung."""
    if not LINES:
        return []
    total, seen, bad = sum(round(s * FPS) for s, _ in film.FILM), [], []
    for i in range(0, total, 4):
        s = scene(film, i, W, H)[0]
        now = set()
        for text, p, show in s.signs:
            q, d = s.flat(p)
            if show > .95 and d.min() > .2 and q.min() > 0 and q[:, 0].max() < W and q[:, 1].max() < H:
                now.update(bare(text))
        seen.append((i / FPS, now))
    for n, (at, text) in enumerate(LINES):
        end = LINES[n + 1][0] if n + 1 < len(LINES) else None
        here = [w for t, w in seen if at is None or at - .5 <= t <= (total / FPS if end is None else max(end, at + .5) + .7)]
        lost = [w for w in bare(text) if w and not any(w in now for now in here)]
        if lost:
            bad.append("line %d is not fully in the picture%s. Missing: %s" % (n + 1, "" if at is None else " at %.1f s" % at, " ".join(lost)))
    return bad


def outside(full):
    """The cubes and sides of a solid shape that can be seen."""
    p = np.pad(full, 1)
    seen = np.stack([p[1:-1, 1:-1, 1:-1] & ~np.roll(p, tuple(-int(v) for v in s), (0, 1, 2))[1:-1, 1:-1, 1:-1] for s in SIDES], -1)
    at = np.argwhere(seen.any(-1))
    return at, seen[tuple(at.T)]


@functools.lru_cache(4000)
def shape(kind, w, h, d, cube):
    n = [max(1, round(v / cube)) for v in (w, h, d)]
    g = [(np.arange(k) + .5) / k * 2 - 1 for k in n]
    x, y, z = np.meshgrid(*g, indexing="ij")
    full = {"box": lambda: np.ones(n, bool), "ball": lambda: x * x + y * y + z * z <= 1.08,
            "rod": lambda: x * x + z * z <= 1.1, "cone": lambda: x * x + z * z <= (.5 - y * .5 + .06) ** 2,
            "roof": lambda: abs(x) <= .5 - y * .5 + .08}[kind]()
    at, seen = outside(full)
    size = np.array([w, h, d]) / n
    return (at + .5) * size - [w / 2, 0, d / 2], size / 2, seen


def font(text, rows):
    """A bold font that has every letter. Put a .ttf beside the film to use your own."""
    names = [str(p) for p in Path(".").glob("*.ttf")] + [str(p) for p in Path(__file__).parent.glob("*.ttf")]
    names += [str(p) for p in Path(__file__).resolve().parents[2].glob("mohalla-motion/fonts/*.ttf")]
    names += ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"]
    if any(ord(c) > 591 for c in text):
        names += [str(p) for base in ("/usr/share/fonts", "C:/Windows/Fonts") for w in ("*Devanagari*Bold*", "Lohit*", "FreeSansBold*", "Nirmala*") for p in Path(base).rglob(w)]
    for name in names:
        try:
            f = ImageFont.truetype(name, rows * 4)
            with contextlib.suppress(OSError, AttributeError, NotImplementedError):
                f.set_variation_by_axes([800])
        except OSError:
            continue
        none = f.getmask("\U0010fffe")
        if all(c.isspace() or (bytes(f.getmask(c)), f.getmask(c).size) != (bytes(none), none.size) for c in text):
            if any(0x900 <= ord(c) <= 0xdff for c in text) and not features.check("raqm"):
                sys.exit("STOPPED: this Python cannot join Hindi letters correctly. Write the words in English letters (Hinglish) instead")
            return f
    sys.exit("STOPPED: no font here has all the letters of %r. Add a .ttf beside the film, or write the words in English letters" % text)


@functools.lru_cache(200)
def letters(text, rows):
    f = font(text, rows)
    a, b, c, d = f.getbbox(text)
    im = Image.new("L", (c - a + 4, d - b + 4))
    ImageDraw.Draw(im).text((2 - a, 2 - b), text, font=f, fill=255)
    im = im.resize((max(1, round(im.width * rows / im.height)), rows), Image.Resampling.BOX)
    on = (np.asarray(im) > 105)[::-1].T
    at, seen = outside(np.repeat(on[:, :, None], 1, 2))
    return on.shape[0], at, seen


class Scene:
    def __init__(self, shot, w, h):
        self.shot, self.w, self.h = shot, w, h
        self.parts, self.lights, self.blobs, self.bits, self.signs, self.stack = [], [], [], [], [], [(np.eye(3), np.zeros(3), 1.0)]
        self.floor, self.stars, self.moons, self.fog = None, 0, [], 60
        self.sky("day"); self.look((0, 1.6, -6), (0, 1.1, 0))

    # the place
    def sky(self, name="night", fog=60):
        """night, sunset, dawn, day or storm. A smaller fog hides more of what is far away."""
        *c, sun = SKIES[name]
        self.top, self.mid, self.low, self.sun, self.shade = map(rgb, c)
        self.sun_way, self.fog, self.stars = np.array(sun) / np.linalg.norm(sun), fog, 130 if name == "night" else 0
    def ground(self, colour="#59715a", shine=0):
        """The floor at y=0. shine=1 makes it wet or water."""
        self.floor, self.shine = rgb(colour), shine
    def moon(self, x=.7, y=.25, size=.13, colour="#fff1c9"):
        """In the sky. x and y are parts of the picture from the left and the top, size is a part of its width."""
        self.moons.append((x, y, size, rgb(colour)))
    def light(self, x, y, z, colour="#ffb454", power=1):
        """A lamp's light on the things around it, with a glow."""
        r, p, k = self.stack[-1]
        self.lights.append((r @ (np.array([x, y, z]) * k) + p, rgb(colour), power))
    def look(self, eye, at, lens=50):
        """Where the camera is, what it looks at, and how much it sees (30 is close, 70 is wide)."""
        self.eye, at = np.array(eye, float), np.array(at, float)
        f = at - self.eye; f /= np.linalg.norm(f)
        r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r)
        self.cam, self.zoom = np.stack([r, np.cross(f, r), f]), self.h / 2 / math.tan(math.radians(lens) / 2)

    # building
    @contextlib.contextmanager
    def group(self, x=0, y=0, z=0, turn=0, tilt=0, roll=0, size=1):
        """with s.group(x, y, z, turn=30): everything inside moves and turns together, around that point."""
        r, p, k = self.stack[-1]
        self.stack.append((r @ spin(turn, tilt, roll), r @ (np.array([x, y, z], float) * k) + p, k * size))
        try:
            yield self
        finally:
            self.stack.pop()
    def add(self, at, half, seen, colour, glow=0, rough=.05):
        r, p, k = self.stack[-1]
        c = np.broadcast_to(rgb(colour), (len(at), 3))
        if rough:
            c = c * (1 + rough * np.sin(at @ [91.7, 57.3, 73.1])[:, None])
        self.parts.append((at @ r.T * k + p, r * (np.asarray(half) * k), r, seen, c, glow))
    def solid(self, kind, x, y, z, w, h, d, colour, cube=.12, glow=0):
        with self.group(x, y, z):
            self.add(*shape(kind, round(w, 3), round(h, 3), round(d, 3), cube), colour, glow)
    def box(self, x, y, z, w, h, d, colour, cube=.12, glow=0):
        """x and z are its middle, y its bottom. Use cube=.3 or more for big or far things. glow=1 shines."""
        self.solid("box", x, y, z, w, h, d, colour, cube, glow)
    def ball(self, x, y, z, w, h, d, colour, cube=.12, glow=0): self.solid("ball", x, y, z, w, h, d, colour, cube, glow)
    def rod(self, x, y, z, w, h, d, colour, cube=.12, glow=0): self.solid("rod", x, y, z, w, h, d, colour, cube, glow)
    def cone(self, x, y, z, w, h, d, colour, cube=.12, glow=0): self.solid("cone", x, y, z, w, h, d, colour, cube, glow)
    def roof(self, x, y, z, w, h, d, colour, cube=.12, glow=0): self.solid("roof", x, y, z, w, h, d, colour, cube, glow)
    def line(self, a, b, colour, size=.04, glow=0):
        """A thin line of cubes from a to b: a string, a pole, a branch."""
        a, b = np.array(a, float), np.array(b, float)
        n = max(2, min(200, int(np.linalg.norm(b - a) / size)))
        at = a + (b - a) * np.linspace(0, 1, n)[:, None]
        self.add(at, [size / 2] * 3, np.ones((n, 6), bool), colour, glow)
    def shadow(self, x, z, size=.5):
        r, p, k = self.stack[-1]
        self.blobs.append((r @ (np.array([x, 0, z]) * k) + p, size * k))

    # ready things
    def person(self, x, z, y=0, turn=0, shirt="#d8443c", legs="#2b3a67", skin="#b5764c", hair="#1d1514", long_hair=False,
               turban=None, dress=None, arms=(0, 0), out=(6, 6), walk=None, lean=0, nod=0, face=0, sit=False, size=1):
        """1.7 m tall. arms: left and right, 0 hangs down, 90 points forward, 175 is up. out: how far each arm goes to the side.
        walk: a number that grows, about t * 1.6. lean: body forward. nod: head down. face: head turns left or right. size=.65 is a child.
        Eyes are drawn on the front, so turn=0 looks at the camera."""
        c = .085
        step = math.sin(walk * 2 * math.pi) if walk is not None else 0
        up = abs(step) * .03
        if y < .3:
            self.shadow(x, z, .42 * size)
        with self.group(x, y - (.42 * size if sit else 0) + up, z, turn=turn, size=size):
            for i in (-1, 1):
                with self.group(i * .12, .78, 0, tilt=80 if sit else step * i * 30):
                    self.box(0, -.4 if sit else -.72, 0, .17, .4 if sit else .72, .19, skin if dress else legs, c)
                    if not sit:
                        self.box(0, -.78, -.05, .18, .1, .28, "#2a2226", c)
                    else:
                        with self.group(0, -.4, 0, tilt=-80):
                            self.box(0, -.4, 0, .17, .4, .19, skin if dress else legs, c)
                            self.box(0, -.46, -.05, .18, .1, .28, "#2a2226", c)
            with self.group(0, .76, 0, tilt=lean):
                if dress:
                    self.cone(0, -.45, 0, .8, .95, .62, dress, c)
                self.box(0, 0, 0, .46, .58, .27, dress or shirt, c)
                for i, a, o in ((-1, arms[0], out[0]), (1, arms[1], out[1])):
                    with self.group(i * .29, .54, 0, tilt=a - step * i * 24, roll=i * o):
                        self.box(0, -.34, 0, .14, .36, .16, dress or shirt, c)
                        self.box(0, -.58, 0, .13, .25, .14, skin, c)
                with self.group(0, .6, 0, turn=face, tilt=nod):
                    self.box(0, -.04, 0, .16, .1, .16, skin, c)
                    self.box(0, .04, 0, .38, .38, .36, skin, .076)
                    for i in (-1, 1):
                        self.box(i * .09, .2, -.185, .055, .075, .02, "#17110f", .08)
                    self.box(0, .1, -.185, .11, .025, .02, "#7c3b33", .08)
                    if turban:
                        self.ball(0, .32, .01, .56, .3, .52, turban, .07)
                        self.box(0, .36, -.25, .12, .16, .05, turban, .06)
                    else:
                        self.box(0, .36, .01, .43, .12, .42, hair, .076)
                        self.box(0, .13, .19, .43, .26, .09, hair, .076)
                        for i in (-1, 1):
                            self.box(i * .2, .22 if not long_hair else -.18, .07, .05, .2 if not long_hair else .58, .24, hair, .076)
                        if long_hair:
                            self.box(0, -.34, .2, .4, .5, .11, hair, .076)
    def tree(self, x, z, height=3, leaves="#4f8a4b", sway=0):
        self.shadow(x, z, height * .3)
        with self.group(x, 0, z, roll=sway):
            self.rod(0, 0, 0, .28, height * .5, .28, "#6b4630")
            self.ball(0, height * .38, 0, height * .62, height * .6, height * .62, leaves, .17)
    def house(self, x, z, w=3, h=4, d=3, colour="#c98a5e", turn=0, windows="#ffcf70", lit=1, roof=None):
        """Windows are on its front. lit from 0 to 1 turns them on. The door is dark."""
        with self.group(x, 0, z, turn=turn):
            self.box(0, 0, 0, w, h, d, colour, .3)
            if roof:
                self.roof(0, h, 0, w + .6, h * .3, d + .4, roof, .3)
            else:
                self.box(0, h, 0, w + .3, .2, d + .3, rgb(colour) * .75, .3)
            for j in range(max(1, int(h / 1.6))):
                for i in range(max(1, int(w / 1.3))):
                    self.box((i + .5 - max(1, int(w / 1.3)) / 2) * 1.25, .8 + j * 1.55, -d / 2 - .04, .55, .75, .06, rgb(windows) * (.25 + .75 * lit), .19, lit * .8)
    def lamp(self, x, z, height=3, colour="#ffb454", on=1):
        self.rod(x, 0, z, .12, height, .12, "#2b2b36"); self.box(x, height, z, .36, .36, .36, colour, .12, on)
        if on:
            self.light(x, height, z, colour, on)
    def umbrella(self, x, y, z, colour="#e0352f"):
        """y is the hand that holds it."""
        self.line((x, y - .1, z), (x, y + .95, z), "#33282a", .04); self.cone(x, y + .7, z, 1.5, .42, 1.5, colour, .1)
    def hills(self, z=45, colour="#46557d", height=9, seed=1):
        """A row of hills far behind everything."""
        for i in range(11):
            h = height * (.5 + rnd(i + seed) * .6)
            self.cone((i - 5) * 6.5 + rnd(i * 3 + seed) * 3, -.5, z + rnd(i * 7 + seed) * 8, h * 2.1, h, 6, colour, 1)
    def city(self, z=28, colour="#2c3560", seed=1, lit=.5):
        """A row of far buildings with some windows on."""
        for i in range(13):
            w, h, x = 2.4 + rnd(i + seed) * 1.6, 4 + rnd(i * 5 + seed) * 9, (i - 6) * 3.4
            self.box(x, 0, z + rnd(i * 9 + seed) * 5, w, h, 2.5, colour, .8)
            for j in range(int(h * 1.3)):
                if rnd(i * 31 + j + seed) < lit:
                    self.box(x + (rnd(i * 17 + j) - .5) * w * .7, .7 + rnd(i * 13 + j * 3) * (h - 1.5), z - .1, .35, .45, .1, "#ffd27a", .5, .7)
    def words(self, text, x, y, z, height=.5, colour="#fff3d6", edge="#2a1c33", turn=0, tilt=0, show=1, rows=20, glow=.25, width=None):
        """Real letters built from cubes, standing in the world: x is the middle, y the bottom of the line.
        show from 0 to 1 builds them from the first letter to the last. width: the widest it may be, in metres. Use rows=28 for Hindi."""
        wide, at, seen = letters(text, rows)
        c = height / rows
        if width and wide * c > width:
            c = width / wide
        gone = np.clip((show * 1.35 - at[:, 0] / wide) / .35, 0, 1)
        keep = gone > .02
        if not keep.any():
            return
        with self.group(x, y, z, turn=turn, tilt=tilt):
            p = at[keep] * [c, c, 0] + [c / 2 - wide * c / 2, c / 2, 0]
            p[:, 1] += (1 - gone[keep]) ** 2 * height * .5
            for push, col, g in ((c * 1.9, edge, 0), (0, colour, glow)):
                grow = 1.55 if push else 1
                self.add(p + [0, 0, push], [c / 2 * grow, c / 2 * grow, c * .9], seen[keep] | bool(push), col, g, 0)
            r, o, k = self.stack[-1]
            self.signs.append((text, (np.array([[-wide * c / 2, 0, 0], [wide * c / 2, 0, 0], [-wide * c / 2, rows * c, 0], [wide * c / 2, rows * c, 0]]) * k) @ r.T + o, show))
    def air(self, kind="rain", t=0, amount=1):
        """rain, snow, petals, dust or fireflies in the air around the camera."""
        self.bits.append((kind, t, amount))

    # drawing
    def flat(self, p):
        q = (p - self.eye) @ self.cam.T
        d = np.maximum(q[..., 2], .05)
        return np.stack([self.w / 2 + q[..., 0] / d * self.zoom, self.h / 2 - q[..., 1] / d * self.zoom], -1), q[..., 2]

    def back(self):
        rows = np.arange(self.h // 4) * 4 + 2
        way = self.cam.T @ np.stack([rows * 0, (self.h / 2 - rows) / self.zoom, rows * 0 + 1])
        up = way[1] / np.linalg.norm(way, axis=0)
        a, b = np.clip(up / .22, 0, 1)[:, None], np.clip((up - .22) / .5, 0, 1)[:, None]
        col = (self.low * (1 - a) + self.mid * a) * (1 - b) + self.top * b
        if self.floor is not None:
            under = up < -.0005
            far = np.where(under, self.eye[1] / np.maximum(-up, .0005), 0)[:, None]
            fog = 1 - np.exp(-(far / self.fog) ** 1.3)
            lit = self.floor * (self.shade * .75 + self.sun * .5 * self.sun_way[1])
            if self.shine:
                lit = lit * (1 - .55 * self.shine) + (self.low * .6 + self.mid * .4) * .55 * self.shine
            col = np.where(under[:, None], lit * (1 - fog) + self.low * fog, col)
        im = Image.fromarray((np.clip(col, 0, 1) * 255).astype("uint8")[:, None, :]).resize((self.w, self.h), Image.Resampling.BILINEAR)
        pen = ImageDraw.Draw(im)
        line = self.h / 2 + self.zoom * self.cam[2][1] / max(.05, math.hypot(*self.cam[2][::2]))
        for i in range(self.stars):
            y = rnd(i * 3) * self.h
            if y < line - 30:
                x, r = rnd(i * 7 + 1) * self.w, self.w / 1080 * (1 + 1.8 * rnd(i * 5))
                pen.rectangle((x - r, y - r, x + r, y + r), fill=tuple(int(v) for v in 255 * (self.top * .4 + .6 * rnd(i))))
        for x, y, size, c in self.moons:
            n = 15
            s = size * self.w / n
            for i in range(n):
                for j in range(n):
                    if (i - 7) ** 2 + (j - 7) ** 2 < 56:
                        k = .88 + .12 * rnd(i * 17 + j)
                        px, py = x * self.w + (i - 7.5) * s, y * self.h + (j - 7.5) * s
                        pen.rectangle((px, py, px + s, py + s), fill=tuple(int(v) for v in 255 * c * k))
        return im, pen

    def picture(self):
        im, pen = self.back()
        small = 6
        shine = Image.new("RGB", (self.w // small, self.h // small))
        halo = ImageDraw.Draw(shine)
        ints = lambda c: tuple(int(v) for v in np.clip(c, 0, 1) * 255)
        for x, y, size, c in self.moons:
            r = size * self.w * .75 / small
            halo.ellipse((x * self.w / small - r, y * self.h / small - r, x * self.w / small + r, y * self.h / small + r), fill=ints(c * .35))
        ring = np.stack([np.cos(np.arange(24) / 24 * 2 * np.pi), np.zeros(24), np.sin(np.arange(24) / 24 * 2 * np.pi)], -1)
        if self.floor is not None:
            for p, size in self.blobs:
                q, d = self.flat(p * [1, 0, 1] + ring * size)
                if d.min() > .3:
                    f = math.exp(-(d.mean() / self.fog) ** 1.3)
                    pen.polygon(q.ravel().tolist(), fill=ints(self.floor * self.shade * .55 * f + self.low * (1 - f)))
        for p, c, power in self.lights:
            (q, d), (g, gd) = self.flat(p), self.flat(p * [1, 0, 1] + ring * 1.7)
            if d > .3:
                r = self.zoom / d * .5 / small
                halo.ellipse((q[0] / small - r, q[1] / small - r, q[0] / small + r, q[1] / small + r), fill=ints(c * .3 * power))
            if gd.min() > .3 and self.floor is not None:
                halo.polygon((g / small).ravel().tolist(), fill=ints(c * .22 * power))
        mids, faces, cols, glows = [], [], [], []
        for at, axes, turn, seen, colour, glow in self.parts:
            for s in range(6):
                way = turn @ SIDES[s]
                centre = at + axes @ SIDES[s]
                ok = seen[:, s] & ((centre - self.eye) @ way < 0) & (((at - self.eye) @ self.cam[2]) > .25)
                if not ok.any():
                    continue
                mid = centre[ok]
                light = np.broadcast_to(self.shade * (1.02 + .2 * way[1]) + self.sun * max(0, way @ self.sun_way) * .75, mid.shape).copy()
                for p, c, power in self.lights:
                    gap = p - mid
                    d2 = (gap * gap).sum(1)
                    light += c * (power * 1.7 * np.clip(.35 + gap @ way / np.sqrt(d2 + .01), 0, 1.2) / (1 + d2 * .35))[:, None]
                mids.append(((at[ok] - self.eye) ** 2).sum(1))
                faces.append(mid[:, None] * 0 + at[ok][:, None] + CORNERS[s] @ axes.T)
                cols.append(colour[ok] * (light * (1 - glow) + glow * 1.05))
                glows.append(np.full(len(mid), glow))
        if faces:
            far, faces, cols, glows = map(np.concatenate, (mids, faces, cols, glows))
            q, d = self.flat(faces)
            ok = (d.min(1) > .1) & (q[..., 0].max(1) > 0) & (q[..., 0].min(1) < self.w) & (q[..., 1].max(1) > 0) & (q[..., 1].min(1) < self.h)
            far, q, cols, glows = far[ok], q[ok], cols[ok], glows[ok]
            fog = (1 - np.exp(-(np.sqrt(far) / self.fog) ** 1.3))[:, None]
            cols = (np.clip(cols * (1 - fog) + self.low * fog, 0, 1) * 255).astype(int)
            order = np.argsort(-far)
            points, colours, draw = q.reshape(-1, 8), cols, pen.polygon
            for p, c, g, h in zip(points[order].tolist(), colours[order].tolist(), glows[order].tolist(), (points[order] / small).tolist()):
                c = tuple(c)
                draw(p, c, c)
                if g > .3:
                    halo.polygon(h, tuple(int(v * g * .6) for v in c))
        self.weather(pen, halo, small)
        shine = shine.filter(ImageFilter.GaussianBlur(self.w / small / 45))
        return im, shine

    def weather(self, pen, halo, small):
        for kind, t, amount in self.bits:
            fall, count, colour = {"rain": (9, 420, "#b9c9ee"), "snow": (.8, 380, "#ffffff"), "petals": (.7, 150, "#ff9fbd"),
                                   "dust": (-.12, 130, "#ffe2a8"), "fireflies": (0, 60, "#ffe16b")}[kind]
            n = np.arange(int(count * amount))
            a, b, c = ((np.sin(n * k + 3.1) * 43758.5453) % 1 for k in (127.1, 311.7, 74.7))
            fwd = self.cam[2] * [1, 0, 1]
            mid = self.eye + fwd / max(.2, np.linalg.norm(fwd)) * 6
            p = np.stack([mid[0] + (a - .5) * 9, mid[1] - 4 + (b * 8 - fall * t * (.8 + .4 * c)) % 8, mid[2] + (c - .5) * 10], -1)
            if kind != "rain":
                p[:, 0] += np.sin(t * (.6 + b) * 2 + n) * .35
            if self.floor is not None:
                p = p[p[:, 1] > .02]
            q, d = self.flat(p)
            for (x, y), z, k in zip(q.tolist(), d.tolist(), b.tolist()):
                if z < .8 or not (0 < x < self.w and 0 < y < self.h):
                    continue
                r = self.zoom / z
                f = tuple(int(v * 255) for v in rgb(colour) * (.55 + .45 * k))
                if kind == "rain":
                    pen.line((x, y, x + r * .01, y - r * .22), fill=f, width=max(1, int(r * .006)))
                    continue
                r *= .014 if kind == "dust" else .024
                pen.rectangle((x - r, y - r, x + r, y + r), fill=f)
                if kind == "fireflies":
                    halo.ellipse(((x - r * 3) / small, (y - r * 3) / small, (x + r * 3) / small, (y + r * 3) / small), fill=f)


@functools.lru_cache(4)
def corners(w, h):
    y, x = np.mgrid[-1:1:h // 8 * 1j, -1:1:w // 8 * 1j]
    v = 1 - .3 * np.clip(x * x * .55 + y * y * .6 - .25, 0, 1)
    return Image.merge("RGB", [Image.fromarray((v * 255).astype("uint8")).resize((w, h), Image.Resampling.BILINEAR)] * 3)


def load(path):
    global FOLDER
    path = Path(path).resolve()
    FOLDER = path.parent
    sys.modules["code_reel"] = sys.modules[__name__]
    spec = importlib.util.spec_from_file_location("film_" + path.stem, path)
    film = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(film)
    return film


def scene(film, i, w, h):
    first = 0
    for n, (seconds, shot) in enumerate(film.FILM):
        last = first + round(seconds * FPS)
        if i < last or n == len(film.FILM) - 1:
            break
        first = last
    s = Scene(n + 1, w, h)
    shot(s, min(1, (i - first) / (last - first)), (i - first) / FPS)
    return s, n


def frame(film, i, w=W, h=H, fine=1.5, notes=None):
    """Frame number i of the film."""
    s, n = scene(film, i, int(w * fine), int(h * fine))
    if notes is not None:
        for text, p, show in s.signs:
            q, d = s.flat(p)
            q = q / [s.w, s.h]
            if show > .9 and (d.min() < .2 or q.min(0)[0] < .04 or q.max(0)[0] > .96 or q.min(0)[1] < .1 or q.max(0)[1] > .8):
                notes.add("shot %d: the words %r leave the safe part of the picture" % (n + 1, text))
            elif show > .9 and np.ptp(q[:, 1]) * H < 60:
                notes.add("shot %d: the words %r are too small to read on a phone" % (n + 1, text))
    im, shine = s.picture()
    im = ImageChops.screen(im.resize((w, h), Image.Resampling.BOX), shine.resize((w, h), Image.Resampling.BILINEAR))
    return ImageChops.multiply(im, corners(w, h))


def ffmpeg():
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return None


def part(job):
    """One second of film. Each worker makes its own file, so a stopped run loses almost nothing."""
    path, a, b, out = job
    film, tmp = load(path), out.with_suffix(".tmp.mp4")
    p = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-threads", "1",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-video_track_timescale", "15360", str(tmp)], stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(frame(film, i).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg could not write " + str(tmp))
    tmp.replace(out)
    return b - a


def final(path, budget):
    film, path = load(path), Path(path).resolve()
    if not ffmpeg():
        sys.exit("STOPPED: FFmpeg is missing. Run: pip install imageio-ffmpeg")
    total = sum(round(s * FPS) for s, _ in film.FILM)
    lost = missing(film)
    if lost:
        sys.exit("STOPPED: some of the user's words are missing.\n" + "\n".join(lost))
    # The folder's name changes with the film and this tool, so old parts are never mixed in.
    folder = path.with_name(path.stem + "-parts-" + hashlib.md5(path.read_bytes() + Path(__file__).read_bytes() + repr(LINES).encode()).hexdigest()[:8])
    folder.mkdir(exist_ok=True)
    jobs = [(str(path), a, min(a + FPS, total), folder / ("%04d.mp4" % (a // FPS))) for a in range(0, total, FPS)]
    left, began = [j for j in jobs if not j[3].exists()], time.time()
    cores = min(len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1, 4)
    while left:
        now, left = left[:cores], left[cores:]
        first = time.time()
        try:
            if cores == 1:
                part(now[0])
            else:
                with ProcessPoolExecutor(len(now), multiprocessing.get_context("spawn")) as pool:
                    list(pool.map(part, now))
        except (BrokenProcessPool, MemoryError, OSError):
            if cores == 1:
                raise
            cores //= 2
            left = [j for j in now if not j[3].exists()] + left
            print("Not enough memory, going on with %d at a time" % cores, flush=True)
            continue
        print("%d of %d seconds drawn" % (len(jobs) - len(left), len(jobs)), flush=True)
        if left and time.time() - began + (time.time() - first) > budget:
            return print("NOT FINISHED. Run the same command again to carry on.")
    (folder / "list.txt").write_text("".join("file '%s'\n" % j[3].name for j in jobs))
    out, song = path.with_suffix(".mp4"), getattr(film, "SONG", None)
    sound = []
    if song:
        song = path.parent / song
        if not song.is_file():
            sys.exit("STOPPED: the song was not found: %s" % song)
        sound = ["-ss", str(getattr(film, "SONG_START", 0)), "-i", str(song)]
    long = total / FPS
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-f", "concat", "-i", str(folder / "list.txt"), *sound, "-map", "0:v", *(["-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-af",
                    "afade=in:d=.05,afade=out:st=%.2f:d=.3,apad" % (long - .3), "-t", str(long)] if song else []), "-c:v", "copy", "-movflags", "+faststart", str(out)], check=True)
    seen = subprocess.run([ffmpeg(), "-i", str(out), "-map", "0:v", "-c", "copy", "-f", "null", "-"], capture_output=True, text=True).stderr
    count = int(seen.replace("\r", "\n").rsplit("frame=", 1)[1].split()[0])
    if count != total or "%dx%d" % (W, H) not in seen:
        sys.exit("STOPPED: the video has %d frames and should have %d" % (count, total))
    shutil.rmtree(folder)
    print("DONE: %s, %.1f seconds, %d x %d, %s, %.1f MB" % (out, long, W, H, "with the song" if song else "silent", out.stat().st_size / 1e6))


def sheet(path):
    film, notes, first, rows = load(path), set(), 0, []
    for seconds, _ in film.FILM:
        n = round(seconds * FPS)
        rows.append([first + int(n * k) for k in (.08, .5, .95)])
        first += n
    w, h, across = 270, 480, 2 if len(rows) > 3 else 1
    im = Image.new("RGB", ((w * 3 + 24) * across, (h + 30) * math.ceil(len(rows) / across)), "#15151c")
    pen = ImageDraw.Draw(im)
    for r, row in enumerate(rows):
        x, y = (w * 3 + 24) * (r % across), (h + 30) * (r // across)
        pen.text((x + 6, y + 8), "SHOT %d   %.1f to %.1f s" % (r + 1, sum(s for s, _ in film.FILM[:r]), sum(s for s, _ in film.FILM[:r + 1])), fill="white")
        for c, i in enumerate(row):
            im.paste(frame(film, i, w, h, 2, notes), (x + c * (w + 4), y + 28))
    out = Path(path).resolve().with_name(Path(path).stem + "-sheet.jpg")
    im.save(out, quality=90)
    for n in sorted(notes) + missing(film):
        print("FIX", n)
    print("DONE: %s, %.1f seconds of film" % (out, first / FPS))


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("sheet", "still", "final"):
        sys.exit(__doc__)
    what, path = sys.argv[1:3]
    if what == "sheet":
        sheet(path)
    elif what == "still":
        out = Path(path).resolve().with_name(Path(path).stem + "-still.png")
        frame(load(path), int(float(sys.argv[3] if len(sys.argv) > 3 else 1) * FPS)).save(out)
        print("DONE:", out)
    else:
        final(path, float(sys.argv[3]) if len(sys.argv) > 3 else 100)


if __name__ == "__main__":
    main()
