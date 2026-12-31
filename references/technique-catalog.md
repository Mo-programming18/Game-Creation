# Technique Catalog

One line per technique. **Do not read it all**: search for the names you are considering, e.g. `grep -iE "gerstner|foam" references/technique-catalog.md`, or read one category. How to choose among them is in `technique-selection.md`; how to build them is in the guide named in the last column.

Cost: L, M, H for typical use, with the resource it loads. Engines: "all" means practical everywhere; names mark built-in support (UE Unreal, U Unity, G Godot, 3 Three.js/R3F); others need custom work.

## Modeling

| Technique | What it does | Use when | Not when | Needs | Engines | Cost | Test | Guide |
|---|---|---|---|---|---|---|---|---|
| Procedural modeling | Builds meshes from rules or code | Many variants, kits, buildings | One unique hero object | Parameters, seed | all; offline in Blender | L offline | Compare 20 variants for broken shapes | `procedural-generation.md` |
| High-poly modeling | Dense source mesh with real detail | Baking to a hero asset seen close | Never seen close; stylized flat look | Blender, bake | all, as bake source | none at run time | No bake artifacts at play distance | `blender-pipeline.md` |
| Subdivision surfaces | Smooths a clean cage | Smooth hard-surface or organic source | As a run-time mesh in most engines | Quad topology, creases | Blender | H triangles if exported | Silhouette smooth, count in budget | `procedural-generation.md` |
| Displacement | Moves vertices by a map | Silhouette visible: terrain, water | A normal map looks the same | Dense mesh, new normals | all in vertex shader; UE Nanite varies by version | M GPU vertex | Lighting follows the shape, no cracks | `procedural-generation.md` |
| Retopology | Rebuilds topology for games | Sculpts, scans, generated meshes, deforming parts | Static mesh already in budget | High source, bake | Blender | saves GPU | Deforms cleanly, bake matches | `blender-pipeline.md` |
| Procedural terrain | Height and biomes from noise | Large or replayable outdoor worlds | Small authored arena | Noise, chunks, collision | all; UE Landscape, U Terrain | M CPU and memory | Seams, slopes, reachability | `procedural-generation.md` |
| Modular assets | Snapping kit pieces | Buildings, interiors, cities | Organic or single landmark | Grid, pivots, trims | all | L with instancing | No gaps, repetition not noticed | `procedural-generation.md` |
| LOD | Cheaper meshes with distance | Assets seen near and far | Always near, or Nanite | Decimated meshes | all; UE, U, G automated | saves GPU | No visible pop while walking | `performance.md` |

## Materials and textures

| Technique | What it does | Use when | Not when | Needs | Engines | Cost | Test | Guide |
|---|---|---|---|---|---|---|---|---|
| PBR | Physically consistent shading | Realistic or semi-realistic look | Flat or toon style | Base color, roughness, metal, normal, IBL | all | M GPU | Reads right under 3 lights | `materials.md` |
| Base color | Pure surface color | Every material | Putting shadows or light in it | sRGB | all | memory | Values inside plausible range | `materials.md` |
| Normal maps | Fake small relief | Detail that does not alter silhouette | Large shapes, grazing close-ups | Tangents, right green channel | all | L | Lit from the side, bumps go out | `materials.md` |
| Roughness maps | Vary gloss | Nearly every realistic surface | Rarely | Linear data | all | L | Highlight breaks up when moving | `materials.md` |
| Displacement and parallax maps | Depth inside a surface | Cobbles, bricks near the camera | Mobile, silhouettes | Height map | UE, U built in; others by shader | M-H GPU pixel | No swimming at grazing angles | `materials.md` |
| Edge wear | Shows use on edges | Used metal, wood, concrete | New, clean or stylized items | Curvature or bevel mask | baked for all | none if baked | Worn where touched, not everywhere | `materials.md` |
| Decals | Projected marks | Bullet holes, dirt, signs | Hundreds overlapping | Pool, surface normal | UE, U, G; 3 mesh decals | M overdraw | No flicker, no stretch at corners | `materials.md` |
| Texture splatting | Blends terrain layers | Terrain, paths | Small props | Weight map | all | M samples | No obvious tiling, sharp borders | `materials.md` |

