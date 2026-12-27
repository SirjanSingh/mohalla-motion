"""Parts for a song video with a story: people, places, weather, and shots that change on the beat. Runs inside Blender, started by reel.py.

A film file does `from movie import *` and has one function for each shot, in order:

    @shot("rain")                                   # the sky: see SKIES
    def she_waits(s):
        ground("4a4a55", wet=True)                  # build the place around 0, 0, 0
        girl = person(0, 0, top="d8433c", hair="long")
        umbrella(.3, 0, 1.2)
        def move(t, u):                             # called for every frame: t = seconds since this shot began, u = 0 to 1 through it
            girl.look(20 * u)
            return glide(u, (0, -7, 1.6), (0, 0, 1.2), (0, -4, 1.5), (0, 0, 1.3))
        return move

x is right, y goes away from the camera, z is up, 1 unit = 1 metre. The camera looks along +y. turn=0 faces the camera, 90 faces right, -90 left, 180 away.
Every shot has its own empty space, so shots never get in each other's way. Everything must come from t and u, never from what the last frame did."""
import math
import random
import time

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import stage
from stage import FPS, S, add, ball, box, cone, ease, lamp, mat, rgb, sag, wire  # noqa: F401  a film may use all of these

SHOTS, CUTS = [], S["cuts"]
VOXEL = S.get("style") == "voxel"                        # everything built from small cubes, see voxel.py
rnd = random.Random(5)

# top and low: sky colours. sun_at: (how high in degrees, from which side: 0 behind the camera, 90 right, 180 behind the scene)
SKIES = {
    "day": dict(top="2f7fd0", low="cfe9f7", sky=.75, sun="fff0d0", sun_w=3.6, sun_at=(42, -50), haze=.002, haze_c="dcecf6", glow=.6),
    "dawn": dict(top="6d86c8", low="ffd3b0", sky=.8, sun="ffc890", sun_w=3.0, sun_at=(16, 60), haze=.008, haze_c="ffd8c0", glow=.8),
    "sunset": dict(top="43448f", low="ffa468", sky=.8, sun="ffb678", sun_w=3.2, sun_at=(17, -68), haze=.009, haze_c="ffc8a0", glow=1.),
    "night": dict(top="070d2c", low="2c3a78", sky=.75, sun="8fa8ff", sun_w=1.5, sun_at=(42, -52), haze=.006, haze_c="7f8fd0", glow=1.3),
    "rain": dict(top="0a1830", low="35566e", sky=.65, sun="9cc4e0", sun_w=.8, sun_at=(50, 140), haze=.016, haze_c="86aabc", glow=1.3),
    "snow": dict(top="33507e", low="b9c9dc", sky=.7, sun="dfe9ff", sun_w=1.5, sun_at=(35, -60), haze=.012, haze_c="cfdcea", glow=1.1),
}


class Shot:
    def __init__(s, sky, fn, extra):
        s.fn, s.n, s.sky = fn, len(SHOTS), {**SKIES[sky], **extra}
        s.people, s.moving, s.cards, s.edges, s.anchor = [], [], [], [], None

    @property
    def length(s):
        return s.end - s.start


NOW = None                                               # the shot being built


def shot(name="day", /, **change):
    """Marks a function as the next shot. name: one of SKIES. Change any number of its sky: @shot("night", haze=.02)."""
    if name not in SKIES:
        raise SystemExit("There is no sky called %r. Use one of: %s" % (name, ", ".join(SKIES)))
    wrong = set(change) - set(SKIES[name])
    if wrong:
        raise SystemExit("A sky has no %s. It has: %s" % (", ".join(sorted(wrong)), ", ".join(SKIES[name])))

    def keep(fn):
        SHOTS.append(Shot(name, fn, change))
        return fn
    return keep


def seed(n):
    """Call first in a place that two shots share, so its trees and windows are the same in both."""
    rnd.seed(n)


# ---------------------------------------------------------------- groups: every prop is one thing you can move
def empty(x=0, y=0, z=0, turn=0, size=1, parent=None):
    o = bpy.data.objects.new("group", None)
    stage.col.objects.link(o)
    o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, math.radians(turn)), (size,) * 3
    o.parent = parent
    return o


def group(make, x=0, y=0, z=0, turn=0, size=1):
    """Everything that make() builds around 0, 0, 0 becomes one group. Move the group in move() with .location and .rotation_euler."""
    before = set(stage.col.objects)
    make()
    new = [o for o in stage.col.objects if o not in before and o.parent is None]
    g = empty(x, y, z, turn, size)
    for o in new:
        o.parent = g
    return g


def prop(fn):
    """Gives a builder the usual x, y, z, turn, size."""
    def made(x=0, y=0, z=0, turn=0, size=1, **k):
        return group(lambda: fn(**k), x, y, z, turn, size)
    made.__doc__, made.__name__ = fn.__doc__, fn.__name__
    return made


_BALLS = {}


def mesh(points, faces, m, smooth=False):
    """One object from lists of points and faces."""
    me = bpy.data.meshes.new("part")
    me.from_pydata(points, [], faces)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(m)
    o = bpy.data.objects.new("part", me)
    o["flat"] = .3                                       # the voxel style only shades it, and does not rebuild it
    stage.col.objects.link(o)
    return o


