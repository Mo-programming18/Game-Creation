"""Build a game weapon in Blender from side-view proportions.

A weapon is a small script that imports this kit:

    import sys; sys.path.insert(0, r"<skill>/scripts")
    from blender_weapon_kit import Weapon
    w = Weapon("carbine")
    w.plate("lower", [(-.03, .02), (.14, .02), (.14, .06), (-.03, .06)], .022, "alu")
    w.tube("barrel", [(.15, .009), (.45, .009)], "steel", u=.075)
    w.group("magazine", pivot=(.1, .02)); w.loft("mag", [...], "polymer")
    w.group("body"); w.socket("muzzle", .45, .075)
    w.finish("build", size=2048)

Run it headless:  blender -b --factory-startup --python-exit-code 1 --python my_weapon.py -- --out build
Try the kit:      blender -b --factory-startup --python-exit-code 1 --python blender_weapon_kit.py -- --out build

Coordinates are (f, u, s) in meters: f forward along the barrel, u up, s to the shooter's LEFT
(so the ejection port of a right-handed gun has negative s). The origin is the firing hand.
In glTF this becomes barrel +Z, up +Y. Every part stays a separate object until the textures are
baked, because edge wear is found per part. Then parts join by group, and each group keeps its pivot.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

# color, color of worn edges, roughness, metallic, wear 0-1, relief: kind, size (features per meter), depth (m)
MATERIALS = {
    "steel":    dict(color=(.055, .057, .062), worn=(.42, .42, .43), rough=.42, metal=1, wear=.55, relief="brushed", scale=900, depth=.00003),
    "bright":   dict(color=(.50, .50, .51), worn=(.62, .62, .62), rough=.27, metal=1, wear=.3, relief="brushed", scale=1200, depth=.00002),
    "alu":      dict(color=(.035, .036, .040), worn=(.40, .41, .43), rough=.50, metal=.85, wear=.5, relief="grain", scale=2600, depth=.00003),
    "tan":      dict(color=(.300, .225, .145), worn=(.36, .35, .33), rough=.58, metal=.15, wear=.55, relief="grain", scale=2200, depth=.00004),
    "polymer":  dict(color=(.021, .022, .024), worn=(.060, .060, .063), rough=.66, metal=0, wear=.35, relief="grain", scale=1500, depth=.00009),
    "stipple":  dict(color=(.019, .020, .022), worn=(.05, .05, .052), rough=.78, metal=0, wear=.3, relief="cells", scale=620, depth=.00035),
    "rubber":   dict(color=(.018, .018, .019), worn=(.04, .04, .041), rough=.88, metal=0, wear=.15, relief="grain", scale=900, depth=.0001),
    "wood":     dict(color=(.190, .080, .032), worn=(.34, .19, .09), rough=.46, metal=0, wear=.45, relief="wood", scale=150, depth=.00012),
    "brass":    dict(color=(.62, .40, .14), worn=(.80, .58, .25), rough=.30, metal=1, wear=.3, relief="brushed", scale=900, depth=.00001),
    "red":      dict(color=(.38, .018, .012), worn=(.5, .08, .05), rough=.52, metal=0, wear=.2, relief="grain", scale=900, depth=.00005),
    "white":    dict(color=(.72, .72, .68), worn=(.4, .4, .4), rough=.6, metal=0, wear=.1, relief="grain", scale=900, depth=.00002),
    "dark":     dict(color=(.008, .008, .009), worn=(.02, .02, .02), rough=.85, metal=0, wear=0, relief="grain", scale=900, depth=.00002),
}
# Not baked: transparent or lit. Exported as their own materials.
SPECIAL = {"glass": dict(color=(.10, .16, .20), alpha=.22, rough=.03, glow=0), "dot": dict(color=(1, .05, .03), alpha=1, rough=.5, glow=6)}
AXES = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # profile (f, u, depth) to Blender


def P(f, u, s=0.0):
    return Vector((s, -f, u))


def rounded(points, r=0.0, n=4):
    """Outline with rounded corners. A point may carry its own radius: (f, u, r)."""
    out, m = [], len(points)
    for i in range(m):
        p = Vector(points[i][:2])
        q = points[i][2] if len(points[i]) > 2 else r
        a, b = Vector(points[i - 1][:2]) - p, Vector(points[(i + 1) % m][:2]) - p
        if q <= 0 or a.length < 1e-6 or b.length < 1e-6:
            out.append(p)
            continue
        ang = a.angle(b)
        cut = min(q / max(1e-6, math.tan(ang / 2)), a.length * .49, b.length * .49)
        s, e = p + a.normalized() * cut, p + b.normalized() * cut
        out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e for t in (k / n for k in range(n + 1))]
    return out


class Weapon:
    def __init__(self, name, seed=1, wear=1.0):
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        self.name, self.seed, self.wear = name, seed, wear
        self.parts, self.pivots, self.sockets, self._group = [], {"body": (0, 0, 0)}, {}, "body"
        self.loose = set()

    # ---- organization ----
    def group(self, name, pivot=None, loose=False):
        """Following parts belong to this moving piece. Its pivot is where it slides from or turns about.
        A loose piece, such as a round for the hand, stays out of the LOD."""
        self._group = name
        if loose:
            self.loose.add(name)
        if pivot is not None or name not in self.pivots:
            p = tuple(pivot or (0, 0, 0))
            self.pivots[name] = p + (0,) * (3 - len(p))
        return self

    def socket(self, name, f, u, s=0.0):
        self.sockets[name] = (f, u, s)

    def _add(self, name, mesh, mat, angle=35):
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob["mat"], ob["group"] = mat, self._group
        self._shade(ob, angle)
        self.parts.append(ob)
        return ob

    def _shade(self, ob, angle=35):
        me = ob.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(angle))

    # ---- shapes ----
    def _extrude(self, name, loops, width, mat, bevel, matrix, steps=2):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions, cu.fill_mode = "2D", "BOTH"
        bevel = min(bevel, width * .45)
        cu.extrude, cu.bevel_depth, cu.offset, cu.bevel_resolution = width / 2 - bevel, bevel, -bevel, steps - 1
        for loop in loops:
            sp = cu.splines.new("POLY")
            sp.points.add(len(loop) - 1)
            for q, p in zip(sp.points, loop):
                q.co = (p[0], p[1], 0, 1)
            sp.use_cyclic_u = True
        tmp = bpy.data.objects.new(name, cu)
        bpy.context.scene.collection.objects.link(tmp)
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(tmp)
        bpy.data.curves.remove(cu)
        me.materials.clear()
        me.transform(matrix)
        return self._add(name, me, mat)

    def plate(self, name, outline, width, mat, bevel=.0008, r=0.0, s=0.0, holes=()):
        """A side-view outline [(f, u) or (f, u, corner radius)] given a thickness. Holes are outlines too."""
        return self._extrude(name, [rounded(outline, r)] + [rounded(h, r) for h in holes], width, mat, bevel, Matrix.Translation((s, 0, 0)) @ AXES)

    def prism(self, name, section, f0, f1, mat, bevel=.0006, r=0.0, holes=()):
        """A front-view section [(s, u)] pulled along the barrel."""
        m = Matrix(((1, 0, 0, 0), (0, 0, -1, -(f0 + f1) / 2), (0, 1, 0, 0), (0, 0, 0, 1)))
        return self._extrude(name, [rounded(section, r)] + [rounded(h, r) for h in holes], abs(f1 - f0), mat, bevel, m)

    def ribbon(self, name, path, thick, width, mat, bevel=.0006, s=0.0, r=0.0):
        """A strip that follows a side-view path: trigger guards, bails, springs of flat steel. r rounds the inner corners."""
        ends = [tuple(path[0][:2]) + (0,), *path[1:-1], tuple(path[-1][:2]) + (0,)]
        q = rounded(ends, r)
        left, right = [], []
        for i, p in enumerate(q):
            d = (q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]).normalized()
            k = Vector((-d.y, d.x)) * thick / 2
            left.append(p + k)
            right.append(p - k)
        return self._extrude(name, [left + right[::-1]], width, mat, bevel, Matrix.Translation((s, 0, 0)) @ AXES)

    def tube(self, name, profile, mat, u=0.0, s=0.0, segs=36, angle=35):
        """Lathe around a line parallel to the barrel. profile: [(f, radius)]. Go back inside for a hollow bore."""
        bm = bmesh.new()
        rings = []
        for f, r in profile:
            rings.append([bm.verts.new(P(f, u, s))] if r < 1e-6 else
                         [bm.verts.new(P(f, u + r * math.cos(a), s + r * math.sin(a))) for a in (2 * math.pi * k / segs for k in range(segs))])
        for a, b in zip(rings, rings[1:]):
            for k in range(segs):
                v = [a[k % len(a)], a[(k + 1) % len(a)], b[(k + 1) % len(b)], b[k % len(b)]]
                v = list(dict.fromkeys(v))
                if len(v) > 2:
                    bm.faces.new(v)
        for ring in (rings[0], rings[-1]):
            if len(ring) > 2:
                bm.faces.new(ring)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return self._add(name, me, mat, angle)

    def loft(self, name, sections, mat, segs=28, cap=.35, angle=50):
        """Organic shapes along a side-view path. sections: [(f, u, half depth, half width, squareness 2-8[, s])]."""
        bm = bmesh.new()
        rings = []
        n = len(sections)
        for i, sec in enumerate(sections):
            f, u, a, b, e = sec[:5]
            s0 = sec[5] if len(sec) > 5 else 0
            p0, p1 = sections[max(0, i - 1)], sections[min(n - 1, i + 1)]
            t = Vector((p1[0] - p0[0], p1[1] - p0[1])).normalized()
            across = Vector((-t.y, t.x))
            ring = []
            for k in range(segs):
                q = 2 * math.pi * k / segs
                c, d = math.cos(q), math.sin(q)
                x = math.copysign(abs(c) ** (2 / e), c) * a
                y = math.copysign(abs(d) ** (2 / e), d) * b
                ring.append(bm.verts.new(P(f + across.x * x, u + across.y * x, s0 + y)))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for k in range(segs):
                bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
        caps = [bm.faces.new(rings[0]), bm.faces.new(rings[-1])]
        if cap:
            for c in caps:
                size = min((v.co - c.calc_center_median()).length for v in c.verts)
                bmesh.ops.inset_individual(bm, faces=[c], thickness=size * cap * .5, depth=0)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return self._add(name, me, mat, angle)

    def box(self, name, size, at, mat, bevel=.0008, turn=0.0):
        """size (along f, along u, along s). turn: radians, nose up."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = (v.co.x * size[2], v.co.y * size[0], v.co.z * size[1])
        bevel = min(bevel, min(size) * .45)
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", profile=.5)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.transform(Matrix.Translation(P(*at)) @ Matrix.Rotation(-turn, 4, "X"))
        return self._add(name, me, mat)

    def pin(self, name, f, u, s, r, depth, mat, hexed=False, segs=20):
        """A pin or screw head on the side of the gun. s is its outer face."""
        out = math.copysign(1, s)
        bm = bmesh.new()
        prof = [(0, -depth), (r, -depth), (r, -.0004), (r - .0004, 0)] + ([(r * .55, 0), (r * .5, -min(depth * .6, r)), (0, -min(depth * .6, r))] if hexed else [(0, 0)])
        rings = []
        for i, (q, z) in enumerate(prof):
            m = 6 if hexed and i > 3 else segs
            rings.append([bm.verts.new(P(f, u, s + out * z))] if q < 1e-6 else [bm.verts.new(P(f + q * math.cos(2 * math.pi * k / segs), u + q * math.sin(2 * math.pi * k / segs), s + out * z)) for k in range(segs)] if m == segs else
                         [bm.verts.new(P(f + _hex(k / segs) * q * math.cos(2 * math.pi * k / segs), u + _hex(k / segs) * q * math.sin(2 * math.pi * k / segs), s + out * z)) for k in range(segs)])
        for a, b in zip(rings, rings[1:]):
            for k in range(segs):
                v = list(dict.fromkeys([a[k % len(a)], a[(k + 1) % len(a)], b[(k + 1) % len(b)], b[k % len(b)]]))
                if len(v) > 2:
                    bm.faces.new(v)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return self._add(name, me, mat)

    def rail(self, name, f0, f1, u, mat, s=0.0, pitch=.010, side=None):
        """Accessory rail, 21 mm wide with 5 mm slots. u is the mounting surface. side="L"/"R" turns it outwards."""
        half, h = .0106, .0092
        base = [(-.0078, 0), (.0078, 0), (.0078, .0040), (-.0078, .0040)]
        tooth = [(-.0078, .0034), (.0078, .0034), (half, .0062), (.0080, h), (-.0080, h), (-half, .0062)]
        obs = [self.prism(name, base, f0, f1, mat, .0003)]
        count = max(1, round((f1 - f0) / pitch))
        step = (f1 - f0) / count
        for i in range(count):
            a = f0 + i * step
            obs.append(self.prism(f"{name}{i}", tooth, a + .0002, a + step - .0050, mat, .0004))
        turn = {None: 0, "L": math.pi / 2, "R": -math.pi / 2, "D": math.pi}[side]
        for o in obs:
            o.data.transform(Matrix.Translation((s, 0, u)) @ Matrix.Rotation(turn, 4, "Y"))
        return obs

    def cut(self, part, *cutters):
        """Subtract cutters (shapes made with this kit) from a part. The cutters disappear."""
        for c in cutters:
            m = part.modifiers.new("cut", "BOOLEAN")
            m.operation, m.object, m.solver = "DIFFERENCE", c, "EXACT"
            me = bpy.data.meshes.new_from_object(part.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            part.modifiers.remove(m)
            old, part.data = part.data, me
            bpy.data.meshes.remove(old)
            self.parts.remove(c)
            bpy.data.objects.remove(c)
        me = part.data
        me.materials.clear()
        self._shade(part)
        return part

    def mirror(self, *obs):
        """Copies to the other side of the gun."""
        made = []
        for o in obs:
            me = o.data.copy()
            me.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
            me.flip_normals()
            keep, self._group = self._group, o["group"]
            made.append(self._add(o.name + "_m", me, o["mat"]))
            self._group = keep
        return made

    # ---- surfaces ----
    def _material(self, key, spec):
        m = bpy.data.materials.new("bake_" + key)
        if m.node_tree is None:
            m.use_nodes = True
        T = m.node_tree
        N, L = T.nodes, T.links
        N.clear()

        def node(kind, **kw):
            n = N.new(kind)
            for k, v in kw.items():
                if k.startswith("i_"):
                    n.inputs[k[2:].replace("_", " ")].default_value = v
                else:
                    setattr(n, k, v)
            return n

        def math_(op, a, b=0.0, clamp=False):
            n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
            for i, v in enumerate((a, b)):
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    L.new(v, n.inputs[i])
            return n.outputs[0]

        def step(x, lo, hi):
            n = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
            L.new(x, n.inputs[0])
            n.inputs[1].default_value, n.inputs[2].default_value = lo, hi
            return n.outputs[0]

        def mix(t, a, b):
            n = node("ShaderNodeMix", data_type="RGBA")
            L.new(t, n.inputs[0]) if not isinstance(t, float) else setattr(n.inputs[0], "default_value", t)
            for sock, v in ((n.inputs[6], a), (n.inputs[7], b)):
                if isinstance(v, tuple):
                    sock.default_value = (*v, 1)
                else:
                    L.new(v, sock)
            return n.outputs[2]

        pos = node("ShaderNodeNewGeometry").outputs["Position"]

        def noise(scale, detail=4, stretch=None, kind="ShaderNodeTexNoise"):
            v = pos
            if stretch:
                mp = node("ShaderNodeMapping")
                mp.inputs["Scale"].default_value = stretch
                L.new(pos, mp.inputs[0])
                v = mp.outputs[0]
            n = node(kind)
            n.inputs["Scale"].default_value = scale
            if "Detail" in n.inputs:
                n.inputs["Detail"].default_value = detail
            L.new(v, n.inputs["Vector"])
            return n.outputs[0]

        # Convex edges: rays sent inwards meet the other side of the same part.
        edge = node("ShaderNodeAmbientOcclusion", samples=12, inside=True, only_local=True)
        edge.inputs["Distance"].default_value = .0022
        gap = node("ShaderNodeAmbientOcclusion", samples=12)
        gap.inputs["Distance"].default_value = .010
        wide = node("ShaderNodeAmbientOcclusion", samples=12)
        wide.inputs["Distance"].default_value = .045
        big, mid, fine = noise(16, 3), noise(95, 6), noise(420, 3)
        w = spec["wear"] * self.wear
        rub = math_("ADD", math_("MULTIPLY", mid, .75), math_("MULTIPLY", fine, .35))
        worn = step(math_("ADD", math_("SUBTRACT", 1.0, edge.outputs["AO"]), math_("MULTIPLY", math_("SUBTRACT", rub, .56), 1.1)), .52 - .22 * w, .74 - .10 * w)
        worn = math_("MULTIPLY", worn, min(1.0, .35 + w))
        streak = noise(26, 5, (30, 1.2, 9) if spec["metal"] > .5 else (4, 4, 4))
        nick = math_("MULTIPLY", step(streak, .69, .74), .5 * w)
        grime = math_("MULTIPLY", math_("SUBTRACT", 1.0, gap.outputs["AO"]), step(big, .3, .7))
        base = spec["color"]
        shade = lambda k: tuple(min(1, c * k) for c in base)
        color = mix(big, shade(.78), shade(1.24))
        height = None
        relief, scale, depth = spec["relief"], spec["scale"], spec["depth"]
        if relief == "wood":
            ring = noise(scale, 7, (1, .035, 1))
            vein = noise(scale * 5, 3, (1, .02, 1))
            color = mix(step(ring, .36, .66), shade(.42), shade(1.45))
            color = mix(math_("MULTIPLY", step(vein, .55, .68), .55), color, shade(.25))
            height = vein
        elif relief == "cells":
            height = noise(scale, 0, None, "ShaderNodeTexVoronoi")
        elif relief == "brushed":
            height = noise(scale / 6, 3, (1, .05, 1))
        else:
            height = noise(scale, 2)
        color = mix(math_("ADD", worn, nick, True), color, spec["worn"])
        color = mix(math_("MULTIPLY", grime, .75), color, (.030, .026, .021))
        rough = math_("ADD", spec["rough"], math_("MULTIPLY", math_("SUBTRACT", mid, .5), .34))
        rough = math_("ADD", rough, math_("MULTIPLY", math_("SUBTRACT", streak, .5), .22))
        rough = math_("SUBTRACT", rough, math_("MULTIPLY", worn, .14 if spec["metal"] > .5 else .20))
        rough = math_("ADD", rough, math_("MULTIPLY", grime, .30))
        rough = math_("MINIMUM", math_("MAXIMUM", rough, .16), .96)
        metal = math_("MULTIPLY", math_("MAXIMUM", spec["metal"], math_("MULTIPLY", worn, 1.0 if spec["metal"] > .1 else 0.0)), math_("SUBTRACT", 1.0, math_("MULTIPLY", grime, .7)))
        orm = node("ShaderNodeCombineColor")
        for i, v in enumerate((wide.outputs["AO"], rough, metal)):
            L.new(v, orm.inputs[i])
        bev = node("ShaderNodeBevel", samples=8)
        bev.inputs["Radius"].default_value = .0007
        bump = node("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 1
        bump.inputs["Distance"].default_value = depth
        L.new(height, bump.inputs["Height"])
        L.new(bev.outputs[0], bump.inputs["Normal"])
        bsdf = node("ShaderNodeBsdfPrincipled")
        L.new(bump.outputs[0], bsdf.inputs["Normal"])
        emit = node("ShaderNodeEmission")
        out = node("ShaderNodeOutputMaterial")
        img = node("ShaderNodeTexImage")
        N.active = img
        m["passes"] = 1
        return m, dict(color=color, orm=orm.outputs[0], emit=emit, bsdf=bsdf, out=out, img=img, links=L)

    def _bake(self, size, samples):
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = False
        self.device = "CPU"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type == kind]
                if gpus:
                    for d in prefs.devices:
                        d.use = d.type == kind
                    sc.cycles.device = "GPU"
                    self.device = kind
                    break
            except Exception:
                continue
        solid = [o for o in self.parts if o["mat"] not in SPECIAL]
        bpy.ops.object.select_all(action="DESELECT")
        for o in solid:
            if not o.data.uv_layers:
                o.data.uv_layers.new(name="UVMap")
            o.select_set(True)
        bpy.context.view_layer.objects.active = solid[0]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.0015, area_weight=.2, scale_to_bounds=False)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(rotate=True, margin=.0022)
        bpy.ops.object.mode_set(mode="OBJECT")
        mats = {}
        for o in solid:
            k = o["mat"]
            if k not in mats:
                mats[k] = self._material(k, MATERIALS[k])
            o.data.materials.clear()
            o.data.materials.append(mats[k][0])
        glass = [o for o in self.parts if o["mat"] in SPECIAL]
        for o in glass:
            o.hide_render = True  # clear parts must not darken what is behind them
        images = {}
        for kind in ("color", "orm", "normal"):
            im = bpy.data.images.new(f"{self.name}_{kind}", size, size, alpha=True, float_buffer=False)
            im.generated_color = (0, 0, 0, 0)
            im.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"
            for _, S in mats.values():
                S["img"].image = im
                for l in list(S["out"].inputs[0].links):
                    S["links"].remove(l)
                if kind == "normal":
                    S["links"].new(S["bsdf"].outputs[0], S["out"].inputs[0])
                else:
                    S["links"].new(S[kind], S["emit"].inputs[0])
                    S["links"].new(S["emit"].outputs[0], S["out"].inputs[0])
            bpy.ops.object.bake(type="NORMAL" if kind == "normal" else "EMIT", margin=0, use_clear=True)
            self._spread(im, size)
            images[kind] = im
        for o in glass:
            o.hide_render = False
        return images

    @staticmethod
    def _spread(im, size, steps=10):
        """Fills the gaps between islands with the nearest color. Blender's own margin would paint over the islands of other parts."""
        px = np.empty(size * size * 4, np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(size, size, 4)
        rgb, full = px[..., :3], px[..., 3] > .5
        for _ in range(steps):
            total, count = np.zeros_like(rgb), np.zeros((size, size), np.float32)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                near = np.roll(full, (dy, dx), (0, 1))
                total += np.roll(rgb, (dy, dx), (0, 1)) * near[..., None]
                count += near
            new = ~full & (count > 0)
            rgb[new] = total[new] / count[new][:, None]
            full |= new
        px[..., 3] = 1
        im.pixels.foreach_set(px.ravel())
        im.update()

    def _final(self, images, folder):
        for k, im in images.items():
            im.filepath_raw = str(folder / f"{self.name}_{k}.png")
            im.file_format = "PNG"
            im.save()
        m = bpy.data.materials.new(self.name)
        if m.node_tree is None:
            m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
        tex = {}
        for k, im in images.items():
            tex[k] = N.new("ShaderNodeTexImage")
            tex[k].image = im
        L.new(tex["color"].outputs[0], b.inputs["Base Color"])
        sep = N.new("ShaderNodeSeparateColor")
        L.new(tex["orm"].outputs[0], sep.inputs[0])
        L.new(sep.outputs[1], b.inputs["Roughness"])
        L.new(sep.outputs[2], b.inputs["Metallic"])
        nm = N.new("ShaderNodeNormalMap")
        L.new(tex["normal"].outputs[0], nm.inputs["Color"])
        L.new(nm.outputs[0], b.inputs["Normal"])
        g = bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        if not g.interface.items_tree:
            g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        occ = N.new("ShaderNodeGroup")
        occ.node_tree = g
        L.new(sep.outputs[0], occ.inputs[0])
        return m

    def _special(self, key):
        s = SPECIAL[key]
        m = bpy.data.materials.new(key)
        if m.node_tree is None:
            m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (*s["color"], 1)
        b.inputs["Roughness"].default_value = s["rough"]
        b.inputs["Alpha"].default_value = s["alpha"]
        if s["glow"]:
            b.inputs["Emission Color"].default_value = (*s["color"], 1)
            b.inputs["Emission Strength"].default_value = s["glow"]
        if s["alpha"] < 1:
            m.surface_render_method = "BLENDED"
        return m

    # ---- result ----
    def finish(self, out, size=2048, samples=16, lod=.28, budget=30000, preview=True, fmt="glb"):
        """Bake, join, set pivots, add a LOD, check, export, import again, render previews. Returns the report."""
        out = Path(out).resolve()
        (out / "textures").mkdir(parents=True, exist_ok=True)
        rep = dict(name=self.name, parts=len(self.parts), errors=[], warnings=[])
        for o in self.parts:
            if o["mat"] not in MATERIALS and o["mat"] not in SPECIAL:
                raise SystemExit(f"{o.name}: unknown material {o['mat']}")
            bm = bmesh.new()
            bm.from_mesh(o.data)
            if bm.calc_volume(signed=True) <= 0 and o["mat"] not in SPECIAL:
                rep["errors"].append(f"{o.name}: inside out or flat")
            open_ = sum(1 for e in bm.edges if not e.is_manifold)
            if open_:
                rep["warnings"].append(f"{o.name}: {open_} open edges")
            bm.free()
        images = self._bake(size, samples)
        rep["bake_device"] = self.device
        final = self._final(images, out / "textures")
        special = {k: self._special(k) for k in {o["mat"] for o in self.parts if o["mat"] in SPECIAL}}
        root = bpy.data.objects.new(self.name, None)
        bpy.context.scene.collection.objects.link(root)
        groups, spare = {}, []
        for o in self.parts:
            special_one = o["mat"] in SPECIAL
            o.data.materials.clear()
            o.data.materials.append(special[o["mat"]] if special_one else final)
            groups.setdefault(f"{o['group']}_{o['mat']}" if special_one else o["group"], []).append(o)
        pieces = {}
        for g, obs in groups.items():
            bpy.ops.object.select_all(action="DESELECT")
            for o in obs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = obs[0]
            if len(obs) > 1:
                bpy.ops.object.join()
            o = obs[0]
            o.name = o.data.name = f"{self.name}_{g}"
            for a in list(o.data.attributes):
                if a.name.startswith(".") is False and a.domain == "CORNER" and a.data_type == "FLOAT2" and a.name != "UVMap":
                    o.data.attributes.remove(a)
            pv = P(*self.pivots.get(g, self.pivots.get(g.rsplit("_", 1)[0], (0, 0, 0))))
            o.data.transform(Matrix.Translation(-pv))
            o.location = pv
            o.parent = root
            pieces[g] = o
            if g not in self.loose and final.name in [m.name for m in o.data.materials]:
                spare.append(o)
        tris = lambda o: (o.data.calc_loop_triangles(), len(o.data.loop_triangles))[1]
        rep["triangles"] = {g: tris(o) for g, o in pieces.items()}
        total = sum(rep["triangles"].values())
        if total > budget:
            rep["warnings"].append(f"{total} triangles, over the budget of {budget}")
        if lod:
            copies = []
            for o in spare:
                c = o.copy()
                c.data = o.data.copy()
                c.data.transform(Matrix.Translation(o.location))
                c.location, c.parent = (0, 0, 0), None
                bpy.context.scene.collection.objects.link(c)
                copies.append(c)
            bpy.ops.object.select_all(action="DESELECT")
            for c in copies:
                c.select_set(True)
            bpy.context.view_layer.objects.active = copies[0]
            if len(copies) > 1:
                bpy.ops.object.join()
            c = copies[0]
            d = c.modifiers.new("lod", "DECIMATE")
            d.ratio = lod
            c.data = bpy.data.meshes.new_from_object(c.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            c.modifiers.clear()
            c.name = c.data.name = f"{self.name}_LOD1"
            c.parent = root
            rep["triangles"]["LOD1"] = tris(c)
            pieces["LOD1"] = c
        for n, p in self.sockets.items():
            e = bpy.data.objects.new(f"{self.name}_at_{n}", None)
            e.empty_display_size = .015
            e.location = P(*p)
            e.parent = root
            bpy.context.scene.collection.objects.link(e)
        bpy.context.view_layer.update()
        co = [o.matrix_world @ v.co for g, o in pieces.items() if g != "LOD1" for v in o.data.vertices]
        rep["size_m"] = dict(length=round(max(-c.y for c in co) - min(-c.y for c in co), 3), height=round(max(c.z for c in co) - min(c.z for c in co), 3), width=round(max(c.x for c in co) - min(c.x for c in co), 3))
        rep["sockets"] = self.sockets
        if "LOD1" in pieces:
            pieces["LOD1"].hide_render = True
        if preview:
            self._preview(out, co)
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{self.name}.blend"))
        bpy.ops.object.select_all(action="DESELECT")
        for o in [root, *root.children]:
            o.select_set(True)
        path = out / f"{self.name}.{fmt}"
        if fmt == "fbx":
            bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"MESH", "EMPTY"}, mesh_smooth_type="FACE", bake_anim=False, path_mode="COPY", embed_textures=True)
        else:
            bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=88, export_animations=False, export_yup=True, export_tangents=False)
        names = {o.name for o in root.children}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        (bpy.ops.import_scene.fbx if fmt == "fbx" else bpy.ops.import_scene.gltf)(filepath=str(path))
        lost = names - {o.name for o in bpy.data.objects}
        if lost:
            rep["errors"].append(f"missing after import: {sorted(lost)}")
        rep["file_kb"] = path.stat().st_size // 1024
        (out / f"{self.name}.json").write_text(json.dumps(rep, indent=1))
        print("WEAPON", json.dumps(rep))
        if rep["errors"]:
            raise SystemExit("; ".join(rep["errors"]))
        return rep

    def _preview(self, out, co):
        """Four views in neutral studio light. Look at them: a clean report does not mean a good shape."""
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples, sc.cycles.use_denoising = 48, True
        sc.render.resolution_x, sc.render.resolution_y = 1600, 800
        sc.view_settings.view_transform = "AgX"
        wd = bpy.data.worlds.new("studio")
        if wd.node_tree is None:
            wd.use_nodes = True
        next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.32, .34, .37, 1)
        sc.world = wd
        mid = P((max(-c.y for c in co) + min(-c.y for c in co)) / 2, (max(c.z for c in co) + min(c.z for c in co)) / 2)
        length = max(max(-c.y for c in co) - min(-c.y for c in co), 2.1 * (max(c.z for c in co) - min(c.z for c in co)))
        extra = []
        for at, power, size in (((-.8, -.5, .9), 26, .7), ((.9, .4, .7), 18, .9), ((0, .9, .5), 12, .4), ((-.2, -.9, -.6), 5, .8)):
            la = bpy.data.lights.new("key", "AREA")
            la.energy, la.size = power, size
            lo = bpy.data.objects.new("key", la)
            lo.location = mid + Vector(at)
            lo.rotation_euler = (mid - lo.location).to_track_quat("-Z", "Y").to_euler()
            extra.append(lo)
        cd = bpy.data.cameras.new("cam")
        cam = bpy.data.objects.new("cam", cd)
        extra.append(cam)
        for o in extra:
            sc.collection.objects.link(o)
        sc.camera = cam
        for name, at, lens in (("right", (-1.6, 0, .06), 1), ("left", (1.6, 0, .06), 1), ("rear", (-.62, .95, .45), .8), ("front", (.7, -.95, .28), .8)):
            v = Vector(at)
            cam.location = mid + v * max(.5, length)
            cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
            cd.angle = 2 * math.atan(length * .54 * lens / (v.length * max(.5, length)))
            cd.clip_start = .01
            sc.render.filepath = str(out / f"{self.name}_{name}.png")
            bpy.ops.render.render(write_still=True)
        for o in extra:
            bpy.data.objects.remove(o)


