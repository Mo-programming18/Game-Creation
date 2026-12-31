# Blender Asset Pipeline

## 1. Find out how Blender can be reached

Check in this order, and use the first that works:

1. **Local executable, headless.** Repeatable, private and free. Look on PATH, then `C:\Program Files\Blender Foundation\Blender *\blender.exe`, `/Applications/Blender.app/Contents/MacOS/Blender`, `/usr/bin/blender`, Snap, Flatpak, Steam. Confirm with `--version`.
2. **Connected Blender tools** driving the user's own Blender. Good for an open scene and viewport screenshots. Inspect the scene before changing it and never clear a user's file.
3. **Hosted Blender or image-to-3D services**, if connected. These upload content and may cost credits, so ask first. Generated meshes need retopology, scale and UV checks like any other source.
4. **None.** Write the complete `.py` script, tell the user the one command to run, and use engine primitives or code-built geometry with the final names and dimensions meanwhile. Report the assets as pending. Do not install Blender without permission.

Run headless as below. Put Blender flags before `--`, script arguments after it.

```
blender -b --factory-startup --python-exit-code 1 --python build_asset.py -- --out build/
```

Without `--python-exit-code 1` Blender exits successfully even when the script failed.

## 2. Plan the asset

Record in `templates/asset-manifest.md`: purpose, distance seen, dimensions in meters, pivot, triangle budget (`performance.md`), materials, collision, LODs, sockets or moving parts, target path. If the game needs only a shape in the background, build a simple one. Build the whole kit's grey-box first and check scale in the engine before detailing.

## 3. Model

- Meters, Z up, front facing -Y (becomes +Z in glTF). Origin where the engine needs it: base center for props, hinge for doors, corner for modular walls, grip for weapons.
- Silhouette first, then secondary shapes, then bevels. Spend triangles on the outline, not on flat areas.
- Bevel visible hard edges (1-3 cm on furniture scale, 1-2 segments) with weighted normals.
- Avoid the primitive look: vary proportions, add thickness, joints, supports, trims, wear. Compare to references for real dimensions: door 0.9 x 2.1 m, step 0.17-0.18 m rise, table 0.75 m, person 1.75 m.
- Separate moving parts as child objects with proper pivots: slide, magazine, trigger, wheels, doors.
- Use `bmesh` and `bpy.data` in scripts over `bpy.ops` where possible; operators depend on context and break in headless mode.

Minimal pattern, which runs on Blender 4.x and 5.x:

```python
import bpy, bmesh, sys
from pathlib import Path

out = Path(sys.argv[sys.argv.index("--") + 2]).resolve()
out.mkdir(parents=True, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

def material(name, color, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

def box(name, size, center, mat, bevel=0.02):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = [v.co[i] * size[i] + center[i] for i in range(3)]
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2,
                    affect="EDGES", profile=0.5)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:                      # box projection, 1 UV = 1 m
        a = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = [(c.y, c.z), (c.x, c.z), (c.x, c.y)][a]
        f.smooth = True
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("WN", "WEIGHTED_NORMAL").keep_sharp = True
    return ob

wood = material("M_Wood", (0.35, 0.2, 0.1), 0.75)
box("Crate", (1, 1, 1), (0, 0, 0.5), wood)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "crate.blend"))
```

### By asset type

| Asset | Method and what to get right |
|---|---|
| Weapon | From side-view proportions; separate magazine, slide or bolt, trigger; empties for muzzle, ejection, grips, sight; high to low bake for first person |
| Building | Modular kit on the grid, openings that fit the capsule and camera, simple collision, interior only if entered |
| Vehicle | Body, wheels with centered pivots, simple convex collision, origin at ground center |
| Prop | Reuse materials, one collision hull, breakable version if the game breaks it |
| Terrain | Height data from code or displaced grid, split into chunks, exported height for physics |
| Vegetation | See `environment-effects.md` |
| Character | Hard to do well by script. Stylized or mechanical: model, rig, weight, test bends. Realistic human: begin with a licensed or generated base mesh, then retopologize, fit rig and textures; tell the user the quality limit |

**Retopology:** for sculpted, scanned or generated meshes. Static: voxel remesh, then decimate by planar and collapse. Deforming: quads with loops around eyes, mouth, shoulders, elbows and knees; QuadriFlow as a start, joints by hand. Then bake the original onto the new mesh.

## 4. UV, bake and texture

- Unwrap hero props (seams, or Smart UV as a fallback); box-project architecture for tileables.
- **Procedural Blender shader nodes do not export.** glTF carries only image textures and constant values wired into Principled BSDF. `scripts/blender_bake.py` bakes them, or a high-poly source, into base color, ORM and normal maps and returns a `.blend` with one exportable material:

```
blender -b --factory-startup --python-exit-code 1 --python scripts/blender_bake.py -- \
  --input build/crate.blend --object Crate --high CrateHigh --extrusion 0.03 --output build/baked/crate.blend
```

- Look at the maps afterwards. Dark patches or skewed detail mean that the extrusion is too small or too large, or that parts of the source touch: separate them, or raise it in 1 cm steps.
- Metallic has no bake pass of its own; the script routes it through emission. Do the same in custom bakes.

## 5. Rig and animate

Few deform bones, clear names, roll consistent, max 4 influences per vertex, weights normalized. Name actions as the engine will call them. Bake constraints and IK to keys before exporting. Export at 30 or 60 fps with matching scene rate. Prefer mechanical and prop animation; see `animation.md` on the limits for human motion.

## 6. Validate and export

```
blender -b --factory-startup --python-exit-code 1 --python scripts/blender_asset.py -- \
  --input build/crate.blend --output game/assets/crate.glb --engine three \
  --lods 0.5,0.25 --collision convex --max-tris 2000 --report build/crate.json
```

The script applies modifiers and transforms, checks scale, UVs, manifoldness, materials and budget, makes LODs and collision with the engine's naming, exports GLB, glTF or FBX, and re-imports to confirm. It exits non-zero on errors. Run with `--help` after `--` for options. A single hull fills in doorways and arches: use `--collision none` there and supply several simple hulls or static triangle collision.

| Engine | Format | Collision name | LOD |
|---|---|---|---|
| Unreal | FBX, or GLB for static | `UCX_<mesh>_00` | Import separately or generate; Nanite |
| Unity | FBX (GLB with package) | `COL_<mesh>`, set by importer | `_LOD0..n` |
| Godot | GLB | suffix `-convcolonly` | Automatic on import |
| Three.js / R3F | GLB | `COL_<mesh>`, set in code | `_LOD0..n`, build `THREE.LOD` |

OBJ is for static geometry exchange only: no rig, animation or PBR.

For breakables, `scripts/blender_fracture.py` cuts a closed mesh into Voronoi pieces with an inner material, volume and neighbor data. It prints how much volume was kept (expect 1.0) and how many pieces are unsealed (expect 0; try another seed otherwise).

## 7. Integrate it

Import into the project, assign to the real scene object or spawner, replace the stand-in, connect collision, sockets, materials and LODs in the way the engine file describes, and clear old references. An unreferenced file in the asset folder does not count.

## 8. Look at it

Render at least one view from the game camera's angle and height and open the image. Script success does not show inverted normals, wrong proportions or stretched textures. Then load it in the engine next to the player for scale, light response, collision and pivot. The render engine id is `BLENDER_EEVEE_NEXT` in 4.2-4.5 and `BLENDER_EEVEE` in earlier versions and 5.x; `BLENDER_WORKBENCH` is quick for shape checks.

Keep the `.blend` or the build script in the project so that the asset can be changed later.
