# Mesh2Motion: Library Rigs and Clips

Mesh2Motion is a free, open web app that puts one of nine ready skeletons into a model, skins it and exports it with clips from its library. Facts below come from its source and files (commit 342da14) and from the live site, January 2027. Look at the current list before promising a clip.

App: `https://app.mesh2motion.org` (pages `create`, `retarget/`, `composer/`). Source: `https://github.com/Mesh2Motion/mesh2motion-app`, source files of the art: `https://github.com/Mesh2Motion/mesh2motion-assets`.

## When to use it

| Situation | Use |
|---|---|
| Unrigged human, or an animal close to one of its rigs, needing common moves | Yes |
| The project's rig already has good clips | No: keep them |
| Character on another skeleton (Mixamo, Unreal, own rig) needs one clip | `scripts/blender_retarget.py`, or the app's retarget page |
| Body plan without a rig: six legs, centaur, many arms | No: own rig, see `rigging.md`, moves with `scripts/glb_motion.py` |
| Rigid machine, door, turret | No: animate nodes |
| Ape, bear, lion, monster, giant | The nearest rig for the skeleton, own moves for what makes the creature (`creature-animation.md`) |
| Faces, lip sync, cloth | No: it has none |

## Rigs and clips

| Rig | Clips | Good for | Gaps |
|---|---|---|---|
| human | 250, of them 13 with root motion | People, robots, apes as a skeleton | |
| fox | 21 | Dogs, cats, wolves, lions, bears | No hit, no roar |
| horse | 14 | Hoofed animals | No hit |
| bird | 9 | Birds that hop and fly | No hit |
| dragon | 12 | Four legs and wings; walk, take-off, flap, glide, land, fire breath | No run |
| kaiju | 10 | Upright giant with a tail | No run |
| spider | 11 | Eight legs | |
| snake | 8 | Legless; its root is the head (`--hip head`) | |
| fish (shark) | 7 | Swimmers | |

A clip belongs to one rig. A fox clip never fits the horse rig, and a human clip on an ape rig moves but looks like a person in a costume. Clips turn bones and move the hip; except for the 13 they stay in place, so the game moves the body at the speed the clip was made for. Measure that with `scripts/blender_clip_report.py`. Several library loops do not close (fox Walk 21 degrees, Trot 27, horse Walk 21): `scripts/character_check.py` names them.

## Two routes

**A. In the app**, when a person places the joints, or when one quick character is enough:

1. Prepare the model (next section) and load it: GLB, glTF, FBX, DAE or ZIP. It is put on the floor, and models over about 2 units are **scaled down**: a 5.3 m lion came out 1.9 m high. Restore the size in the game or in Blender.
2. Turn it to face the viewer, choose the skeleton, for humans also the kind of hand.
3. Place the joints. This is manual: scale the rig, drag each joint to the middle of its limb, knees and elbows at the bend, with mirroring on. Finishing without this step exports too, and the skin then tears.
4. Look at the weights; paint where needed.
5. Play every clip you want on this very body before ticking it. Watch shoulders, hips, feet on the floor, and limbs passing through the body.
6. Download GLB (FBX presets exist for engines). Spaces in clip names become `_`.

Work happens in the browser and the model is not uploaded. Dialogs for a survey or an animation request do send text.

**B. By script**, when it must be repeatable, or nobody can drag joints. Download of the library (about 80 MB) needs the user's yes, unless they named the repository. Files: `static/assets/<rig>/skeleton.glb`, `model.glb`, `animations/*.glb`.

```
python scripts/blender_run.py scripts/blender_fit_rig.py -- --mesh lion.glb --skeleton lib/fox/skeleton.glb --output lion_rig.glb --write-joints joints.json --sheet look
# look at the pictures, correct joints.json, run again with --joints joints.json
python scripts/glb_clips.py add --to lion_rig.glb --clips lib/fox/animations/idle.glb lib/fox/animations/death.glb --output lion_anim.glb --stretch Death=1.5
python scripts/character_check.py lion_anim.glb --rig lib/fox/skeleton.glb --need Idle,Death
```

`glb_clips.py` refuses a clip when bones are missing or their axes differ by more than 12 degrees. Do not force it: that is the twisted body you would see later. Retarget instead. One exception: in the app's own cat, dog, panda and horse variations of the fox body only the ears differ (15-37 degrees); there `--max-axis 40` is fine, after a look at the ears.

## Preparing the model in Blender

- One closed body where possible, loops at the joints, one material per mesh (the app splits meshes with several).
- Scale and rotation applied, feet at height 0, facing +Z in glTF (-Y in Blender), arms and legs apart from the body, symmetric rest pose.
- No old armature, no dots in bone names: Three.js removes them.
- **Importing a library rig into Blender: set `bone_heuristic="BLENDER"`.** The other choices turn the bone axes by up to 180 degrees, and every library clip breaks on export.

## Into the game

- Files of the library are compressed with Meshopt. Three.js needs `loader.setMeshoptDecoder(MeshoptDecoder)` for them; files written by `glb_clips.py` are plain. The exported file of the app loaded in Three.js without a decoder.
- Playback, blending, events and crowds: `templates/character-animator.mjs` for Three.js; in a React Three Fiber project drei's `useGLTF` and `useAnimations` may do for simple playback. Other engines: import the GLB or FBX as usual.
- Load one body with all its clips once, clone it with `SkeletonUtils.clone`.
- Take only the clips the game plays. Human fingers are many bones: `--drop` them for bodies seen from afar.

## Troubleshooting

| Seen | Cause | Fix |
|---|---|---|
| Limbs twisted, body folded | Bone axes changed on the way through Blender | `bone_heuristic="BLENDER"`, fit again |
| Skin tears at shoulder or hip | Joint outside the body, or weights from the wrong limb | Move the joint; fit script uses a closed copy for weights |
| Arms cross the body or stand off | Proportions differ from the library body | `--follow "upperarm\|lowerarm"`, or correct by key poses |
| Feet sink or float | Leg length | `glb_clips.py` corrects the hip; then foot IK |
| Feet slide | Body speed is not the clip's speed | Clip report, then speed-matched playback |
| Clip loads, nothing moves | Names differ, or no Meshopt decoder | `glb_clips.py list`, `glb_check.py` |
| Freezes at the loop end | Clip starts late, or ends do not match | `character_check.py` |
| Tiny in the game | The app scaled it down | Scale the parent, never the bones |

## License

Code MIT. Rigs, clips and most models CC0: no credit needed, a line of thanks is fair. **Exceptions among the sample bodies:** `sophia` CC BY-SA (Tysan Tan), `jay`, `sintel`, `bunny` CC BY (Blender Studio), fox and cat "Carrot" CC BY (David Revoy). Those need a credits entry, and share-alike binds changed versions. The folder `3d-models/CC-SA` of the assets repository is not CC0 either, and its motion-capture Blender plugin is GPL-3. Your own body with its rig and clips is free of all this. Record source and license in the asset manifest.