## Lighting and rendering

| Technique | What it does | Use when | Not when | Needs | Engines | Cost | Test | Guide |
|---|---|---|---|---|---|---|---|---|
| IBL and HDRI | Light and reflection from an environment | Any PBR scene | Unlit style | Prefiltered map | all | L | Metal is not black, no double sun | `lighting-rendering.md` |
| Shadow mapping | Real-time shadows | Nearly all 3D | Fully baked static scene | Bias, cascades | all | M-H GPU | No acne, detachment or shimmer | `lighting-rendering.md` |
| Directional shadows | Sun shadows by cascades | Outdoor | Interiors without sun | Distance limits | all; 3 needs a fitted or CSM helper | M-H | Stable when camera moves | `lighting-rendering.md` |
| Point and dynamic lights | Local moving light | Flash, lamps, fire | Static light that can be baked | Radius, falloff | all | H if shadowed | Frame time with maximum lights | `lighting-rendering.md` |
| Ray tracing | Accurate reflection, shadow, GI | High-end target, visible benefit | Mid or low hardware, web | RT hardware, denoiser, fallback | UE, U HDRP; limited elsewhere | H GPU | A/B at the same view, frame time | `lighting-rendering.md` |
| Ray marching | Steps through volumes or SDFs | Clouds, fog, shapes | Mesh or billboard is enough | Depth, noise | all by shader | H pixel | Cost at full-screen cover, banding | `lighting-rendering.md` |
| Volumetric lighting | Visible light in air | Horror, dust, forests | Bright clear scenes, mobile | Shadow data, fog | UE, U HDRP, G Forward+; 3 custom | H | Readability of enemies in it | `lighting-rendering.md` |
| God rays | Shafts from a source | Sun through openings | Light not in view | Occluders | all, screen-space | L-M | No popping when the sun leaves view | `lighting-rendering.md` |
| Rayleigh scattering | Sky color from physics | Time of day, flight | Fixed sky image | Sun angle | UE, U HDRP, G, 3 Sky | L-M | Noon blue, sunset red | `lighting-rendering.md` |
| ACES tone mapping | Film-like HDR to display | HDR realistic look | Exact brand or toon colors | HDR buffer | all | L | Applied once, bright hues acceptable | `lighting-rendering.md` |
| HDR rendering | Keeps values over 1 | Bloom, exposure, realism | Very low-end | Float targets | all | M memory, bandwidth | No banding or clipped sky | `lighting-rendering.md` |
| Bloom | Glow around bright areas | Emissive, sun, magic | To hide weak light | HDR | all | L-M | Off/on: only bright things glow | `lighting-rendering.md` |
| Fog | Depth and distance cover | Outdoor depth, mood | Hiding threats unfairly | Sky color match | all | L | Horizon blends, enemies visible | `lighting-rendering.md` |
| Depth of field | Blurs out of focus | Cutscene, aiming, photo mode | Normal play | Depth | all | M | Subject stays sharp in motion | `camera.md` |
| Color grading | Final color look | Unifying mood | Correcting wrong light | After tone mapping order known | all | L | Dark and bright scenes hold | `lighting-rendering.md` |
| Screen-space effects | AO, reflections, contact shadow from depth | Grounding, wet floors | Mobile, VR | Depth, normals | UE, U, G; 3 by passes | M | Edges of screen, halos | `lighting-rendering.md` |
| Planar reflections | True mirror of a plane | One calm water or floor plane | Rough or many planes | Extra scene render | UE, U custom, 3 Reflector | H, scene twice | No leak below plane, frame time | `environment-effects.md` |
| GPU instancing | Draws copies in one call | 50+ equal meshes | Unique or few | Shared mesh, material | all | saves CPU | Draw calls drop, culling works | `gpu-particles.md` |

## Animation

