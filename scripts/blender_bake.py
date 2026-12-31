"""Bake a mesh's materials (or a high-poly source) into game textures.

blender -b --factory-startup --python-exit-code 1 --python blender_bake.py -- \
    --input a.blend --object Crate --output baked/crate.blend --size 1024 \
    [--high CrateHigh] [--maps basecolor,orm,normal,emission] [--extrusion 0.02]

Procedural nodes do not export to games; this turns them into images. Writes
<name>_basecolor/orm/normal/emission.png and a new .blend where the object has one
exportable material. ORM is glTF layout: R occlusion, G roughness, B metallic.
Baking rebuilds the UVs without overlap unless --keep-uv is given.
"""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="blender_bake.py")
    p.add_argument("--input", required=True, help=".blend")
    p.add_argument("--output", required=True, help=".blend; textures go beside it")
    p.add_argument("--object", required=True, help="game mesh that receives the textures")
    p.add_argument("--high", help="high-poly mesh to project from")
    p.add_argument("--maps", default="basecolor,orm,normal")
    p.add_argument("--size", type=int, default=1024)
    p.add_argument("--samples", type=int, default=32, help="for occlusion")
    p.add_argument("--extrusion", type=float, default=0.02, help="meters, with --high")
    p.add_argument("--keep-uv", action="store_true", help="only if UVs do not overlap")
    return p.parse_args(argv)


def principled(mat):
    if mat.node_tree is None:
        mat.use_nodes = True
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


class Emit:
    """Temporarily shows one Principled input as emission, so it bakes without light."""

    def __init__(self, mats, socket):
        self.undo = []
        for m in mats:
            b, nt = principled(m), m.node_tree
            out = nt.get_output_node("CYCLES") or nt.get_output_node("ALL")
            if b is None or out is None:
                sys.exit(f"{m.name}: needs a Principled BSDF and an output node")
            old = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].links else None
            em, sock = nt.nodes.new("ShaderNodeEmission"), b.inputs[socket]
            if sock.links:
                nt.links.new(sock.links[0].from_socket, em.inputs["Color"])
            else:
                v = sock.default_value
                em.inputs["Color"].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
            if socket == "Emission Color":
                s = b.inputs["Emission Strength"]
                em.inputs["Strength"].default_value = 1.0 if s.links or s.default_value > 0 else 0.0
            nt.links.new(em.outputs[0], out.inputs["Surface"])
            self.undo.append((nt, em, old, out))

    def restore(self):
        for nt, em, old, out in self.undo:
            nt.nodes.remove(em)
            if old:
                nt.links.new(old, out.inputs["Surface"])


