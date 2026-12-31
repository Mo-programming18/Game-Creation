"""Cut a closed mesh into Voronoi pieces for breakable objects.

blender -b --factory-startup --python-exit-code 1 --python blender_fracture.py -- \
    --input wall.blend --output wall_broken.glb --pieces 24 --seed 7 \
    [--object Wall] [--impact 0,0,1.2 --focus 0.6] [--grain 1,1,6]

Coordinates are meters from the object's origin along its own (Blender) axes.
Each piece gets
custom properties (glTF extras): volume_fraction and neighbors, for mass and
for support graphs. --grain stretches pieces along an axis, e.g. wood
fibers. For a thin wall, stretch across its thickness so pieces go right through.
"""
import argparse
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def vec(text):
    v = [float(x) for x in text.split(",")]
    if len(v) != 3:
        raise argparse.ArgumentTypeError("expected x,y,z")
    return Vector(v)


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="blender_fracture.py")
    p.add_argument("--input", required=True, help=".blend .glb .gltf")
    p.add_argument("--output", required=True, help=".glb")
    p.add_argument("--object", help="mesh name; default is the only mesh")
    p.add_argument("--pieces", type=int, default=16)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--impact", type=vec, help="x,y,z where pieces get smaller")
    p.add_argument("--focus", type=float, default=0.6, help="share of seeds near the impact")
    p.add_argument("--grain", type=vec, default=Vector((1, 1, 1)), help="stretch per axis")
    return p.parse_args(argv)


def inside(tree, p):
    """Majority vote of ray parity in three directions."""
    votes = 0
    for d in (Vector((1, .013, .027)), Vector((.021, 1, .017)), Vector((.011, .023, 1))):
        d, origin, hits = d.normalized(), p.copy(), 0
        while hits < 1000:
            loc, *_ = tree.ray_cast(origin, d)
            if loc is None:
                break
            hits += 1
            origin = loc + d * 1e-5
        votes += hits % 2
    return votes >= 2


def seal(bm, n, tiny):
    """Cap the cut. The solid was closed before, so every open edge is ours."""
    def rim():
        return [e for e in bm.edges if e.is_boundary]

    edges = rim()
    if not edges:
        return []
    # Hairline edges make the fill skip loops, so merge them first.
    bmesh.ops.dissolve_degenerate(bm, dist=tiny, edges=edges)
    old = set(bm.faces)
    bmesh.ops.triangle_fill(bm, edges=rim(), use_beauty=True, normal=n)
    if rim():
        bmesh.ops.holes_fill(bm, edges=rim(), sides=0)
    if any(not e.is_manifold for e in bm.edges):
        # Start the cap over with plain polygons, one per loop.
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in old], context="FACES_ONLY")
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
        bmesh.ops.holes_fill(bm, edges=rim(), sides=0)
    return [f for f in bm.faces if f not in old]


