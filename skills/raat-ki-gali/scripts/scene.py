"""The gali. Runs inside Blender (4.2 or newer), started by gali.py:
  blender -b --factory-startup -P scene.py -- settings.json OUT_FOLDER still|preview|final [frame,frame,...]
x is right, y goes down the lane, z is up. 1 unit = 1 metre. The name hangs on the end wall at y = 14."""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

SET, OUT, MODE = sys.argv[sys.argv.index("--") + 1:][:3]
PICK = sys.argv[sys.argv.index("--") + 4:]
S = json.load(open(SET, encoding="utf-8"))
FPS, WALL = 30, 14.0
FRAMES = round(S["seconds"] * FPS)
BEAT = S["beat"]
rnd = random.Random(S.get("seed", 7))

# ---------------------------------------------------------------- moods: change these numbers to make your own
MOODS = {
    "night": dict(top="0b1238", low="3a2a5e", sky=.55, sun="7f9bff", sun_w=.55, sun_at=(50, 0, 35), haze=.012, haze_c="8a86c8", wet=.26, lamp=1.25, glow=1.0),
    "sunset": dict(top="4a4a98", low="ff9a5c", sky=.8, sun="ffa060", sun_w=2.2, sun_at=(62, 0, -38), haze=.010, haze_c="ffb48a", wet=.6, lamp=.7, glow=.8),
    "rain": dict(top="0a1a2c", low="24465a", sky=.5, sun="86b4d8", sun_w=.4, sun_at=(40, 0, 20), haze=.022, haze_c="7ea6b8", wet=.08, lamp=1.15, glow=1.1),
}
# camera moves: (part of the move 0 to 1, camera position, point it looks at)
CAMERAS = {
    "push": [(0, (-.12, -5.2, 1.5), (.1, 14, 3.2)), (1, (0, 3.1, 2.1), (0, 14, 4.05))],
    "cup": [(0, (.30, -3.55, 1.12), (.66, -2.0, .93)), (.35, (.08, -3.3, 1.5), (.2, 4, 1.9)), (1, (0, 3.1, 2.1), (0, 14, 4.05))],
    "lantern": [(0, (.5, -1.5, 6.3), (-.2, 7, 5.3)), (1, (0, 3.1, 2.1), (0, 14, 4.05))],
}
M = MOODS[S["mood"]]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection


def rgb(h, a=1):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (a,)