def _hex(t):
    a = (t * 6 % 1 - .5) * math.pi / 3
    return math.cos(math.pi / 6) / math.cos(a)


def out_dir(default="build"):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="weapon")
    p.add_argument("--out", default=default)
    p.add_argument("--size", type=int, default=2048, help="texture size")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--no-preview", action="store_true")
    a = p.parse_args(argv)
    return a


def demo():
    """A plain training pistol: enough to prove that every shape, pivot, bake and check works."""
    a = out_dir()
    w = Weapon("demo_pistol")
    w.plate("frame", [(-.045, .018, .004), (.115, .018, .002), (.115, .034), (-.050, .034, .003)], .024, "polymer", .0015)
    w.loft("grip", [(-.012, .022, .026, .0135, 4), (-.022, -.02, .025, .0145, 3.4), (-.036, -.07, .026, .0148, 3.6), (-.041, -.088, .027, .015, 5)], "stipple")
    w.ribbon("guard", [(.058, .020), (.062, .002), (.048, -.012), (.020, -.013), (.004, -.004)], .0032, .010, "polymer", r=.012)
    w.pin("takedown", .05, .026, -.0125, .003, .004, "steel", hexed=True)
    w.group("trigger", pivot=(.032, .020))
    w.ribbon("trigger", [(.032, .020), (.036, .010), (.033, .000)], .0035, .007, "steel")
    w.group("slide", pivot=(0, .045))
    slide = w.prism("slide", [(-.0125, .034), (.0125, .034), (.0125, .056), (.0085, .062), (-.0085, .062), (-.0125, .056)], -.052, .128, "steel", .0009, .0012)
    w.cut(slide, w.box("port", (.036, .016, .014), (.035, .060, -.008), "dark", 0), *[w.box(f"serr{i}", (.0022, .02, .004), (-.044 + i * .0055, .045, x), "dark", 0) for i in range(5) for x in (-.0135, .0135)])
    w.box("front sight", (.006, .006, .0035), (.118, .0645, 0), "steel", .0005)
    w.group("body")
    w.tube("barrel", [(.0, .0072), (.131, .0072), (.132, .0065), (.132, .0046), (.06, .0046), (.06, 0)], "bright", u=.047)
    w.group("magazine", pivot=(-.02, -.02))
    w.loft("magazine", [(-.014, .02, .019, .010, 6), (-.041, -.092, .019, .010, 6)], "steel")
    w.socket("muzzle", .132, .047)
    w.socket("eject", .035, .058, -.012)
    w.socket("grip", -.02, -.02)
    w.finish(a.out, size=min(a.size, 1024), samples=a.samples, preview=not a.no_preview, budget=12000)


if __name__ == "__main__":
    demo()