def main():
    a = parse()
    if a.pieces < 2:
        sys.exit("--pieces must be at least 2")
    if min(a.grain) <= 0:
        sys.exit("--grain values must be positive")
    src, dst = Path(a.input).resolve(), Path(a.output).resolve()
    if src == dst:
        sys.exit("Input and output must differ")
    if dst.suffix.lower() != ".glb":
        sys.exit("--output must be a .glb file")
    if src.suffix.lower() == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(src))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(src))

    meshes = [o for o in bpy.context.view_layer.objects if o.type == "MESH"]
    if a.object:
        meshes = [o for o in meshes if o.name == a.object]
    if len(meshes) != 1:
        sys.exit(f"Need exactly one mesh, found {len(meshes)}; use --object")
    ob = meshes[0]
    deps = bpy.context.evaluated_depsgraph_get()
    base = bmesh.new()
    base.from_mesh(ob.evaluated_get(deps).to_mesh())
    # Bake scale in, or cells would be squashed along with the object.
    place = ob.matrix_world.copy()
    loc, rot, scale = place.decompose()
    for v in base.verts:
        v.co = Vector(v.co[i] * scale[i] for i in range(3))
    place = Matrix.LocRotScale(loc, rot, None)
    # glTF splits vertices at seams; weld them so the solid is closed again.
    bmesh.ops.remove_doubles(base, verts=base.verts[:], dist=1e-5)
    if any(not e.is_manifold for e in base.edges):
        sys.exit(f"{ob.name} is not a closed mesh. Fill holes or join parts first.")
    original = base.calc_volume(signed=True)
    if original < 0:
        bmesh.ops.reverse_faces(base, faces=base.faces[:])
        original = -original
    if original < 1e-12:
        sys.exit(f"{ob.name} has no volume")

    # Work in a space squeezed along the grain; pieces stretch when mapped back.
    g = a.grain
    for v in base.verts:
        v.co = Vector(v.co[i] / g[i] for i in range(3))
    lo = Vector(min(v.co[i] for v in base.verts) for i in range(3))
    hi = Vector(max(v.co[i] for v in base.verts) for i in range(3))
    diag = (hi - lo).length
    tree = BVHTree.FromBMesh(base)
    rng = random.Random(a.seed)
    impact = Vector(a.impact[i] / g[i] for i in range(3)) if a.impact else None
    seeds, tries = [], 0
    while len(seeds) < a.pieces and tries < a.pieces * 2000:
        tries += 1
        if impact is not None and rng.random() < a.focus:
            p = impact + Vector(rng.gauss(0, diag * 0.12) for _ in range(3))
        else:
            p = Vector(rng.uniform(lo[i], hi[i]) for i in range(3))
        if inside(tree, p) and all((p - s).length > diag * 1e-3 for s in seeds):
            seeds.append(p)
    if len(seeds) < 2:
        sys.exit("Could not place seeds inside the mesh; check --impact and --focus")

    # Faces made by cuts use their own material slot.
    mats = [m for m in ob.data.materials] or [bpy.data.materials.new("M_Surface")]
    inner = bpy.data.materials.get(f"{ob.name}_Inner") or bpy.data.materials.new(f"{ob.name}_Inner")
    inner_slot = len(mats)

    pieces, links, unsealed = [], {}, 0
    for i, s in enumerate(seeds):
        bm = base.copy()
        tag = bm.faces.layers.int.new("cut")
        uv = bm.loops.layers.uv.verify()
        others = sorted((j for j in range(len(seeds)) if j != i),
                        key=lambda j: (seeds[j] - s).length)
        for j in others:
            if not bm.verts:
                break
            gap = seeds[j] - s
            if gap.length / 2 > max((v.co - s).length for v in bm.verts):
                break
            n = gap.normalized()
            bmesh.ops.bisect_plane(
                bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=diag * 1e-7,
                plane_co=(seeds[j] + s) / 2, plane_no=n, clear_outer=True)
            caps = seal(bm, n, diag * 1e-6)
            ax = max(range(3), key=lambda k: abs(n[k]))
            u, w = [k for k in range(3) if k != ax]
            for f in caps:
                if f.is_valid:
                    f.normal_update()
                    f[tag] = j + 1
                    f.material_index = inner_slot
                    f.smooth = False
                    if f.normal.dot(n) < 0:
                        f.normal_flip()
                    for l in f.loops:
                        l[uv].uv = (l.vert.co[u] * g[u], l.vert.co[w] * g[w])
        if len(bm.faces) < 4:
            bm.free()
            continue
        for v in bm.verts:
            v.co = Vector(v.co[k] * g[k] for k in range(3))
        vol = bm.calc_volume(signed=True)
        unsealed += any(not e.is_manifold for e in bm.edges)
        links[i] = {f[tag] - 1 for f in bm.faces if f[tag]}
        center = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        for v in bm.verts:
            v.co -= center
        bm.normal_update()
        me = bpy.data.meshes.new(f"{ob.name}_frag_{i:03d}")
        bm.to_mesh(me)
        bm.free()
        for m in mats + [inner]:
            me.materials.append(m)
        o = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(o)
        world = place.copy()
        world.translation = place @ center
        o.matrix_world = world
        o["volume_fraction"] = round(vol / original, 6)
        pieces.append((i, o, vol))
    base.free()

    made = {i for i, _, _ in pieces}
    for i, o, _ in pieces:
        near = {j for j in links[i] if j in made} | {j for j in made if i in links[j]}
        o["neighbors"] = ",".join(f"{ob.name}_frag_{j:03d}" for j in sorted(near))

    kept = sum(v for _, _, v in pieces) / original
    print(f"pieces={len(pieces)} volume_kept={kept:.4f} unsealed={unsealed}")
    if abs(kept - 1) > 0.02:
        sys.exit("Pieces do not add up to the original volume. The mesh likely "
                 "intersects itself; clean it up (remesh or boolean union) and retry.")

    bpy.context.view_layer.update()
    chosen = {o for _, o, _ in pieces}
    for o in bpy.context.view_layer.objects:
        o.select_set(o in chosen)
    dst.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(dst), export_format="GLB",
                              use_selection=True, export_extras=True)
    print(f"wrote {dst}")


main()