| Technique | What it does | Use when | Not when | Needs | Engines | Cost | Test | Guide |
|---|---|---|---|---|---|---|---|---|
| Skeletal animation | Bones deform a mesh | Characters, creatures | Rigid parts | Rig, weights | all | M CPU/GPU | No collapse at extreme poses | `animation.md` |
| State machine | Discrete movement states | Nearly all characters | Two states only | Clear transitions | all | L | Interrupt each state | `character-locomotion.md` |
| Blend space | Mixes clips by speed and direction | Analog movement | Single speed | Clips at known speed, synced phase | UE, U, G; 3 custom | L | No sliding between samples | `character-locomotion.md` |
| Root motion | Animation moves the body | Attacks, vaults, heavy units | Snappy control, simple netcode | Authored travel | all; 3 manual | L | Distance equals clip travel | `character-locomotion.md` |
| Motion matching | Picks the best pose from data | Large mocap set, realism | Few clips, small team | Minutes of mocap, engine support | UE; U and G via add-ons | M CPU, memory | Response time, foot quality | `character-locomotion.md` |
| Inverse kinematics | Solves limbs to a target | Feet on stairs, hands on props | As cure for bad clips | Targets, pole | UE, U Rigging, G modifiers, 3 solver | L-M | No pops at full stretch | `animation.md` |
| Hand IK | Keeps hands on a prop | Weapons, tools, wheels | During reload stage | Grip sockets | as IK | L | Hand stays within 1 cm | `animation.md` |
| Foot locking | Holds planted foot | Realistic movement seen close | Far characters, arcade speed | Contact data | UE partial; custom | L | Drift under 2 cm | `animation.md` |
| Gait systems | Step timing by speed | Creatures, robots, varied speeds | Humans with good clips | Foot homes | custom | L-M | No crossed legs in turns | `animation.md` |
| Stride warping | Scales stride to speed | 15-40 percent mismatch, more only if no clip exists | Large mismatch | IK legs, pelvis | UE; custom | L | Knees natural at limits | `animation.md` |
| Motion warping | Bends root motion to a target | Vault, finisher, door | Free movement | Marked window | UE plugin; U MatchTarget; custom | L | Ends within 2 cm, no slide | `animation.md` |
| Inertialization | Decays the pose difference | Frequent interrupts | Long similar blends | Pose and velocity | UE; custom | L | Rapid state changes without pop | `animation.md` |
| Counter rotation | Spine offsets hip turn | Strafe while aiming | No aim direction | 3-4 spine bones | UE Orientation Warping; custom | L | Chest on target all directions | `animation.md` |
| Additive lean | Tilts with acceleration | Running, riding, driving | Stiff characters by design | Smoothed acceleration | all | L | Returns to zero, no jitter | `animation.md` |
| Anticipation | Short wind-up | Attacks, jumps, enemy tells | Delaying player input too long | Clip timing | all | none | Input to motion under 100 ms | `animation.md` |
| Overlapping action | Parts follow late | Hair, gear, hands | Mechanical units | Spring bones | all | L | Settles, survives teleport | `animation.md` |
| Hang time | Slower apex | Platformer, hero jumps | Strict simulation | Gravity curve | all | none | Same height at 30 and 144 fps | `game-feel.md` |
| Landing recovery | Absorbs impact | Any jump seen in third person | Speed platformer, unless cancelable | Fall speed | all | L | Scaled, cancelable | `animation.md` |
| Kinetic chain | Force moves hip to hand | Punch, throw, swing | Tiny on-screen characters | Clip or layered timing | all | none | Hips lead in slow motion | `animation.md` |
| Active ragdoll | Physics follows animation | Hero reactions, physical comedy | Crowds, mobile | Tuned motors | UE, U; G custom | H CPU | Stable 5 min, recovers | `animation.md` |
| Cloth simulation | Moving fabric | Hero cape, flags | Spring bones suffice | Pins, colliders | UE, U; G SoftBody; 3 custom | M-H CPU | No tearing through at sprint | `animation.md` |

## Camera