def main():
    a = parse()
    src, dst = Path(a.input).resolve(), Path(a.output).resolve()
    maps = [m.strip() for m in a.maps.split(",") if m.strip()]
    if src == dst:
        sys.exit("Input and output must differ")
    if set(maps) - {"basecolor", "orm", "normal", "emission"}:
        sys.exit("--maps accepts basecolor, orm, normal, emission")
    bpy.ops.wm.open_mainfile(filepath=str(src))
    low, high = bpy.data.objects.get(a.object), bpy.data.objects.get(a.high) if a.high else None
    if low is None or low.type != "MESH" or (a.high and (high is None or high.type != "MESH")):
        sys.exit("Object not found: " + ", ".join(o.name for o in bpy.data.objects if o.type == "MESH"))
    dst.parent.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    for o in bpy.data.objects:                     # other objects would shade the occlusion
        o.hide_render = o not in (low, high)
    for o in filter(None, (low, high)):
        o.hide_set(False)
        o.hide_viewport = False
    for o in bpy.context.view_layer.objects:
        o.select_set(o in (low, high))
    bpy.context.view_layer.objects.active = low

    if low.data.users > 1:
        low.data = low.data.copy()
    source = high or low
    if not [m for m in source.data.materials if m]:
        sys.exit(f"{source.name} has no material to bake")
    if not a.keep_uv:
        if len(low.data.uv_layers) >= 8:
            sys.exit("No free UV layer for baking")
        layer = low.data.uv_layers.new(name="Baked", do_init=False)
        low.data.uv_layers.active = layer
        if high:
            high.select_set(False)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=8 / a.size,
                                 margin_method="FRACTION")
        bpy.ops.object.mode_set(mode="OBJECT")
        if high:
            high.select_set(True)
    elif not low.data.uv_layers:
        sys.exit("--keep-uv given but the object has no UVs")
    # Materials may read the old UVs implicitly; bind them before "Baked" becomes the default.
    if not a.keep_uv and not high and len(low.data.uv_layers) > 1:
        first = low.data.uv_layers[0].name
        for m in filter(None, low.data.materials):
            principled(m)
            nt = m.node_tree
            for n in list(nt.nodes):
                if n.type == "TEX_IMAGE" and not n.inputs["Vector"].links:
                    u = nt.nodes.new("ShaderNodeUVMap")
                    u.uv_map = first
                    nt.links.new(u.outputs[0], n.inputs["Vector"])
                elif n.type == "TEX_COORD" and n.outputs["UV"].links:
                    u = nt.nodes.new("ShaderNodeUVMap")
                    u.uv_map = first
                    for link in list(n.outputs["UV"].links):
                        nt.links.new(u.outputs[0], link.to_socket)

    if not [m for m in low.data.materials if m]:   # a bake target needs some material
        low.data.materials.clear()
        low.data.materials.append(bpy.data.materials.new("bake_target"))
    if any(m is None for m in low.data.materials):
        sys.exit(f"{low.name} has an empty material slot")
    targets = list(dict.fromkeys(low.data.materials))
    sources = [m for m in dict.fromkeys(source.data.materials) if m]
    scene.render.bake.margin = 4                   # half the gap between islands
    scene.render.bake.use_selected_to_active = bool(high)
    scene.render.bake.use_cage = bool(high)        # smooth rays: no gaps at hard edges
    scene.render.bake.cage_extrusion = a.extrusion
    scene.render.bake.max_ray_distance = a.extrusion * 3
    scene.render.bake.use_clear = True

    def bake(name, kind, color=False, samples=1):
        img = bpy.data.images.new(f"{low.name}_{name}", a.size, a.size, alpha=False)
        img.colorspace_settings.name = "sRGB" if color else "Non-Color"
        nodes = []
        for m in targets:
            principled(m)
            n = m.node_tree.nodes.new("ShaderNodeTexImage")
            n.image = img
            for x in m.node_tree.nodes:
                x.select = x == n
            m.node_tree.nodes.active = n
            nodes.append((m, n))
        scene.cycles.samples = samples
        bpy.ops.object.bake(type=kind)
        for m, n in nodes:
            m.node_tree.nodes.remove(n)
        return img

    def emit(name, socket, color=False):
        e = Emit(sources, socket)
        try:
            return bake(name, "EMIT", color)
        finally:
            e.restore()

    def pixels(img):
        v = np.empty(a.size * a.size * 4, np.float32)
        img.pixels.foreach_get(v)
        return v.reshape(-1, 4)

    made = {}
    if "basecolor" in maps:
        made["basecolor"] = emit("basecolor", "Base Color", True)
    if "orm" in maps:
        parts = [bake("ao", "AO", samples=a.samples), emit("rough", "Roughness"), emit("metal", "Metallic")]
        img = bpy.data.images.new(f"{low.name}_orm", a.size, a.size, alpha=False)
        img.colorspace_settings.name = "Non-Color"
        px = np.ones((a.size * a.size, 4), np.float32)
        for i, part in enumerate(parts):
            px[:, i] = pixels(part)[:, 0]
            bpy.data.images.remove(part)
        img.pixels.foreach_set(px.ravel())
        made["orm"] = img
    if "normal" in maps:
        made["normal"] = bake("normal", "NORMAL")
    if "emission" in maps:
        made["emission"] = emit("emission", "Emission Color", True)

    mat = bpy.data.materials.new(f"M_{low.name}_Baked")
    bsdf, nt = principled(mat), mat.node_tree
    for name, img in made.items():
        path = dst.parent / f"{low.name}_{name}.png"
        img.filepath_raw, img.file_format = str(path), "PNG"
        img.save()
        lum = pixels(img)[:, :3]
        print(f"{path.name}: mean {np.round(lum.mean(0), 3)} spread {np.round(lum.std(0), 3)}")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        if name == "basecolor":
            nt.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
        elif name == "emission":
            nt.links.new(tex.outputs[0], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 1
        elif name == "normal":
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(tex.outputs[0], nm.inputs["Color"])
            nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
        else:
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(tex.outputs[0], sep.inputs[0])
            nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
            nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
            # The exporter reads occlusion from a node group with this exact name.
            g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
            g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
            group = nt.nodes.new("ShaderNodeGroup")
            group.node_tree = g
            nt.links.new(sep.outputs["Red"], group.inputs["Occlusion"])
    low.data.materials.clear()
    low.data.materials.append(mat)
    low.data.polygons.foreach_set("material_index", [0] * len(low.data.polygons))
    if not a.keep_uv:                              # glTF texture slot 0 must be the baked UVs
        for layer in [l.name for l in low.data.uv_layers if l.name != "Baked"]:
            low.data.uv_layers.remove(low.data.uv_layers[layer])
    if high:
        bpy.data.objects.remove(high, do_unlink=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(dst))
    print(f"wrote {dst}")


main()