def many(parts, m, r=0.):
    """Lots of boxes (x, y, z, width, depth, height) as one object, which keeps Blender quick. x, y is the centre and z the bottom."""
    pts, fs = [], []
    for x, y, z, w, d, h in parts:
        k = len(pts)
        pts += [(x + a * w / 2, y + b * d / 2, z + c * h) for c in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        fs += [tuple(k + i for i in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    o = mesh(pts, fs, m)
    if r:
        e = o.modifiers.new("soft", "BEVEL")
        e.width, e.segments = r, 2
    return o


def blobs(parts, m, seg=2):
    """Lots of round lumps (x, y, z, radius) as one object: clouds, leaves, bushes, snow heaps."""
    if seg not in _BALLS:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=seg, radius=1)
        bm.verts.index_update()
        _BALLS[seg] = [tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
    vs, fs = _BALLS[seg]
    if VOXEL and max(k for *_, k in parts) < max(max(p[i] for p in parts) - min(p[i] for p in parts) for i in (0, 1, 2)) / 28:         # stars, snow and flowers: one cube each
        return many([(x, y, z - k * .8, k * 1.6, k * 1.6, k * 1.6) for x, y, z, k in parts], m)
    n = len(vs)
    o = mesh([(x + a * k, y + b * k, z + c * k) for x, y, z, k in parts for a, b, c in vs], [tuple(i + j * n for i in f) for j in range(len(parts)) for f in fs], m, True)
    del o["flat"]
    return o


def limb(a, b, r1, r2, m):
    """A rounded stick from a to b."""
    a, b = Vector(a), Vector(b)
    bm = bmesh.new()
    turn = (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, segments=16, radius1=r1, radius2=r2, depth=(b - a).length, matrix=Matrix.Translation((a + b) / 2) @ turn)
    for p, r in ((a, r1), (b, r2)):
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r, matrix=Matrix.Translation(p))
    return add(bm, m, smooth=True)


def lathe(rings, m, seg=28):
    """A round shape from (height, radius) pairs, or (height, radius across, radius deep)."""
    bm, last = bmesh.new(), None
    for ring in rings:
        z, rx, ry = ring if len(ring) == 3 else (ring[0], ring[1], ring[1])
        now = [bm.verts.new((rx * math.cos(i / seg * math.tau), ry * math.sin(i / seg * math.tau), z)) for i in range(seg)]
        if last:
            for i in range(seg):
                bm.faces.new((last[i], last[(i + 1) % seg], now[(i + 1) % seg], now[i]))
        else:
            bm.faces.new(now[::-1])
        last = now
    bm.faces.new(last)
    o = add(bm, m, smooth=True)
    o["solid"] = 1
    return o


# ---------------------------------------------------------------- people
SKIN, INK = "c98a5e", "1a1216"


class Person:
    """About 1.6 m tall. In move() call what they do in this frame; without a call they stand and breathe."""

    def __init__(s, x, y, z, turn, size, top, bottom, hair, hair_c, skin, dress, scarf):
        s.home = (x, y, z, turn)
        s.root = empty(x, y, z, turn, size)
        s.hips = empty(0, 0, .74, parent=s.root)
        s.chest = empty(0, 0, .1, parent=s.hips)
        s.head = empty(0, 0, .56, parent=s.chest)
        sk, tp, bt, hr, ink = mat(skin, .55), mat(top, .75), mat(bottom, .75), mat(hair_c, .5), mat(INK, .25)
        s._to(s.chest, lathe([(-.235, .176, .138 + .03 * VOXEL), (-.22, .18, .142 + .03 * VOXEL), (-.05, .16 + .02 * VOXEL, .13 + .03 * VOXEL), (.12, .165, .13), (.3, .175, .125), (.38, .15, .11), (.43, .07, .065), (.5, .058, .058)], tp))
        s._to(s.chest, limb((0, 0, .4), (0, 0, .5), .056, .056, sk))
        s.skirt = ()
        if dress:                                        # one skirt for standing, one for sitting
            s.skirt = lathe([(-.52, .33, .30), (-.5, .335, .305), (-.2, .24, .2), (.02, .17, .135), (.1, .155, .12)], tp), limb((0, .0, .0), (0, -.33, .0), .165, .17, tp), lathe([(-.3, .2, .13), (-.28, .205, .135), (0, .175, .15)], tp)
            s.skirt[2].location.y = -.35
            for o in s.skirt[1:]:
                s._to(s.hips, o)
            s._to(s.hips, s.skirt[0])
        if scarf:
            c = mat(scarf, .8)
            s._to(s.chest, lathe([(.34, .12, .11), (.38, .135, .125), (.44, .13, .12), (.48, .1, .095)], c))
            s._to(s.chest, limb((.07, -.12, .38), (.09, -.15, .1), .04, .045, c))
        # the head: big, so a face reads on a phone
        f = [ball(0, 0, .2, .235, sk, (1, .94, 1.04))]
        for d in (-1, 1):
            f += [ball(d * .235, .0, .18, .045, sk, (.6, 1, 1.2)), ball(d * .085, -.207, .215, .031, ink, (1, .55, 1.35)), ball(d * .085 + .009, -.224, .232, .009, mat("ffffff", .3, .6)),
                  limb((d * .05, -.215, .297), (d * .118, -.2, .3), .0085, .0085, hr), ball(d * .135, -.187, .135, .034, mat("d9705a", .7), (1, .3, .7))]
        f += [ball(0, -.227, .165, .02, sk), wire([(dx * .05, -.212 + .006 * abs(dx), .105 - .02 * (1 - dx * dx)) for dx in (-1, -.6, -.2, .2, .6, 1)], .0075, mat("6e2a26", .5))]
        s.eyes = f[2], f[7]
        if VOXEL:                                        # the face sits on the cubes, not in them
            for i, o in enumerate(f):
                if i not in (0, 1, 6):
                    o.location.y -= .03
        if hair == "turban":
            for i in range(5):
                f.append(ball(0, .015, .3 + i * .035, .25 - i * .021, hr, (1, .97, .36)))
                f[-1].rotation_euler.y = .22 * (-1) ** i
        elif hair == "cap":
            f += [ball(0, .01, .27 + .03 * VOXEL, .247, hr, (1 + .12 * VOXEL, .97 + .12 * VOXEL, .8)), ball(0, -.2, .295, .15, hr, (1, 1, .14))]
        elif hair != "none":
            f += [ball(0, .045, .262 + .02 * VOXEL, .25, hr, (1.02 + .1 * VOXEL, .96 + .06 * VOXEL, .9))]
            f += [ball(dx, -.12 - .05 * (1 - abs(dx) * 5), .39 - abs(dx) * .3 + .03 * VOXEL, .095, hr, (1.1, .8, .62 if not VOXEL else .4)) for dx in (-.13, -.04, .06, .14)]
            if hair in ("long", "plait"):
                f += [ball(0, .1, .08, .2, hr, (1.05, .62, 1.25))]
            if hair == "long":
                f += [ball(0, .125, -.12, .17, hr, (1.12, .55, 1.3)), *(limb((d * .2, .02, .25), (d * .19, .02, -.02), .055, .04, hr) for d in (-1, 1))]
            if hair == "plait":
                f += [ball(0, .19 + i * .004, -.02 - i * .085, .062 - i * .005, hr, (1, .9, 1)) for i in range(6)]
            if hair == "bun":
                f.append(ball(0, .15, .46, .115, hr))
        for o in f:
            s._to(s.head, o)
        s.arm, s.fore, s.hand, s.leg, s.shin = {}, {}, {}, {}, {}
        for k, d in (("left", 1), ("right", -1)):        # their own left is on the camera's right
            s.arm[k] = empty(d * .175, 0, .34, parent=s.chest)
            s._to(s.arm[k], limb((0, 0, 0), (d * .02, 0, -.23), .058, .048, tp))
            s.fore[k] = empty(d * .02, 0, -.23, parent=s.arm[k])
            s._to(s.fore[k], limb((0, 0, 0), (0, 0, -.17), .049, .042, tp))
            s._to(s.fore[k], ball(0, 0, -.225, .05, sk))
            s.hand[k] = empty(0, 0, -.235, parent=s.fore[k])
            s.leg[k] = empty(d * .08, 0, -.02, parent=s.hips)
            s._to(s.leg[k], limb((0, 0, 0), (0, 0, -.34), .078, .062, sk if dress else bt))
            s.shin[k] = empty(0, 0, -.34, parent=s.leg[k])
            s._to(s.shin[k], limb((0, 0, 0), (0, 0, -.29), .06, .046, sk if dress else bt))
            s._to(s.shin[k], ball(0, -.045, -.335, .066, mat("3a2620", .5), (.85, 1.6, .66)))
        NOW.people.append(s)

    @staticmethod
    def _to(p, o):
        o.parent = p

    def rest(s, t):
        """Back to standing. Called before every frame, so nothing is left over."""
        s.at(*s.home)
        s.hips.location.z, s.hips.rotation_euler, s.chest.rotation_euler, s.head.rotation_euler = .74, (0, 0, 0), (0, 0, 0), (0, 0, 0)
        s.chest.location.z = .1 + .005 * math.sin(t * 2.4 + s.home[0])
        for k, d in (("left", 1), ("right", -1)):
            s.arm[k].rotation_euler, s.fore[k].rotation_euler = (0, -d * .13, 0), (-.18, 0, 0)
            s.leg[k].rotation_euler = s.shin[k].rotation_euler = (0, 0, 0)
        s.sitting = False
        b = (t + s.home[0] * .7 + 1.1) % 2.9             # a blink now and then
        for e in s.eyes:
            e.scale.z = .15 if b < .1 else 1.35

    def dress(s):
        """Called after move(): shows the standing or the sitting skirt."""
        for i, o in enumerate(s.skirt):
            stage.hide(o, s.sitting == (i == 0))

    def at(s, x, y, z=0, turn=None):
        """Stand somewhere else in this frame."""
        s.root.location = (x, y, z)
        if turn is not None:
            s.root.rotation_euler.z = math.radians(turn)

    def walk(s, t, pace=1.):
        """Legs and arms walk. Move them forward yourself with at(): about 1.1 m a second at pace 1."""
        a = t * math.tau * .95 * pace
        for k, d in (("left", 1), ("right", -1)):
            q = a + (0 if d > 0 else math.pi)
            s.leg[k].rotation_euler.x = -.52 * math.sin(q)
            s.shin[k].rotation_euler.x = .12 + .75 * max(0, math.cos(q)) ** 1.5
            s.arm[k].rotation_euler.x, s.fore[k].rotation_euler.x = .5 * math.sin(q), -.35
        s.hips.location.z = .715 + .022 * abs(math.cos(a))
        s.chest.rotation_euler = (.05, 0, .07 * math.sin(a))

    def run(s, t):
        """Like walk, but about 3 m a second."""
        s.walk(t, 1.75)
        s.chest.rotation_euler.x = .22
        for k in s.fore:
            s.fore[k].rotation_euler.x = -1.5

    def sit(s, height=.45, swing=0.):
        """Sits on something with its top at this height above their feet. swing: legs swing, use a small number such as .2 * math.sin(t * 2)."""
        s.hips.location.z = height + .1
        s.sitting = True
        for k, d in (("left", 1), ("right", -1)):
            s.leg[k].rotation_euler.x, s.shin[k].rotation_euler.x = -1.5, 1.45 + swing * d

    def reach(s, side="right", up=90, bend=0, out=0):
        """One arm forward. up: 0 hangs down, 90 straight ahead, 150 over the head. bend: the elbow. out: away from the body."""
        d = 1 if side == "left" else -1
        s.arm[side].rotation_euler = (-math.radians(up), -d * math.radians(out + 6), 0)
        s.fore[side].rotation_euler.x = -math.radians(bend)

    def wave(s, t, side="right"):
        d = 1 if side == "left" else -1
        s.arm[side].rotation_euler = (-.25, -d * 2.45, 0)
        s.fore[side].rotation_euler = (0, -d * (.25 + .4 * math.sin(t * 9)), 0)

    def look(s, side=0, up=0, tilt=0):
        """Turns the head in degrees. side: + is the camera's right when they face the camera."""
        s.head.rotation_euler = (-math.radians(up), math.radians(tilt), math.radians(side))

    def lean(s, forward=0, side=0):
        s.chest.rotation_euler.x += math.radians(forward)
        s.chest.rotation_euler.y += math.radians(side)

    def jump(s, t, high=.35, every=.6):
        k = (t % every) / every
        s.root.location.z += high * 4 * k * (1 - k)

    def palm(s, side="right"):
        """Where that hand is right now, after the pose. Use it for a ball that is thrown and caught: ball.location = a.palm().lerp(b.palm("left"), u)."""
        bpy.context.view_layer.update()
        return s.hand[side].matrix_world.translation.copy()

    def hold(s, thing, side="right", up=0.):
        """Call once while building: the thing stays in that hand and upright for reach(up=90)."""
        thing.parent = s.hand[side]
        thing.location, thing.rotation_euler = (0, 0, 0), (math.pi / 2 + math.radians(up), 0, 0)
        return thing


def person(x=0, y=0, z=0, turn=0, size=1, top="d8433c", bottom="2f3a5c", hair="short", hair_c="1b1416", skin=SKIN, dress=False, scarf=None):
    """hair: short, long, bun, plait, turban, cap, none. hair_c is also the colour of a turban or cap. dress=True gives a long dress in the colour of top."""
    return Person(x, y, z, turn, size, top, bottom, hair, hair_c, skin, dress, scarf)


# ---------------------------------------------------------------- places
def ground(colour="6a7a4a", wet=False, size=240, z=0):
    """A floor to the horizon."""
    m = mat(colour, .28 if wet else .92, worn=.0 if wet else .22)
    if wet and not m.get("wet"):                         # puddles
        m["wet"] = 1
        n, l = m.node_tree.nodes, m.node_tree.links
        pos, noise, r = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMapRange")
        noise.inputs["Scale"].default_value = .55
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .42, .6, .05, .6
        l.new(pos.outputs["Position"], noise.inputs["Vector"])
        l.new(noise.outputs[0], r.inputs["Value"])
        l.new(r.outputs[0], n["Principled BSDF"].inputs["Roughness"])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size)
    o = add(bm, m, "ground")
    o["flat"] = .5
    o.location = (0, size * .8, z)
    return o


def water(z=0, colour="123a5c"):
    """A calm sea or lake to the horizon."""
    o = ground(colour, size=300, z=z)
    m = bpy.data.materials.new("water")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b, pos, noise, bump = n["Principled BSDF"], n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = rgb(colour), .12
    noise.inputs["Scale"].default_value, bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1.6, .35, .1
    l.new(pos.outputs["Position"], noise.inputs["Vector"])
    l.new(noise.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    o.data.materials[0] = m
    return o


@prop
def house(w=4., d=4., h=5., wall="c9743e", trim="efe0c4", shutter="2f6d72", lit=.75):
    """A small town house with its front towards the camera. lit: how many windows glow, 0 to 1."""
    r = random.Random(rnd.random())
    c, sh, dark, glow = mat(trim, .8), mat(shutter, .6), mat("1a1a26", .3), mat("ffbf66", .5, 2.6)
    f = -d / 2
    box(0, 0, 0, w, d, h, mat(wall, .88, worn=.3), .05)
    box(0, 0, h - .05, w + .25, d + .25, .22, c, .04)
    box(0, f - .02, 0, 1.05, .12, 2.15, c, .03)
    box(0, f - .07, 0, .82, .1, 2.0, sh, .02)
    box(0, f - .3, 0, 1.4, .6, .14, mat("8a8078", .9), .02)
    n = max(1, round(w / 1.7))
    for floor in range(max(1, round(h / 2.6))):
        for i in range(n):
            x, z = (i - (n - 1) / 2) * w / n, .95 + floor * 2.55
            if (floor == 0 and abs(x) < 1.1) or z + 1.2 > h:
                continue
            box(x, f - .03, z, .8, .1, 1.05, glow if r.random() < lit or (lit and floor == 1 and i == 0) else dark, 0)
            many([(x, f - .08, z - .09, 1.02, .16, .09), (x, f - .08, z + 1.03, 1.02, .16, .09), (x, f - .08, z, .05, .08, 1.05), (x, f - .08, z + .5, .8, .08, .05)], c)
            many([(x + k * .57, f - .07, z, .28, .06, 1.05) for k in (-1, 1)], sh, .01)


@prop
def city(w=60., d=20., low=4., high=16., colours=("27315c", "343a6c", "20284c", "45406e"), lit=.35, glow=2.2):
    """A block of tall buildings with small lit windows, for behind the story or to fly over. It is w wide and starts at y."""
    r = random.Random(rnd.random())
    walls, wins, x = {}, [], -w / 2
    while x < w / 2:
        bw, y = r.uniform(2.2, 4.4), 0
        while y < d:
            bd, h = r.uniform(3, 5), r.uniform(low, high)
            walls.setdefault(r.choice(colours), []).append((x + bw / 2, y + bd / 2, 0, bw - .3, bd - .4, h))
            for i in range(int(bw / .75)):
                for j in range(int(h / .95)):
                    if r.random() < lit:
                        wins.append((x + .5 + i * .75, y + .18, .5 + j * .95, .32, .06, .46))
            y += bd + r.uniform(.3, 2)
        x += bw + r.choice((.2, .3, 1.6))
    for c, p in walls.items():
        many(p, mat(c, .85))
    many(wins, mat("ffc56e", .5, glow))


@prop
def tree(h=4., leaf="4d7d3c", trunk="5a3d2a", kind="round"):
    """kind: round, pine, palm. Use leaf="f2a0b8" for a tree in flower, "d9822b" for autumn."""
    r = random.Random(rnd.random())
    if kind == "pine":
        cone(0, 0, 0, .12, .09, h * .3, mat(trunk, .9), 10)
        for i in range(4):
            cone(0, 0, h * (.2 + i * .19), h * (.24 - i * .045), .02, h * .32, mat(leaf, .85), 14)
    elif kind == "palm":
        wire([(.12 * h * (k / 8) ** 2, 0, h * k / 8) for k in range(9)], .09, mat(trunk, .9))
        for i in range(9):
            a = i / 9 * math.tau
            for k in range(6):
                q = ball(.12 * h + math.cos(a) * (.18 + k * .22), math.sin(a) * (.18 + k * .22), h + .16 - .035 * (k - 1.4) ** 2, .17, mat(leaf, .8), (1.1, .5, .16))
                q.rotation_euler.z = a
    else:
        limb((0, 0, 0), (0, 0, h * .5), .14, .09, mat(trunk, .9))
        limb((0, 0, h * .38), (h * .14, 0, h * .6), .06, .04, mat(trunk, .9))
        for tone in (0, 1):
            c = "".join("%02x" % min(255, int(int(leaf[i:i + 2], 16) * (.82 + .26 * tone))) for i in (0, 2, 4))
            blobs([(r.gauss(0, h * .13), r.gauss(0, h * .11), h * r.uniform(.55, .9), h * r.uniform(.09, .16)) for _ in range(16)], mat(c, .85))


@prop
def bush(leaf="3f6f38", flower=None, n=12):
    r = random.Random(rnd.random())
    blobs([(r.gauss(0, .28), r.gauss(0, .18), r.uniform(.12, .42), r.uniform(.14, .24)) for _ in range(n)], mat(leaf, .85))
    if flower:
        blobs([(r.gauss(0, .3), -abs(r.gauss(.2, .1)), r.uniform(.2, .62), .05) for _ in range(n)], mat(flower, .6), 1)


def meadow(colours=("f2c14e", "e86a6a", "f7f0e0"), grass="5f8f3f", w=16, near=-3, far=14, n=900):
    """Grass and small flowers across the ground."""
    r, pts = random.Random(3), []
    for _ in range(n * 3):
        x, y, h, a = r.uniform(-w / 2, w / 2), r.uniform(near, far), r.uniform(.1, .3), r.uniform(-.06, .06)
        pts += [(x - .018, y, 0), (x + .018, y, 0), (x + a, y, h)]
    mesh(pts, [(i, i + 1, i + 2) for i in range(0, len(pts), 3)], mat(grass, .85))
    for c in colours:
        blobs([(r.uniform(-w / 2, w / 2), r.uniform(near, far), r.uniform(.16, .34), r.uniform(.03, .055)) for _ in range(n // 5)], mat(c, .6), 1)


def hills(y=60, high=14, colour="4c5f8a", n=9, w=160, snow=None):
    """A line of hills far away. Use two of them, the far one paler. snow="ffffff" gives sharp peaks with white tops."""
    r = random.Random(int(y * 7))
    for i in range(n):
        x, h = (i / (n - 1) - .5) * w + r.uniform(-4, 4), high * r.uniform(.6, 1.1)
        if snow:
            k = r.uniform(.8, 1.1) * h
            cone(x, y, 0, k, 0, h, mat(colour, .95), 7)
            cone(x, y - .06, h * .7, k * .31, 0, h * .31, mat(snow, .8), 7)
        else:
            ball(x, y, 0, 1, mat(colour, .95), (w / n * 1.05, 8, h))


@prop
def street_lamp(h=3.4, light=140, colour="ffb868"):
    iron = mat("20222c", .5, metal=.5)
    limb((0, 0, 0), (0, 0, h), .05, .035, iron)
    cone(0, 0, 0, .14, .07, .3, iron)
    wire([(0, 0, h), (.2, 0, h + .16), (.5, 0, h + .1)], .025, iron)
    cone(.5, 0, h - .1, .2, .06, .16, iron)
    ball(.5, 0, h - .1, .09, mat(colour, .4, 14))
    lamp("SPOT", .5, 0, h - .22, colour, light * NOW.sky["glow"], .12, (.5, 0, 0), 125)


@prop
def bench(wood="8a5a34"):
    """Seat at .45 m."""
    many([(0, -.12 + i * .13, .41, 1.6, .11, .04) for i in range(3)] + [(0, .24, .6 + i * .15, 1.6, .04, .11) for i in range(2)], mat(wood, .7), .008)
    many([(d * .65, .05, 0, .05, .42, .41) for d in (-1, 1)] + [(d * .65, .26, .4, .05, .04, .45) for d in (-1, 1)], mat("24262e", .5, metal=.5))


@prop
def train(cars=4, body="b03a2e", band="f0d9a8", roof="3a3f4e", glow=3.):
    """Side view: the engine's front is at x = 0 and the coaches go to the left. Its roof is at 3.05 m. Slide .location.x to move it."""
    b, k, dark, win, sh = mat(body, .45), mat(band, .5), mat("1c1e28", .6), mat("ffcb7a", .4, glow), mat(roof, .6)
    for c in range(cars):
        x = -3.6 - c * 7.5
        box(x, 0, .62, 7.1, 2.3, 2.1, b, .14)
        box(x, 0, 2.62, 7.15, 2.2, .43, sh, .19)
        box(x, 0, 1.16, 7.13, 2.33, .16, k, .0)
        many([(x + (i - 2.5) * 1.02, 0, 1.55, .7, 2.34, .72) for i in range(6)], win)
        many([(x + (i - 2.5) * 1.02 + q, 0, 1.51, .05, 2.38, .8) for i in range(6) for q in (-.37, .37)] + [(x, 0, z, 6.2, 2.38, .05) for z in (1.5, 2.28)], k)
        for w in (-2.6, -1.7, 1.7, 2.6):
            for y in (-.95, .95):
                o = cone(x + w, y, .2, .37, .37, .16, dark, 20)
                o.rotation_euler.x, o.location.z = math.pi / 2, .38
        box(x, 0, .4, 6.6, 1.5, .3, dark, .02)
        if c:
            box(x + 3.75, 0, .9, .5, 1.2, 1.4, dark, .05)
        for y in (-1.6, 1.6):
            lamp("POINT", x, y, 1.6, "ffbf70", 26 * glow, .8)
    ball(0, 0, 1.5, .17, mat("fff0c8", .3, 40), (.5, 1, 1))
    for y in (-.75, .75):
        ball(-.05, y, .95, .09, mat("fff0c8", .3, 22), (.5, 1, 1))
    box(-.02, 0, 1.9, .1, 1.7, .62, mat("22304a", .15), .04)
    lamp("SPOT", .2, 0, 1.5, "ffe2a8", 2600, .1, (14, 0, .4), 42)


def track(y=0, z=0, w=80):
    """Rails that run left to right, for train()."""
    many([((i - w * .75) / 1.5, y, z, .22, 2.3, .09) for i in range(int(w * 1.5))], mat("4a3a30", .9))
    many([(0, y + d, z + .09, w, .07, .12) for d in (-.75, .75)], mat("8a8f9a", .3, metal=.9))


@prop
def auto(body="f2b50f", low="1f6b3c"):
    """An auto rickshaw, seen from the side, with its front to the right. The seat is at .72 m."""
    y, g, dark, chrome = mat(body, .4), mat(low, .4), mat("17181f", .7), mat("aab0ba", .25, metal=.9)
    box(-.35, 0, .32, 1.75, 1.2, .5, g, .1)
    box(.72, 0, .32, .5, .8, .62, g, .16)
    box(-1.05, 0, .75, .36, 1.2, .8, y, .1)
    box(-.28, 0, 1.6, 2.0, 1.3, .16, y, .08)
    for d in (-.56, .56):
        limb((.62, d * .8, .85), (.42, d, 1.62), .025, .025, y)
        limb((-.1, d, .8), (-.1, d, 1.62), .022, .022, y)
    box(-.62, 0, .66, .5, 1.05, .1, dark, .04)
    box(-.84, 0, .7, .12, 1.05, .5, dark, .04)
    box(.63, 0, .98, .03, .84, .56, mat("9fc4d4", .08), 0, 0).rotation_euler.y = -.28
    for x, d in ((.82, 0), (-.8, -.52), (-.8, .52)):
        for r, w, m in ((.27, .13, dark), (.13, .15, chrome)):
            o = cone(x, d, .27 - w / 2, r, r, w, m, 22)
            o.rotation_euler.x = math.pi / 2
    ball(.98, 0, .74, .1, mat("fff0c8", .3, 24), (.5, 1, 1))
    wire([(.5, -.3, 1.05), (.58, 0, 1.0), (.5, .3, 1.05)], .018, chrome)
    lamp("SPOT", 1.1, 0, .74, "ffe2a8", 260, .08, (6, 0, .1), 50)


@prop
def boat(body="a8442e", trim="f0d9a8"):
    """A wooden rowing boat, 2.6 m long, along x. The seat is at .3 m."""
    bm, rows = bmesh.new(), []
    for i in range(13):
        k = i / 12 * 2 - 1
        w, up = .52 * (1 - k * k) ** .55, .16 * k ** 4
        rows.append([bm.verts.new((k * 1.3, w * math.sin(a) * (1 if abs(k) < 1 else 0), up + .42 * (1 - math.cos(a) ** .8 if math.cos(a) > 0 else 1))) for a in [(j / 10 - .5) * math.pi for j in range(11)]])
    for a, b in zip(rows, rows[1:]):
        for j in range(10):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.002)
    add(bm, mat(body, .6), "hull", True)
    for d in (-1, 1):
        wire([(k / 6 - 1, 0, 0) and ((k / 6 - 1) * 1.3, d * .52 * max(0, 1 - (k / 6 - 1) ** 2) ** .55, .43 + .16 * (k / 6 - 1) ** 4) for k in range(13)], .03, mat(trim, .6))
    for x in (-.5, .45):
        box(x, 0, .26, .22, .86, .04, mat(trim, .7), .01)


@prop
def umbrella(colour="d8433c", handle=1.):
    """Stands on the end of its handle at 0. person.hold(umbrella()) puts it in a hand."""
    limb((0, 0, 0), (0, 0, handle), .012, .012, mat("d9d2c0", .4))
    bm, tip = bmesh.new(), None
    tip = bm.verts.new((0, 0, handle + .06))
    last = None
    for r, z in ((.2, .03), (.4, -.05), (.58, -.17), (.68, -.29)):
        ring = [bm.verts.new((math.cos(i / 32 * math.tau) * r * (1 - .05 * r * (i % 4 == 2)), math.sin(i / 32 * math.tau) * r * (1 - .05 * r * (i % 4 == 2)), handle + z + (.05 * r if i % 4 == 2 else 0))) for i in range(32)]
        for i in range(32):
            j = (i + 1) % 32
            bm.faces.new((tip, ring[i], ring[j]) if last is None else (last[i], ring[i], ring[j], last[j]))
        last = ring
    add(bm, mat(colour, .55), "cloth", True)


@prop
def bouquet(colours=("e8395a", "ffd0d8", "f2b035"), n=9):
    r = random.Random(2)
    cone(0, 0, -.1, .025, .1, .24, mat("f4ead4", .8), 14)
    for i in range(n):
        ball(r.gauss(0, .055), r.gauss(0, .055), .17 + r.uniform(0, .07), .047, mat(colours[i % len(colours)], .6))
    blobs([(r.gauss(0, .07), r.gauss(0, .07), .14, .035) for _ in range(6)], mat("3f7440", .7), 1)


@prop
def balloon(colour="e8395a", string=1.1):
    """Hangs above its string, whose end is at 0."""
    wire([(.03 * math.sin(i), 0, string * i / 8) for i in range(9)], .005, mat("efe6d8", .7))
    ball(0, 0, string + .26, .23, mat(colour, .18), (1, 1, 1.18))
    cone(0, 0, string - .03, .035, .01, .05, mat(colour, .3), 10)


@prop
def heart(colour="ff3b5c", glow=1.2):
    """A round red heart, 1 m wide."""
    edge = [(16 * math.sin(a) ** 3 / 32, (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 32) for a in [i / 64 * math.tau for i in range(64)]]
    bm = bmesh.new()
    for side in (-1, 1):                                 # two puffed halves
        last, tip = None, bm.verts.new((0, side * .2, .05))
        for k in (.25, .5, .7, .85, .95, 1):
            ring = [bm.verts.new((x * k, side * .2 * (1 - k * k) ** .5, .05 + (z - .05) * k)) for x, z in edge]
            for i in range(64):
                j = (i + 1) % 64
                bm.faces.new((tip, ring[i], ring[j]) if last is None else (last[i], ring[i], ring[j], last[j]))
            last = ring
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add(bm, mat(colour, .3, glow), "heart", True)


def kite(x=0, y=0, z=3, turn=0, size=1, colour="e8395a", other="f2b035"):
    def make():
        for a, b, c in (((0, -.5), (-.42, .05), colour), ((0, -.5), (.42, .05), other), ((0, .5), (-.42, .05), other), ((0, .5), (.42, .05), colour)):
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(p) for p in ((a[0], 0, a[1]), (b[0], .02, b[1]), (0, 0, .05))])
            add(bm, mat(c, .6, .15))
        wire([(.06 * math.sin(i * 1.3), 0, -.5 - i * .1) for i in range(10)], .012, mat(colour, .6))
    return group(make, x, y, z, turn, size)


def lights(a, b, drop=.6, n=12, colours=("ffd08a", "ff8f6a", "ffe6b0"), size=.07):
    """A string of glowing bulbs between two points."""
    pts = sag(a, b, drop, n + 1)
    wire(pts, .01, mat("1c1a22", .6))
    for i, p in enumerate(pts[1:-1]):
        ball(p[0], p[1], p[2] - size, size, mat(colours[i % len(colours)], .5, 7), (1, 1, 1.2))


# ---------------------------------------------------------------- sky and weather
def moon(x=0, y=70, z=20, r=9, colour="ffefc4", glow=1.15):
    m = mat(colour, .9, glow)
    if not m.get("moon"):                                # soft grey patches
        m["moon"] = 1
        n, l = m.node_tree.nodes, m.node_tree.links
        c, noise, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.2 / r, 3
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .38, .56
        d = rgb(colour)
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = tuple(v * .62 for v in d[:3]) + (1,), d
        l.new(c.outputs["Object"], noise.inputs["Vector"])
        l.new(noise.outputs[0], ramp.inputs[0])
        l.new(ramp.outputs[0], n["Principled BSDF"].inputs["Emission Color"])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=r)
    o = add(bm, m, "moon", True)
    o.location = (x, y, z)
    return o


def stars(n=500, y=120, low=0, high=110):
    r = random.Random(9)
    for k, (size, share, glow) in enumerate(((.1, .7, 3), (.2, .24, 5), (.32, .06, 8))):
        blobs([(r.uniform(-75, 75), y + r.uniform(0, 9), r.uniform(low, high), size * r.uniform(.6, 1.2)) for _ in range(int(n * share))], mat("fff2d8", .5, glow), 1)


@prop
def cloud(colour="ffffff", w=5., glow=.12):
    r = random.Random(rnd.random())
    blobs([((i / 11 - .5) * w + r.gauss(0, .15), r.gauss(0, w * .05), r.uniform(0, w * .05), w * (.07 + .11 * math.sin(i / 11 * math.pi)) * r.uniform(.8, 1.15)) for i in range(12)], mat(colour, .95, glow), 3)


def fall(kind="rain", w=9, near=-1.5, far=14, high=9, n=None, colour=None):
    """Weather that moves by itself. kind: rain, snow, petals, leaves, sparks (float up)."""
    r = random.Random(3)
    n = n or {"rain": 1500, "snow": 1100, "petals": 260, "leaves": 160, "sparks": 160}[kind]
    c = colour or {"rain": "c6dcf0", "snow": "ffffff", "petals": "f7a8bf", "leaves": "e08a2c", "sparks": "ffcf6a"}[kind]
    m = mat(c, .4 if kind == "rain" else .8, {"rain": .5, "snow": .35, "sparks": 14}.get(kind, .1))
    pairs = []
    for layer in range(3):                               # three layers at their own speed, each drawn twice so it never runs out
        pts, dots = [], []
        for _ in range(n // 3):
            x, y, z = r.uniform(-w, w), r.uniform(near, far), r.uniform(0, high)
            if kind == "rain":
                h = r.uniform(.2, .45)
                pts += [(x - .0025, y, z), (x + .0025, y, z), (x + .0025, y, z + h), (x - .0025, y, z + h)]
            elif kind in ("snow", "sparks"):
                dots.append((x, y, z, r.uniform(.012, .032)))
            else:
                e, k = Euler((r.uniform(0, 6), r.uniform(0, 6), r.uniform(0, 6))), r.uniform(.035, .07)
                pts += [tuple(Vector((x, y, z)) + e.to_matrix() @ (Vector(p) * k)) for p in ((-1, 0, 0), (0, -.6, .2), (1, 0, 0), (0, .6, .2))]
        a = blobs(dots, m, 1) if dots else mesh(pts, [(i, i + 1, i + 2, i + 3) for i in range(0, len(pts), 4)], m)
        b = a.copy()
        stage.col.objects.link(b)
        pairs.append((a, b))
    speed = {"rain": 9, "snow": .8, "petals": .7, "leaves": 1.0, "sparks": -.45}[kind]

    def go(t):
        for i, (a, b) in enumerate(pairs):
            z = -(t * speed * (1 + .22 * i)) % high
            sway = 0 if kind == "rain" else .35 * math.sin(t * .8 + i * 2)
            a.location, b.location = (sway, 0, z), (sway, 0, z - high)
    NOW.moving.append(go)


# ---------------------------------------------------------------- the words
def words(x, y, z, size=1., turn=0):
    """Puts this shot's words in the world, up to 3.75 m wide at size 1. Without this they float in front of the camera, which is always readable."""
    NOW.anchor = empty(x, y, z, turn, size)


# ---------------------------------------------------------------- camera
def glide(u, p0, q0, p1, q1, lens=35, lens1=None, blur=4.):
    """The camera goes from p0 looking at q0 to p1 looking at q1. It eases out but never stops, so the next cut does not feel stuck."""
    k = .8 * (1 - (1 - u) ** 2) + .2 * u
    return dict(at=Vector(p0).lerp(Vector(p1), k), to=Vector(q0).lerp(Vector(q1), k), lens=lens + ((lens1 or lens) - lens) * k, blur=blur)


def _build():
    global NOW, rnd
    if len(SHOTS) != len(CUTS):
        raise SystemExit("film.py has %d shots but film.json has %d cuts. Make them the same" % (len(SHOTS), len(CUTS)))
    sc, black = stage.sc, []
    for s, a, b in zip(SHOTS, CUTS, CUTS[1:] + [S["seconds"]]):
        s.start, s.end = a, b
        NOW, rnd = s, random.Random(50 + s.n)
        s.col = bpy.data.collections.new("shot %d" % (s.n + 1))
        sc.collection.children.link(s.col)
        stage.col = s.col
        k = s.sky
        s.move = s.fn(s)
        if not callable(s.move):
            raise SystemExit("Shot %d, %s: end it with `return move`" % (s.n + 1, s.fn.__name__))
        if VOXEL:
            import voxel
            voxel.shot(s.col)
        sun = lamp("SUN", 0, 0, 30, k["sun"], k["sun_w"])
        up, side = map(math.radians, k["sun_at"])
        sun.rotation_euler = Vector((-math.sin(side) * math.cos(up), math.cos(side) * math.cos(up), -math.sin(up))).to_track_quat("-Z", "Y").to_euler()
        sun.data.angle = .03
        s.fill = lamp("AREA", 0, 0, 0, "ffe6cf" if k["glow"] < .9 else "c8d2ff", 1)      # a soft light that follows the camera, so faces are never black
        s.fill.data.size, s.fill.data.use_shadow = 3, False
        if k["haze"]:
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1)
            m = bpy.data.materials.new("air")
            m.use_nodes = True
            n, l = m.node_tree.nodes, m.node_tree.links
            n.remove(n["Principled BSDF"])
            v = n.new("ShaderNodeVolumeScatter")
            v.inputs["Color"].default_value, v.inputs["Density"].default_value = rgb(k["haze_c"]), k["haze"]
            l.new(v.outputs[0], n["Material Output"].inputs["Volume"])
            o = add(bm, m, "air")
            o.location, o.scale = (0, 14, 14), (60, 60, 30)
        mine = [c for c in S.get("cards", []) if c["at"] < b - .25 and c["until"] > a + .6]
        if mine:
            s.locked = s.anchor is None
            s.anchor = s.anchor or empty()
            (m, paint), edge = stage.letter_material(), mat("0b0d1c", 1)
            for c in mine:
                c = dict(c, objects=stage.letters(c["letters"], m, (0, 0, 0)))
                top = max(o.location.z + max(p.co[1] for q in o.data.splines for p in q.points) for o, _ in c["objects"])
                for o, _ in c["objects"]:
                    o.parent = s.anchor
                    o.location.z -= top if s.locked else 0
                    if s.locked:                         # a dark edge behind each letter keeps it readable on any picture
                        o.visible_shadow = False
                        e = o.copy()
                        e.data = o.data.copy()
                        e.data.bevel_depth, e.data.extrude = o.data.bevel_depth + .035, .01
                        e.data.materials[0] = edge
                        stage.col.objects.link(e)
                        e.parent, e.location, e.rotation_euler, e.visible_shadow = o, (0, 0, -.08), (0, 0, 0), False
                        s.edges.append((e, o))
                s.cards.append(c)
            s.paint = [paint]


def play():
    """Called by reel.py after the film file: builds the shots, checks the words and draws the frames."""
    if not SHOTS:
        raise SystemExit("film.py has no shots. Mark each one with @shot(...)")
    began = time.time()
    _build()
    stage.settings(exposure=.35)
    sc = stage.sc
    w = bpy.data.worlds.new("sky")
    sc.world, w.use_nodes = w, True
    n, l = w.node_tree.nodes, w.node_tree.links
    g, sep, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .02, .5
    l.new(g.outputs["Generated"], sep.inputs[0])
    l.new(sep.outputs["Z"], ramp.inputs[0])
    l.new(ramp.outputs[0], n["Background"].inputs["Color"])
    stage.col = sc.collection
    cam = stage.camera(35, 4)
    cam.data.clip_end = 600
    state = {"on": None}

    def frame(t):
        s = next(x for x in reversed(SHOTS) if x.start <= t + 1e-4)
        if state["on"] is not s:
            state["on"] = s
            for x in SHOTS:
                x.col.hide_render = x.col.hide_viewport = x is not s
            ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = rgb(s.sky["low"]), rgb(s.sky["top"])
            n["Background"].inputs["Strength"].default_value = s.sky["sky"]
        now = t - s.start
        for p in s.people:
            p.rest(t)
        for go in s.moving:
            go(t)
        c = s.move(now, min(1, now / s.length))
        for p in s.people:
            p.dress()
        if not isinstance(c, dict):
            raise SystemExit("Shot %d, %s: move() must return glide(...)" % (s.n + 1, s.fn.__name__))
        at, to = Vector(c["at"]), Vector(c["to"])
        cam.data.lens = c.get("lens", 35) * (1 + .05 * math.exp(-now * 8) * (s.n > 0))      # a tiny push on every cut
        cam.data.dof.aperture_fstop = c.get("blur", 4.)
        stage.look(cam, at, to)
        far = (to - at).length
        rot = cam.rotation_euler.to_matrix().to_4x4()
        s.fill.matrix_world = Matrix.Translation(at) @ rot
        s.fill.data.energy = 4.5 * min(far, 14) ** 2
        if s.cards:
            if s.locked:                                 # upright in front of the camera, in the upper part Instagram leaves free
                d = far * .6
                high = 24 / cam.data.lens * d
                s.anchor.matrix_world = Matrix.Translation(at) @ rot @ Matrix.Translation((0, high * .36, -d)) @ Matrix.Rotation(-math.pi / 2, 4, "X") @ Matrix.Scale(high * .5625 * .8 / 3.75, 4)
            stage.CARDS, stage.PAINT = s.cards, s.paint
            stage.show_words(t, 1.)
            for e, o in s.edges:
                stage.hide(e, o.hide_render)

    def checks():
        print("BUILT %.0f s" % (time.time() - began), flush=True)
        bad = 0
        for s in SHOTS:
            for i, c in enumerate(s.cards):
                stage.CARDS = s.cards
                bad += not stage.words_in_frame(frame, cam, c, min(s.end, c["until"], S["seconds"]) - .2, "shot %d words %d" % (s.n + 1, i + 1))
        if bad:                                          # before any drawing, so nobody waits for nothing
            raise SystemExit("some words do not fit. See the CHECK lines")
    stage.run(frame, cam, checks)