| Technique | What it does | Use when | Not when | Needs | Engines | Cost | Test | Guide |
|---|---|---|---|---|---|---|---|---|
| Chase camera | Follows behind | Third person, driving | Fixed-view games | Boom, collision | all | L | Back to wall, fast turns | `camera.md` |
| Smooth follow and lag | Dampens motion | Third person | Aim rotation | Frame-independent damping | all | L | Same at 30 and 144 fps | `camera.md` |
| Collision avoidance | Keeps view out of walls | Any boom camera | Free ortho views | Sphere cast | all | L | Corners, thin poles | `camera.md` |
| Contextual framing | Presets by situation | Aim, vistas, interiors | Tiny games | Zones, priorities | all; U Cinemachine | L | No flicker on borders | `camera.md` |
| Camera shake | Impact feedback | Explosions, heavy hits | Constant fire, sensitive players | Trauma model, option | all | L | Aim unaffected, can disable | `camera.md` |
| Cinematic sequence | Directed shots | Intro, finale, reveal | Interrupting play often | Shot list, skip | UE Sequencer, U Timeline, G AnimationPlayer | L | Clean return, skip anywhere | `camera.md` |

## Physics and destruction

| Technique | What it does | Use when | Not when | Needs | Engines | Cost | Test | Guide |
|---|---|---|---|---|---|---|---|---|
| Rigid bodies | Simulated solids | Props, debris | Player movement by default | Colliders, mass | all; 3 with Rapier | M CPU | Rest without jitter, fps change | `physics-destruction.md` |
| Collision systems | Shapes, layers, queries | All games | - | Layer plan | all | L-M | Edge walk, fast objects | `physics-destruction.md` |
| Raycast suspension | Springs on rays | Arcade to semi-real vehicles | Full simulation, on-rail | Fixed step | all | L | Curbs, jumps, rollover | `physics-destruction.md` |
| Procedural destruction | Breaks at run time | Hit place matters | Pre-fractured is enough | Closed meshes | UE Chaos; custom | H CPU spikes | Worst case spike | `physics-destruction.md` |
| Voronoi fracture | Splits into cells | Concrete, glass, stone | Metal (bends), cloth | Closed mesh | Blender script; UE | L if offline | Volume kept, pieces sealed | `physics-destruction.md` |
| Buoyancy | Floats by samples | Boats, props in water | Decor only | Same wave function | all; UE Water | L | Rest line right, storm stable | `physics-destruction.md` |

## Environment

| Technique | What it does | Use when | Not when | Needs | Engines | Cost | Test | Guide |
|---|---|---|---|---|---|---|---|---|
| Vegetation instancing | Dense plants | Outdoor | Few hero plants | Instancing, wind, LOD | all; UE, U tools | M-H overdraw | Densest view frame time | `environment-effects.md` |
| Dynamic weather | One state drives all | Weather matters to play or mood | Short indoor game | State controller | all | M | Every state and transition | `environment-effects.md` |
| Rain | Streaks, splashes, wetness | Outdoor mood | Indoors without occlusion | Occlusion, wet shader | all | M overdraw | None under roofs, enemies visible | `environment-effects.md` |
| Lightning | Flash and bolt | Storms, abilities | Photosensitive risk without option | Light, thunder delay | all | L | Delay fits distance, option works | `gpu-particles.md` |
| Volumetric clouds | 3D clouds | Flight, changing sky | Sky seldom seen | Ray march, temporal | UE, U HDRP; custom | H GPU | Quarter-res quality, ghosting | `environment-effects.md` |
| Gerstner waves | Sharp moving crests | Sea, lakes | Puddles, pools | Dense grid | all; UE, U Water | L-M vertex | No loops, buoyancy matches | `environment-effects.md` |
| Foam shader | Shore and crest foam | Coast, rapids | Still water | Depth, noise | all | L | Not a hard white band | `environment-effects.md` |
| Procedural generation | Creates layouts | Replay, scale | Story-tight levels | Seed, validation | all | M load time | 1000 seeds solvable | `procedural-generation.md` |
| Crowd instancing | Many animated agents | 50+ characters | Few, close | Baked animation | UE, U; 3 custom | saves CPU | Not in unison | `gpu-particles.md` |