def ease(u):
    u = min(1, max(0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


# ---------------------------------------------------------------- materials
_mats = {}


def mat(c, rough=.8, glow=0., worn=0., metal=0.):
    k = (c, rough, glow, worn, metal)
    if k in _mats:
        return _mats[k]
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(c)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow:
        b.inputs["Emission Color"].default_value = rgb(c)
        b.inputs["Emission Strength"].default_value = glow
    if worn:                                             # old plaster: soft patches, damp near the ground, small bumps
        pos = n.new("ShaderNodeNewGeometry")
        big, fine = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeTexNoise")
        big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = .9, 6
        fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 9, 4
        ramp = n.new("ShaderNodeValToRGB")
        d = rgb(c)
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .36, .62
        ramp.color_ramp.elements[0].color = tuple(x * (1 - worn) for x in d[:3]) + (1,)
        ramp.color_ramp.elements[1].color = tuple(min(1, x * 1.12) for x in d[:3]) + (1,)
        sep, low, mix = n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeMix")
        low.inputs["From Min"].default_value, low.inputs["From Max"].default_value = 0, 1.5
        low.inputs["To Min"].default_value, low.inputs["To Max"].default_value = .45, 1
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1
        bump = n.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .35, .03
        for a_, b_ in ((pos.outputs["Position"], big.inputs["Vector"]), (pos.outputs["Position"], fine.inputs["Vector"]), (big.outputs[0], ramp.inputs[0]),
                       (pos.outputs["Position"], sep.inputs[0]), (sep.outputs["Z"], low.inputs["Value"]), (ramp.outputs[0], mix.inputs[6]),
                       (low.outputs[0], mix.inputs[7]), (mix.outputs[2], b.inputs["Base Color"]), (fine.outputs[0], bump.inputs["Height"]),
                       (bump.outputs[0], b.inputs["Normal"])):
            l.new(a_, b_)
    _mats[k] = m
    return m


# ---------------------------------------------------------------- simple shapes
def add(bm, m, name="part", smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def box(x, y, z, w, d, h, m, r=.02, turn=0.):
    """Centre x, y; bottom z; soft edges of r."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
    if r:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, w / 3, d / 3, h / 3), segments=2, affect="EDGES", profile=.6)
    o = add(bm, m)
    o.location, o.rotation_euler = (x, y, z + h / 2), (0, 0, turn)
    return o


def ball(x, y, z, r, m, sq=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
    o = add(bm, m, smooth=True)
    o.location, o.scale = (x, y, z), sq
    return o


def cone(x, y, z, r1, r2, h, m, seg=24):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h)
    for f in bm.faces:
        f.smooth = len(f.verts) == 4
    o = add(bm, m)
    o.location = (x, y, z + h / 2)
    return o


def wire(pts, r, m):
    cu = bpy.data.curves.new("wire", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, 1
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1)
    cu.materials.append(m)
    o = bpy.data.objects.new("wire", cu)
    col.objects.link(o)
    return o


def sag(a, b, drop, n=20):
    return [tuple(Vector(a).lerp(Vector(b), i / n) - Vector((0, 0, drop * 4 * (i / n) * (1 - i / n)))) for i in range(n + 1)]


def lamp(kind, x, y, z, c, w, r=.15, aim=None, cone_deg=60):
    d = bpy.data.lights.new("lamp", kind)
    d.color, d.energy = rgb(c)[:3], w
    if kind in ("POINT", "SPOT"):
        d.shadow_soft_size = r
    if kind == "SPOT":
        d.spot_size, d.spot_blend = math.radians(cone_deg), .7
    o = bpy.data.objects.new("lamp", d)
    o.location = (x, y, z)
    if aim:
        o.rotation_euler = (Vector(aim) - Vector((x, y, z))).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(o)
    return o


WOOD, DARK, CREAM, IRON = mat("5b3423", .7), mat("121019", .9), mat("e8d3b0", .75, worn=.25), mat("1c1a22", .45, metal=.6)
LEAF = [mat(c, .7) for c in ("2f5a34", "3f7440", "274a33")]
FLOWER = [mat(c, .6) for c in ("d8346e", "f05a8a", "f2a02c")]
CLAY = mat("a8512e", .85, worn=.25)
TUFTS = {}


def tuft(x, y, z, r, n, size, mats, out=(0, 0, 0)):
    """n small folded leaves around a point. All leaves of one colour become one object, which keeps Blender quick."""
    for _ in range(n):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        c = Vector((x, y, z)) + d * r * rnd.random() ** .4
        a = (d + Vector(out) + Vector((0, 0, .3))).normalized()
        w = a.cross(Vector((rnd.random() - .5, rnd.random() - .5, rnd.random()))).normalized()
        u, k = a.cross(w), size * rnd.uniform(.7, 1.3)
        m = rnd.choice(mats)
        if m not in TUFTS:
            TUFTS[m] = bmesh.new()
        bm = TUFTS[m]
        v = [bm.verts.new(q) for q in (c, c + a * k * .5 + w * k * .33 + u * k * .12, c + a * k, c + a * k * .5 - w * k * .33 + u * k * .12)]
        bm.faces.new((v[0], v[1], v[2]))
        bm.faces.new((v[0], v[2], v[3]))


def plant(x, y, z, s=1., flowers=True):
    cone(x, y, z, .11 * s, .17 * s, .26 * s, CLAY)
    for _ in range(5):
        a, r = rnd.random() * 6.28, rnd.random() * .13 * s
        tuft(x + math.cos(a) * r, y + math.sin(a) * r, z + (.36 + rnd.random() * .22) * s, .13 * s, 34, .11 * s, LEAF)
    if flowers:
        for _ in range(4):
            a, r = rnd.random() * 6.28, (.08 + rnd.random() * .12) * s
            tuft(x + math.cos(a) * r, y + math.sin(a) * r, z + (.45 + rnd.random() * .22) * s, .04 * s, 9, .065 * s, [rnd.choice(FLOWER)])


def vine(x, y, z, w, drop, face):
    """Bougainvillea hanging from a ledge. face: which way is out of the wall."""
    for _ in range(int(46 * w)):
        u, v = rnd.random() - .5, rnd.random() ** 1.7
        p = Vector((x, y, z - v * drop * (.5 + .5 * math.cos(u * 5)))) + Vector((-face[1], face[0], 0)) * u * w + Vector((*face, 0)) * (.05 + rnd.random() * .16)
        tuft(*p, .07, 16, .085, LEAF if rnd.random() < .4 else FLOWER[:2], (*face, 0))


# ---------------------------------------------------------------- the lane
def window(side, y, z, x, w, h, shutter, lit=None):
    """A window on a side wall at x. side: -1 left, 1 right."""
    f = -side
    box(x + f * .02, y, z, .1, w, h, mat(lit, .5, 2.2 * M["glow"]) if lit else DARK, 0)
    for dy, dz, ww, hh in ((0, -.07, w + .24, .1), (0, h - .02, w + .24, .1), (-w / 2 - .05, 0, .1, h), (w / 2 + .05, 0, .1, h), (0, 0, .045, h), (0, h * .55, w, .045)):
        box(x + f * .09, y + dy, z + dz, .1, ww, hh, CREAM, .012)
    for s_ in (-1, 1):
        o = box(x + f * .2, y + s_ * (w / 2 + .24), z, .05, w * .5, h, shutter, .012, turn=s_ * f * -.55)
        for i in range(5):
            b = box(o.location.x + f * .03, o.location.y, z + h * (.1 + i * .18), .03, w * .38, .05, shutter, 0, turn=s_ * f * -.55)
            b.rotation_euler.y = .5
    box(x + f * .28, y, z + h + .16, .6, w + .7, .07, CREAM, .02)


def side_house(side, y0, y1, h, wall, shutter, seed):
    r = random.Random(seed)
    x, f, d, yc = side * 2.45, -side, y1 - y0, (y0 + y1) / 2
    m = mat(wall, .88, worn=.38)
    box(x + side * 2, yc, 0, 4, d - .04, h, m, .05)
    box(x + side * 1.93, yc, 0, 4, d, .5, mat("6a5148", .9, worn=.35), .04)
    box(x + side * 1.8, yc, h - .12, 4, d + .1, .22, CREAM, .05)
    box(x + side * 1.88, yc, 3.05, 4, d + .02, .14, CREAM, .03)
    n = 1 if d < 3.6 else 2
    for i in range(n):
        y = y0 + d * (i + .5) / n
        glow = "ffb45a" if r.random() < .3 else None
        window(side, y, 3.9, x, .85, 1.25, shutter, glow)
        if h > 7:
            window(side, y, 6.0, x, .8, 1.0, shutter, None)
    dy = y0 + d * (.3 if r.random() < .5 else .68)              # door
    box(x, dy, 0, .12, 1.2, 2.35, CREAM, .03)
    box(x + f * .06, dy, .02, .1, .96, 2.15, mat(r.choice(("2c5a60", "7a3a2a", "3c4f7a")), .6, worn=.2), .02)
    box(x + f * .12, dy, .05, .04, .03, 2.1, DARK, 0)
    for s_ in (-1, 1):
        for z in (.3, 1.2):
            box(x + f * .12, dy + s_ * .24, z, .04, .32, .7, mat("8a5a3a", .6), .015)
    box(x + f * .2, dy, 0, .6, 1.35, .14, mat("77706c", .9, worn=.3), .03)
    by = y0 + d * .5                                            # balcony
    if y1 < 13 and r.random() < .75:                             # none beside the end wall: it would cover the name
        box(x + f * .4, by, 3.2, .85, min(d - .5, 2.6), .1, CREAM, .02)
        L = min(d - .6, 2.5)
        for i in range(int(L / .16) + 1):
            box(x + f * .78, by - L / 2 + i * .16, 3.3, .025, .025, .6, IRON, 0)
        box(x + f * .78, by, 3.88, .05, L + .05, .05, WOOD, .01)
        for k in range(2):
            plant(x + f * .6, by + (k - .5) * L * .7, 3.3, .9)
        vine(x + f * .82, by, 3.35, L * .6, 1.1, (f, 0))
    wire([(x + f * .07, y1 - .15, 0), (x + f * .07, y1 - .15, h)], .035, IRON)


def ground():
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=15)
    m = bpy.data.materials.new("stones")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    pos, vor, edge, noise = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeTexVoronoi"), n.new("ShaderNodeTexVoronoi"), n.new("ShaderNodeTexNoise")
    edge.feature = "DISTANCE_TO_EDGE"
    for v in (vor, edge):
        v.inputs["Scale"].default_value = 2.6
        v.inputs["Randomness"].default_value = .55
        l.new(pos.outputs["Position"], v.inputs["Vector"])
    noise.inputs["Scale"].default_value = .7
    l.new(pos.outputs["Position"], noise.inputs["Vector"])
    ramp, tone, wet, bump = n.new("ShaderNodeValToRGB"), n.new("ShaderNodeValToRGB"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeBump")
    ramp.color_ramp.elements[1].position = .09
    tone.color_ramp.elements[0].color, tone.color_ramp.elements[1].color = rgb("4a4450"), rgb("7a6e70")
    mix = n.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = .85
    wet.inputs["From Min"].default_value, wet.inputs["From Max"].default_value = .42, .6
    wet.inputs["To Min"].default_value, wet.inputs["To Max"].default_value = M["wet"], min(.85, M["wet"] + .4)
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .5, .04
    for a_, b_ in ((edge.outputs["Distance"], ramp.inputs[0]), (vor.outputs["Color"], tone.inputs[0]), (tone.outputs[0], mix.inputs[6]), (ramp.outputs[0], mix.inputs[7]),
                   (mix.outputs[2], b.inputs["Base Color"]), (noise.outputs[0], wet.inputs["Value"]), (wet.outputs[0], b.inputs["Roughness"]),
                   (ramp.outputs[0], bump.inputs["Height"]), (bump.outputs[0], b.inputs["Normal"])):
        l.new(a_, b_)
    o = add(bm, m, "ground")
    o.location.y = 5


BULBS = []


def lantern_string(y, z0, z1, n, colours, drop=.55):
    pts = sag((-2.4, y, z0), (2.4, y + .5, z1), drop, n + 1)
    wire(pts, .012, IRON)
    for i, p in enumerate(pts[1:-1]):
        c = colours[i % len(colours)]
        ball(p[0], p[1], p[2] - .2, .125, mat(c, .5, 3.2 * M["lamp"]), (1, 1, 1.25))
        cone(p[0], p[1], p[2] - .07, .06, .05, .05, WOOD, 12)
    BULBS.append(lamp("POINT", 0, y + .2, (z0 + z1) / 2 - .9, "ffb066", 32 * M["lamp"], .8))


def end_house():
    y = WALL
    wall = mat("b4413a", .9, worn=.3)
    box(0, y + 2, 0, 6.4, 4, 8.6, wall, .05)
    box(0, y + 1.9, 0, 6.5, 4, .55, mat("6a5148", .9, worn=.35), .04)
    box(0, y + 1.75, 8.45, 6.8, 4.2, .28, CREAM, .06)
    box(0, y + 1.9, 2.72, 6.5, 4, .13, CREAM, .03)
    # door, steps
    box(0, y - .02, 0, 1.75, .14, 2.45, CREAM, .04)
    box(0, y - .08, .1, 1.4, .1, 2.2, mat("23555c", .55, worn=.25), .02)
    box(0, y - .14, .1, .04, .04, 2.2, DARK, 0)
    for s_ in (-1, 1):
        for z in (.35, 1.05, 1.7):
            box(s_ * .35, y - .14, z, .46, .04, .5, mat("2f6d72", .5), .02)
        plant(s_ * 1.25, y - .5, 0, 1.35)
        plant(s_ * 1.7, y - .75, 0, 1.0)
    for i in range(3):
        box(0, y - .3 - i * .28, 0, 2.0 + i * .3, .6, .3 - i * .1, mat("77706c", .9, worn=.3), .03)
    # the window that lights up
    w, h, z = 1.15, 1.45, 5.75
    pane = box(0, y - .01, z, w, .06, h, mat("ffc46a", .5, .001), 0)
    pane.data.materials[0] = pane.data.materials[0].copy()
    curtain = mat("c8542c", .8)
    for s_ in (-1, 1):
        box(s_ * w * .42, y - .05, z, .17, .04, h, curtain, .015)
    for dx, dz, ww, hh in ((0, -.09, w + .34, .13), (0, h - .02, w + .34, .13), (-w / 2 - .07, 0, .14, h), (w / 2 + .07, 0, .14, h), (0, 0, .05, h), (0, h * .58, w, .05)):
        box(dx, y - .1, z + dz, ww, .12, hh, CREAM, .015)
    sh = mat("2f7f7c", .6, worn=.2)
    for s_ in (-1, 1):
        o = box(s_ * (w / 2 + .42), y - .2, z, .62, .05, h, sh, .015, turn=s_ * .3)
        for i in range(8):
            b = box(o.location.x, y - .235, z + .1 + i * .165, .48, .03, .06, sh, 0, turn=s_ * .3)
            b.rotation_euler.x = .5
    box(0, y - .3, z + h + .2, w + 1.0, .75, .08, CREAM, .02)
    box(0, y - .32, z - .42, w + .9, .62, .1, CREAM, .02)
    for i in (-1, 0, 1):
        plant(i * .62, y - .42, z - .32, .72)
    vine(0, y - .6, z - .35, 1.9, .42, (0, -1))
    for s_ in (-1, 1):
        vine(s_ * 2.15, y - .02, 8.3, .9, 2.6, (0, -1))
    return pane.data.materials[0].node_tree.nodes["Principled BSDF"]


def chai_table():
    x, y = .72, -2.0
    cone(x, y, .74, .40, .40, .05, WOOD, 32)
    cone(x, y, 0, .05, .05, .75, WOOD, 12)
    cone(x, y, 0, .24, .06, .07, WOOD, 20)
    glass = mat("b8763a", .12)
    cone(x - .06, y - .1, .79, .042, .058, .125, glass)
    cone(x - .06, y - .1, .914, .06, .06, .012, mat("e8d9c0", .15))
    cone(x - .06, y - .1, .9135, .05, .05, .0135, mat("a8642c", .2))
    cone(x + .15, y + .05, .79, .10, .12, .16, mat("8f9299", .3, metal=.9))                      # kettle
    ball(x + .15, y + .05, .95, .118, mat("8f9299", .3, metal=.9), (1, 1, .5))
    ball(x + .15, y + .05, 1.02, .02, WOOD)
    wire(sag((x + .05, y + .05, .98), (x + .25, y + .05, .98), -.12), .009, WOOD)
    wire([(x + .06, y + .02, .87), (x - .02, y, .93), (x - .035, y - .01, .97)], .015, mat("8f9299", .3, metal=.9))
    cone(x - .2, y + .13, .79, .035, .04, .02, CLAY)
    ball(x - .2, y + .13, .835, .014, mat("ffc060", .5, 14), (.8, .8, 1.9))
    lamp("POINT", x - .2, y + .05, .98, "ffa04a", 1.6 * M["lamp"], .04)
    cone(x + .1, y + .62, 0, .17, .15, .46, mat("a03c30", .7), 28)                               # stool


def cat(x, y):
    m = mat("15121c", .7)
    ball(x, y, .17, .15, m, (.8, 1.1, 1.15))
    ball(x, y - .08, .39, .1, m, (1, .9, .9))
    for s_ in (-1, 1):
        cone(x + s_ * .055, y - .07, .44, .035, .004, .08, m, 4)
        ball(x + s_ * .037, y - .163, .4, .014, mat("ffd25a", .4, 3))
    wire([(x + .08, y + .12, .05), (x + .22, y + .08, .05), (x + .29, y - .04, .07), (x + .26, y - .14, .1)], .024, m)


def street_lamp(x, y):
    f = -1 if x > 0 else 1
    wire([(x, y, 3.5), (x + f * .3, y, 3.72), (x + f * .55, y, 3.62)], .022, IRON)
    cone(x + f * .55, y, 3.42, .2, .05, .16, IRON)
    ball(x + f * .55, y, 3.41, .075, mat("ffd08a", .4, 16 * M["lamp"]))
    lamp("SPOT", x + f * .55, y, 3.22, "ffb868", 260 * M["lamp"], .1, (x + f * .8, y, 0), 118)


# ---------------------------------------------------------------- the name
def letters(lines):
    """Fits the name into 3.75 x 1.55 m on the wall. Every letter is its own object, so it can pop in."""
    W, H, gap = 3.75, 1.55 if len(lines) == 1 else 1.75, .16
    hs = [l["box"][3] - l["box"][1] for l in lines]
    k = min(W / max(l["box"][2] - l["box"][0] for l in lines), (H - gap * (len(lines) - 1)) / sum(hs), 1.35 / max(hs))
    total = k * sum(hs) + gap * (len(lines) - 1)
    m = bpy.data.materials.new("name")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(S["colour"])
    b.inputs["Emission Color"].default_value = rgb(S["colour"])
    b.inputs["Roughness"].default_value = .45
    out, z = [], 4.0 + total / 2
    for l in lines:
        x0, y0, x1, y1 = l["box"]
        groups = sorted({p["cluster"] for p in l["pieces"]})
        first = max((i for _, i in out), default=-1) + 1
        for p in l["pieces"]:
            same = [q for r in l["pieces"] if r["cluster"] == p["cluster"] for q in r["paths"][0]]      # strokes of one letter move together
            xs, ys = [q[0] for q in same], [q[1] for q in same]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            cu = bpy.data.curves.new("letter", "CURVE")
            cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.bevel_resolution = "2D", "BOTH", .06, .012, 2
            for path in p["paths"]:
                sp = cu.splines.new("POLY")
                sp.points.add(len(path) - 1)
                for a_, q in zip(sp.points, path):
                    a_.co = ((q[0] - cx) * k, (q[1] - cy) * k, 0, 1)
                sp.use_cyclic_u = True
            cu.materials.append(m)
            o = bpy.data.objects.new("letter", cu)
            col.objects.link(o)
            o.rotation_euler.x = math.pi / 2
            o.location = ((cx - (x0 + x1) / 2) * k, WALL - .1, z - (y1 - cy) * k)
            out.append((o, first + groups.index(p["cluster"])))
        z -= (y1 - y0) * k + gap
    return out, b


# ---------------------------------------------------------------- build everything
def world():
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    bg = n["Background"]
    g, sep, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = rgb(M["low"]), rgb(M["top"])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .05, .55
    l.new(g.outputs["Generated"], sep.inputs[0])
    l.new(sep.outputs["Z"], ramp.inputs[0])
    l.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = M["sky"]
    bm = bmesh.new()                                     # air: a box of thin haze, so lamps have a glow around them
    bmesh.ops.create_cube(bm, size=1)
    m = bpy.data.materials.new("air")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.remove(n["Principled BSDF"])
    v = n.new("ShaderNodeVolumeScatter")
    v.inputs["Color"].default_value, v.inputs["Density"].default_value = rgb(M["haze_c"]), M["haze"]
    l.new(v.outputs[0], n["Material Output"].inputs["Volume"])
    o = add(bm, m, "air")
    o.location, o.scale = (0, 4, 5), (12, 24, 11)


def rain():
    bm, r = bmesh.new(), random.Random(3)
    for _ in range(1500):
        x, y, z, h = r.uniform(-2.6, 2.6), r.uniform(-4.5, 13), r.uniform(0, 12), r.uniform(.18, .4)
        a = [bm.verts.new(p) for p in ((x - .0014, y, z), (x + .0014, y, z), (x + .0014, y, z + h), (x - .0014, y, z + h))]
        bm.faces.new(a)
    a = add(bm, mat("bcd6ec", .2, .45), "rain")
    b = a.copy()
    col.objects.link(b)
    return a, b


world()
ground()
C = ["3f6f86", "c9853a", "8a4a6a", "5a7a58", "b8603e", "46608e", "c79a52", "7a4258"]
T = [mat(c, .6, worn=.2) for c in ("a83e34", "2f6d72", "d09a3c", "38577e")]
for side, ys in ((-1, (-6.5, -2.4, 1.6, 5.4, 9.6, 14)), (1, (-6.5, -3.0, .8, 5.0, 8.9, 14))):
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        j = i + (4 if side > 0 else 0)
        side_house(side, a, b, (7.4, 8.6, 6.6, 8.2, 7.7)[(i + (side > 0) * 2) % 5], C[j % 8], T[(j * 3 + 1) % 4], j + 11)
pane = end_house()
WARM = ("ffd9a0", "ffb45c", "ff8f6a")
for args in ((.6, 5.5, 5.9), (4.2, 6.3, 5.8), (8.2, 6.9, 6.9)):
    lantern_string(*args, 9, WARM)
for y, z0, z1 in ((-1, 6.4, 7.0), (2.4, 7.1, 6.5), (6.3, 6.2, 7.4)):
    wire(sag((-2.5, y, z0), (2.5, y + 1.6, z1), .4), .012, IRON)
chai_table()
cat(-1.0, 6.2)
street_lamp(-2.42, 1.2)
street_lamp(2.42, 7.3)
lamp("SPOT", 0, 9.6, 6.2, "ffb060", 190 * M["lamp"], .4, (0, 11.3, 0), 80)                       # warm pool in front of the door
for x, y, s_ in ((-1.95, -1.2, 1.3), (-1.9, 3.1, 1.1), (1.95, 2.6, 1.3), (1.9, 5.7, 1.1), (-1.95, 8.6, 1.3), (1.95, 10.4, 1.2)):
    plant(x, y, 0, s_)
for m_, bm_ in TUFTS.items():
    add(bm_, m_, "leaves")
drops = rain() if S["mood"] == "rain" else None
sun = lamp("SUN", 0, 0, 10, M["sun"], M["sun_w"])
sun.rotation_euler = [math.radians(a) for a in M["sun_at"]]
sun.data.angle = .05
NAME, name_mat = letters(S["letters"])
wash = lamp("SPOT", 0, WALL - 3.4, 6.7, "ffbf73", 0, .25, (0, WALL, 3.9), 75)         # light that falls on the name
inside_l = lamp("POINT", 0, WALL - .75, 6.6, "ffb45c", 0, .3)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
col.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit, cam.data.sensor_height, cam.data.lens, cam.data.clip_start = "VERTICAL", 24, 24, .03
cam.data.dof.use_dof, cam.data.dof.aperture_fstop = True, 2.0


def camera_at(t):
    end = min(S["seconds"] - .8, BEAT + .9)
    u = ease(t / end)
    keys = CAMERAS[S["camera"]]
    for a, b in zip(keys, keys[1:]):
        if u <= b[0]:
            break
    v = (u - a[0]) / (b[0] - a[0])
    if len(keys) > 2:
        v = v * v * (3 - 2 * v)
    p, q = Vector(a[1]).lerp(Vector(b[1]), v), Vector(a[2]).lerp(Vector(b[2]), v)
    p.y += .05 * max(0, t - end * .8)                    # never fully stops: a slow drift
    p.x += .012 * math.sin(t * 1.3)
    return p, q


def frame(t):
    """Everything that moves, worked out from the time alone."""
    p, q = camera_at(t)
    cam.location, cam.rotation_euler = p, (q - p).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (q - p).length
    on = t - (BEAT - 1.0)                                # the window: a flicker, then steady
    w = 0 if on < 0 else (.55 if on < .07 else .12 if on < .16 else .3 + .7 * ease((on - .16) / .35))
    pane.inputs["Emission Strength"].default_value = .03 + 7 * w * M["glow"]
    inside_l.data.energy = 60 * w
    hit = t - BEAT
    flash = 0 if hit < 0 else math.exp(-hit * 4.5)
    wash.data.energy = 130 * w + (330 * min(1, hit * 15) if hit > 0 else 0) + 700 * flash
    name_mat.inputs["Emission Strength"].default_value = .55 * M["glow"] + 3.2 * flash
    step = min(.05, .3 / (1 + max(i for _, i in NAME)))
    for o, i in NAME:                                    # letters pop in, left to right; the first lands on the beat
        u = (hit + .067 - i * step) / .3
        s = 0 if u <= 0 else 1 if u >= 1 else 1 + 1.9 * (u - 1) ** 3 + .9 * (u - 1) ** 2
        o.hide_render = s <= .02
        o.scale = (max(s, .02),) * 3
    for i, b in enumerate(BULBS):
        b.data.energy = 32 * M["lamp"] * (1 + .05 * math.sin(t * 7 + i * 2))
    if drops:
        z = -(t * 9) % 12
        drops[0].location.z, drops[1].location.z = z, z - 12


def name_in_frame(t):
    """The final name must sit inside the part of the picture Instagram's buttons leave free."""
    from bpy_extras.object_utils import world_to_camera_view as see
    frame(t)
    bpy.context.view_layer.update()
    pts = [see(sc, cam, o.matrix_world @ Vector(c)) for o, _ in NAME for c in o.bound_box]
    x0, x1, y0, y1 = min(p.x for p in pts), max(p.x for p in pts), 1 - max(p.y for p in pts), 1 - min(p.y for p in pts)
    ok = x0 > .06 and x1 < .94 and y0 > .12 and y1 < .75
    print("CHECK name %s: %.0f%% to %.0f%% across, %.0f%% to %.0f%% down" % ("PASS" if ok else "FAIL", x0 * 100, x1 * 100, y0 * 100, y1 * 100), flush=True)


sc.render.engine = "BLENDER_EEVEE" if bpy.app.version >= (5, 0) else "BLENDER_EEVEE_NEXT"
e = sc.eevee
size, e.taa_render_samples, e.use_raytracing = {"still": (60, 32, True), "preview": (40, 8, False), "final": (100, 32, True)}[MODE]
e.use_shadows = True
e.volumetric_samples, e.volumetric_tile_size = 48, "8"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, size
sc.render.fps = FPS
sc.render.use_persistent_data = True
if MODE == "final":
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = False, .5
sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
sc.view_settings.exposure = .55
sc.render.image_settings.file_format = "JPEG" if MODE != "final" else "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.quality = 92

name_in_frame(S["seconds"] - 1 / FPS)
todo = [int(x) for x in PICK[0].split(",")] if PICK else range(0, FRAMES)
ext = "jpg" if MODE != "final" else "png"
for f in todo:
    path = os.path.join(OUT, "%04d.%s" % (f, ext))
    if os.path.exists(path) and os.path.getsize(path):
        continue
    frame(f / FPS)
    sc.render.filepath = path + ".part"
    sc.render.use_file_extension = False
    bpy.ops.render.render(write_still=True)
    os.replace(path + ".part", path)                     # a stopped render never leaves half a picture behind
    print("FRAME %d" % f, flush=True)
print("SCENE DONE", flush=True)
