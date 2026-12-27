"""The voxel style: turns the parts of a film into small cubes. Used by movie.py when the style is voxel."""
import math

import bpy
import numpy as np

SMALL, FINE, ACROSS = .11, .045, 28                      # up to this size a part is one box; the smallest cube; cubes along the longest side
SIDES = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)])


def cube_mesh(name, at, low, cell, m):
    """One mesh from the filled places `at`. Every outer side gets a small slope around it, so each cube can be seen."""
    keys = {tuple(p) for p in at}
    pts, faces = [], []
    for i, n in enumerate(SIDES):
        open_ = np.array([p for p in at if (p[0] + n[0], p[1] + n[1], p[2] + n[2]) not in keys])
        if not len(open_):
            continue
        axis = i // 2
        a, b = [k for k in range(3) if k != axis]
        if (n[axis] > 0) != (axis != 1):                 # keeps every side facing out
            a, b = b, a
        quad = np.zeros((8, 3))
        for j, (u, v) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            quad[j, a], quad[j, b], quad[j, axis] = u, v, .5 + .41 * n[axis]
            quad[j + 4, a], quad[j + 4, b], quad[j + 4, axis] = .09 + .82 * u, .09 + .82 * v, .5 + .5 * n[axis]
        base = sum(len(p) for p in pts) + 8 * np.arange(len(open_))[:, None, None]
        pts.append((low + (open_[:, None] + quad) * cell).reshape(-1, 3))
        faces.append((base + np.array([(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])).reshape(-1, 4))
    pts, faces = np.concatenate(pts), np.concatenate(faces)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(pts))
    me.vertices.foreach_set("co", pts.ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4))
    me.update(calc_edges=True)
    me.materials.append(m)
    return me


def filled(co, tri, cell, low, count):
    """The places in the grid that the surface goes through, half a cube inside it."""
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    n = np.cross(b - a, c - a)
    size = np.linalg.norm(n, axis=1)
    keep = size > 1e-10
    a, b, c, n = a[keep], b[keep], c[keep], n[keep] / size[keep, None]
    longest = np.max([np.linalg.norm((q - p) / cell, axis=1) for p, q in ((a, b), (b, c), (c, a))], axis=0)
    steps, found = np.maximum(1, np.ceil(longest * 2)).astype(int), []
    for k in np.unique(steps):
        t = steps == k
        u, v = [g.ravel() / k for g in np.meshgrid(np.arange(k + 1), np.arange(k + 1))]
        ok = u + v <= 1 + 1e-9
        u, v = u[ok][None, :, None], v[ok][None, :, None]
        p = a[t][:, None] + (b - a)[t][:, None] * u + (c - a)[t][:, None] * v - n[t][:, None] * cell * .5
        found.append(np.unique(np.clip(np.floor((p.reshape(-1, 3) - low) / cell), 0, count - 1).astype(int), axis=0))
    return np.unique(np.concatenate(found), axis=0)


def cubes(o):
    """Rebuilds one object from cubes. It keeps its place, its parent and exactly its size."""
    me = o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    size = np.ptp(co, axis=0) * np.abs(o.scale)
    if size.max() <= SMALL:                              # eyes, a nose, a flower: one little box. Its scale stays, because a blink uses it
        low, cell, at = co.min(0), np.maximum(np.ptp(co, axis=0), 1e-4), np.zeros((1, 3), int)
    else:
        co = co * np.array(o.scale)
        o.scale = (1, 1, 1)
        want = max(FINE, size.max() / ACROSS)
        count = np.maximum(1, np.round(size / want)).astype(int)
        low, cell = co.min(0), np.maximum(size / count, 1e-4)
        me.calc_loop_triangles()
        tri = np.empty(len(me.loop_triangles) * 3, int)
        me.loop_triangles.foreach_get("vertices", tri)
        at = filled(co, tri.reshape(-1, 3), cell, low, count)
        if o.get("solid"):                               # bodies and skirts: no holes between their first and last cube in a row
            rows = {}
            for x, y, z in at.tolist():
                rows.setdefault((y, z), []).append(x)
            at = np.array([(x, y, z) for (y, z), r in rows.items() for x in range(min(r), max(r) + 1)])
    o.data = cube_mesh("cubes", at, low, cell, me.materials[0])
    o["cell"], o["low"] = [float(v) for v in cell], [float(v) for v in low]


def tint(m):
    """Every cube gets a slightly different shade of the same colour."""
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n.get("Principled BSDF")
    if not b or m.get("cubes"):
        return
    m["cubes"] = 1
    pos, cell, low = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeAttribute"), n.new("ShaderNodeAttribute")
    cell.attribute_type = low.attribute_type = "OBJECT"
    cell.attribute_name, low.attribute_name = "cell", "low"
    away, part, whole, rnd, shade = n.new("ShaderNodeVectorMath"), n.new("ShaderNodeVectorMath"), n.new("ShaderNodeVectorMath"), n.new("ShaderNodeTexWhiteNoise"), n.new("ShaderNodeMapRange")
    inner = n.new("ShaderNodeVectorMath")                # a hair inside the surface, or two cubes would fight over their shared side
    inner.operation, inner.inputs[3].default_value = "SCALE", -.002
    step = n.new("ShaderNodeVectorMath")
    away.operation, part.operation, whole.operation = "SUBTRACT", "DIVIDE", "FLOOR"
    shade.inputs["To Min"].default_value, shade.inputs["To Max"].default_value = .8, 1.12
    for x, y in ((pos.outputs["Normal"], inner.inputs[0]), (pos.outputs["Object"], step.inputs[0]), (inner.outputs[0], step.inputs[1]), (step.outputs[0], away.inputs[0]), (low.outputs["Vector"], away.inputs[1]),
                 (away.outputs[0], part.inputs[0]), (cell.outputs["Vector"], part.inputs[1]), (part.outputs[0], whole.inputs[0]), (whole.outputs[0], rnd.inputs["Vector"]), (rnd.outputs["Value"], shade.inputs["Value"])):
        l.new(x, y)
    for name in ("Base Color", "Emission Color"):
        i = b.inputs[name]
        mix = n.new("ShaderNodeVectorMath")
        mix.operation = "SCALE"
        if i.is_linked:
            l.new(i.links[0].from_socket, mix.inputs[0])
        else:
            mix.inputs[0].default_value = tuple(i.default_value)[:3]
        l.new(shade.outputs[0], mix.inputs[3])
        l.new(mix.outputs[0], i)


def shot(col):
    """Everything that was built for one shot. Flat things such as the ground and house planks only get the shades."""
    for o in list(col.objects):
        if o.type != "MESH":
            continue
        if o.get("flat"):
            k = float(o["flat"])
            o["cell"], o["low"] = [k, k, k], [.0131, .0171, .0113]
        else:
            cubes(o)
        for m in o.data.materials:
            tint(m)