## Gameplay

| Technique | What it does | Use when | Not when | Needs | Engines | Cost | Test | Guide |
|---|---|---|---|---|---|---|---|---|
| Hit stop | Freezes on impact | Melee, heavy hits | Rapid fire, online global time | Time owner | all | none | Input kept, music steady | `game-feel.md` |
| Near miss | Rewards or warns of a close pass | Shooters, racing | Slow games | Closest approach | all | L | Never on real hits | `game-feel.md` |
| Coyote time | Late jump allowed | Platforming | No jumping | Timer | all | none | No double jump | `game-feel.md` |
| Input buffering | Early press kept | Action, platform, fighting | Turn-based | Timer | all | none | Fires once | `game-feel.md` |
| Ghost mechanics | Replays a run | Racing, time trial | No repeated route | Recorder, versioning | all | L | Matches the original path | `game-feel.md` |
| Catch-up AI | Keeps rivals near | Casual racing | Simulation, ranked | Skill parameter | all | L | Not noticeable, capped | `game-feel.md` |
| Combo systems | Chains moves | Melee, scoring | Single action games | Move data | all | L | Every branch reachable | `game-feel.md` |
| Instant restart | Back in under 1 s | Hard, short attempts | Long consequence games | Reset per system | all | L | 100 restarts, no leaks | `game-feel.md` |
| Bullet time | Slows the world | Power moment, aim help | Multiplayer | Time owner, interpolation | all | L | Smooth motion, audio follows | `game-feel.md` |
| Behavior model | Decides NPC action | Any enemy or NPC | Static hazards | Perception | UE trees; all custom | M CPU | Debug view, stuck test | `ai-npc.md` |
| Attack tokens | Limits attackers | Groups of enemies | Swarm designs | Shared board | all | none | Released upon death | `ai-npc.md` |

## Audio

| Technique | What it does | Use when | Not when | Needs | Engines | Cost | Test | Guide |
|---|---|---|---|---|---|---|---|---|
| AI sound generation | Audio from a prompt | Realistic, specific one-shots | No approval for cost | Verified tool, license | files for all | none at run time | QA script and in-game check | `higgsfield-audio.md` |
| Audio synthesis | Builds sound from signals | UI, weather, engines, layers | Voices, animals | numpy or engine DSP | files; UE MetaSounds, Web Audio live | none if rendered | Spectrum, listening | `audio-production.md` |
| Procedural sound | Generated live from state | Engines, wind, endless variation | A few files suffice | Audio-thread DSP | UE, 3 Web Audio, G generator | M CPU | Parameter extremes, no crackle | `audio-production.md` |
| Foley | Recorded performance | Steps, cloth, handling | No quiet place or mic | Recorder, user time | files for all | none | Noise floor, variation | `audio-production.md` |
| Spatial positioning | Direction and distance | All 3D worlds | UI, music | Mono sources | all | L-M per voice | Eyes-closed pointing | `spatial-audio.md` |
| Attenuation | Level and tone by distance | All 3D sources | Global cues | Curves | all | L | 5, 100, 400 m | `spatial-audio.md` |
| Occlusion | Walls muffle | Stealth, shooters | Open arenas | Rays, filter | UE; others by rays | M CPU | Corner without jumps | `spatial-audio.md` |
| Reverb and echo | Sound of the space | Indoor/outdoor changes | Always-on wash | Zones or probing | all | M CPU shared | Room against field | `spatial-audio.md` |
| Dynamic mixing | Priorities by moment | Busy scenes | Quiet puzzle game | Buses, snapshots | all; 3 by gain nodes | L | Speech clear in combat | `audio.md` |
| Sound variation | Avoids repetition | Any repeated sound | Signature cues | 4-6 files, pitch | all | memory | 60 s of repetition | `audio.md` |
