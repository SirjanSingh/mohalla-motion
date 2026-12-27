"""What every Blender scene shares: the settings, simple shapes, the words, and saving the frames.
A scene file does `from stage import *`, builds its world, calls words((x, y, z)), writes frame(t), and ends with run(frame, camera).
x is right, y goes away from the camera, z is up. 1 unit = 1 metre."""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

SET, OUT, MODE = sys.argv[sys.argv.index("--") + 1:][:3]
PICK = sys.argv[sys.argv.index("--") + 4:]
S = json.load(open(SET, encoding="utf-8"))
FPS = 30
FRAMES = round(S["seconds"] * FPS)
BEAT = S["beat"]
# what the words say, and when: a name is one card, lyrics are many, and a scene may have none
CARDS = S.get("cards") or ([{"at": BEAT, "until": S["seconds"] + 9, "letters": S["letters"]}] if S.get("letters") else [])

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


# ---------------------------------------------------------------- the words
def letters(lines, m, at, size=1.):
    """Fits the words into 3.75 x 1.75 m around the point `at`, facing the camera down the y axis. Every letter is its own object, so it can pop in."""
    W, H, gap = 3.75, 1.55 if len(lines) == 1 else 1.75, .16
    hs = [l["box"][3] - l["box"][1] for l in lines]
    k = min(W / max(l["box"][2] - l["box"][0] for l in lines), (H - gap * (len(lines) - 1)) / sum(hs), 1.35 / max(hs))
    k *= size
    gap *= size
    thin = min(1, k / .0009)                             # small letters get a finer edge, or the holes in them close up
    total = k * sum(hs) + gap * (len(lines) - 1)
    out, z = [], at[2] + total / 2
    for l in lines:
        x0, y0, x1, y1 = l["box"]
        groups = sorted({p["cluster"] for p in l["pieces"]})
        first = max((i for _, i in out), default=-1) + 1
        for p in l["pieces"]:
            same = [q for r in l["pieces"] if r["cluster"] == p["cluster"] for q in r["paths"][0]]      # strokes of one letter move together
            xs, ys = [q[0] for q in same], [q[1] for q in same]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            cu = bpy.data.curves.new("letter", "CURVE")
            cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.bevel_resolution = "2D", "BOTH", .06 * thin, .012 * thin, 2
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
            o.location = (at[0] + (cx - (x0 + x1) / 2) * k, at[1], z - (y1 - cy) * k)
            out.append((o, first + groups.index(p["cluster"])))
        z -= (y1 - y0) * k + gap
    return out


def letter_material():
    m = bpy.data.materials.new("name")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(S["colour"])
    b.inputs["Emission Color"].default_value = rgb(S["colour"])
    b.inputs["Roughness"].default_value = .45
    return m, b


PAINT = []


def hide(o, yes):
    """Only when it changes: every touch of hide_render makes Blender prepare the whole scene again, which is slow."""
    if o.hide_render != yes:
        o.hide_render = yes


def words(at, size=1.):
    """Builds all the words around one point. They stay hidden until show_words brings them in."""
    m, b = letter_material()
    PAINT.append(b)
    for c in CARDS:
        c["objects"] = letters(c["letters"], m, at, size)


def show_words(t, glow=1.):
    """Call this in frame(t). Gives back a flash from 1 to 0 after each line lands, to use on your lights."""
    now = max((c for c in CARDS if c["at"] <= t), key=lambda c: c["at"], default=None)
    flash = 0 if now is None else math.exp((now["at"] - t) * 4.5) * (1 if now is CARDS[0] else .3)
    for b in PAINT:
        b.inputs["Emission Strength"].default_value = .55 * glow + 3.2 * flash
    for c in CARDS:
        step = min(.05, .3 / (1 + max(i for _, i in c["objects"])))
        left = min(1, max(0, (c["until"] - .067 - t) / .12))                   # the old line shrinks away just before the next
        for o, i in c["objects"]:                        # letters pop in, left to right; the first lands on the beat
            u = (t - c["at"] + .067 - i * step) / .3
            s = left * (0 if u <= 0 else 1 if u >= 1 else 1 + 1.9 * (u - 1) ** 3 + .9 * (u - 1) ** 2)
            hide(o, s <= .02)
            o.scale = (max(s, .02),) * 3
    return flash


# ---------------------------------------------------------------- the picture
def camera(lens=24, blur=2.0):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    col.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_fit, cam.data.sensor_height, cam.data.lens, cam.data.clip_start = "VERTICAL", 24, lens, .03
    cam.data.dof.use_dof, cam.data.dof.aperture_fstop = True, blur
    return cam


def look(cam, p, q):
    """Puts the camera at p, looking at q, with q sharp."""
    p, q = Vector(p), Vector(q)
    cam.location, cam.rotation_euler = p, (q - p).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (q - p).length


def settings(exposure=.5):
    sc.render.engine = "BLENDER_EEVEE" if bpy.app.version >= (5, 0) else "BLENDER_EEVEE_NEXT"
    e = sc.eevee
    size, e.taa_render_samples, e.use_raytracing = {"still": (60, 32, True), "sheet": (34, 12, False), "preview": (40, 8, False), "final": (100, 32, True), "plate": (160, 64, True)}[MODE]
    e.use_shadows = True
    if MODE == "plate":
        e.shadow_pool_size = "1024"
    e.volumetric_samples, e.volumetric_tile_size = 48, "8"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, size
    sc.render.fps = FPS
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = "PNG" if S.get("png") and MODE == "final" else "JPEG"      # a whole song of PNGs would fill the disk
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.quality = 97 if MODE == "final" else 92


def words_in_frame(frame, cam, c, when=None, label=None):
    """The words must sit inside the part of the picture Instagram's buttons leave free."""
    from bpy_extras.object_utils import world_to_camera_view as see
    frame(min(S["seconds"] - 1 / FPS, c["until"] - .2) if when is None else when)
    bpy.context.view_layer.update()
    pts = [see(sc, cam, o.matrix_world @ Vector(v)) for o, _ in c["objects"] for v in o.bound_box]
    x0, x1, y0, y1 = min(p.x for p in pts), max(p.x for p in pts), 1 - max(p.y for p in pts), 1 - min(p.y for p in pts)
    ok = x0 > .06 and x1 < .94 and y0 > .12 and y1 < .75 and min(p.z for p in pts) > 0
    print("CHECK %s %s: %.0f%% to %.0f%% across, %.0f%% to %.0f%% down" % (label or ("line %d" % (CARDS.index(c) + 1) if S.get("cards") else "name"), "PASS" if ok else "FAIL", x0 * 100, x1 * 100, y0 * 100, y1 * 100), flush=True)
    return ok


def run(frame, cam, checks=None):
    """Checks the words, then draws every frame that is not there yet."""
    if checks:
        checks()
    else:
        for c in CARDS:
            words_in_frame(frame, cam, c)
    ext = "png" if S.get("png") and MODE == "final" else "jpg"
    for f in [int(x) for x in PICK[0].split(",")] if PICK else range(FRAMES):
        path = os.path.join(OUT, "%04d.%s" % (f, ext))
        if os.path.exists(path) and os.path.getsize(path):
            continue
        frame(f / FPS)
        sc.render.filepath = path + ".part"
        sc.render.use_file_extension = False
        bpy.ops.render.render(write_still=True)
        os.replace(path + ".part", path)                 # a stopped render never leaves half a picture behind
        print("FRAME %d" % f, flush=True)
    print("SCENE DONE", flush=True)
