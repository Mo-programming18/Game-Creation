# Validation

## 2.1.0: characters, creatures, Mesh2Motion

**Status: works as tested with Blender and Three.js.** Same machine and words as below. Tests ran on two throwaway games and on two original creatures, a 5.2 m gorilla and a lion.

| What | Result | Evidence |
|---|---|---|
| Library | Executed | All nine rigs: every clip read and put on the rig's own body, no errors. Sample bodies: human clips every tenth only in the last run. Cat, dog, panda and horse versions of the fox are refused at the default limit because of their ears, the zombie because it lacks finger bones |
| The live app | Partial | A lion was loaded, given the fox skeleton, and four clips exported; the file has no broken values and plays in Three.js. Joints were **not** placed by hand, so its skin stretches. The page logged one error about invalid positions, origin unknown. Retarget, composer and FBX export were not tried |
| Fit by script | Executed | Gorilla on the human skeleton, lion on the fox skeleton; joints corrected after pictures; file checks without errors |
| Written moves | Executed | Walks described as 1.30 and 1.35 m/s were measured at exactly that by a separate tool |
| New game | Executed | Small arena with player and giant: run, jump, roll, block, strike, charge, slam, death, sounds on clip times |
| Feet in the running game | Executed | Slip of planted feet, cm/s: human 10 walking, 18 sprinting; gorilla 4 and 17; lion 6 and 18. Halfway between two gaits 23 to 39, which can be seen up close. The goal of 2 cm per step is not proven for blends |
| Dragon | Executed | Library clips: walk, take-off, hover, glide, landing, idle |
| Existing game | Executed | The lion joined the trial shooter of 2.0.0: its 20 play checks and 11 rule tests still pass, 7 new ones too. Median frame 3.7 to 4.1 ms, within noise |
| Many creatures | Executed | 150 lions on the RTX 4050: 14 ms with real skeletons, 3.2 ms baked; baked and real picture equal in every pixel at three moments |
| Creature sounds | Partial | Made offline, file checks without errors, started in the game. Nobody listened |
| Free Higgsfield generation | Blocked | The account showed no free allowance, so nothing was generated or spent |
| Quality presets | Simulated | Starting values from experience; not measured on a game with all four |
| React Three Fiber, Unity, Unreal, Godot | Blocked | No project or not installed |

## 2.0.0

**Status: works as tested on Blender and Three.js. Not fully validated:** no run in Unity, Unreal or Godot, no AI audio generator, no human listener or player.

Machine: Windows 11, Blender 5.3, Node 26, Python 3.15, Chrome, laptop with an integrated and a GeForce RTX 4050 card.

Words: *executed* = done with the real tools and checked in the running result; *partial* = part of it executed, the rest named; *simulated* = reasoning over the documents only; *blocked* = the tool is not there.

## The ten scenarios

They ran on a small throwaway game that was made for this purpose with the skill: a third-person yard in Three.js with a walking character, 724 crates, three guards, a rifle with a scope, a mission and a save file. Its character is a figure of blocks. This proves tools and methods, not the look of a finished game.

| # | Scenario | Result | Evidence |
|---|---|---|---|
| 1 | New 3D game | Executed | Played from start to win by a script in the browser, with a second run, defeat and retry; no page errors |
| 2 | Improve an existing game | Partial | Changes to the trial game kept all 20 play checks and 11 rule tests green. A large real project was inspected and measured without changing it; improving one with 2.0.0 is still to be done |
| 3 | Blender asset | Executed | Crate modeled, baked to three 1024 maps, 1,584 triangles, LOD and collision box, looked at from four sides |
| 4 | Blender to engine | Executed for Three.js, blocked for Unity, Unreal, Godot | File check passed: size 0.9 x 0.6 x 0.6 m, textures inside; visible and solid in the game |
| 5 | Character animation | Executed | Planted feet slid 47.4 cm/s at fixed playback, 0.3 cm/s with playback by real speed, measured in the game |
| 6 | Audio | Partial | 11 sounds made offline, quality check without errors or warnings, started by shots, steps and impacts in the game. Nobody listened to them; no generator was used |
| 7 | Gameplay system | Executed | Scope in third person: the aimed point moved 50 cm without the rule, at most 0.02 cm while opening with it (6 to 124 m), and the shot hit it. Mission, checkpoint, reload of the page, old and damaged save |
| 8 | AI | Executed | One quiet minute: no guard stuck or inside something. After a shot one looks, two stay alert; with a suppressor none hears it from the start point; sight stops at walls; guards search, give up, and can win |
| 9 | Fault repair | Executed | A real fault of the trial game: the camera entered a crate or wall on the way to the scope. On the same 576,673 seeded views 54 were wrong before the repair and 0 after |
| 10 | Performance | Executed | Crates drawn as instances: 1,404 to 23 draw calls, median 3.9 to 2.9 ms, p95 4.7 to 4.0 ms on the RTX 4050; p99 within noise. Three runs per side |

## Tools

`python scripts/self_test.py`: all groups pass: 8 in 2.0.0 (structure, inspector, ledger, frame comparison, browser, Blender recipes, retargeting, failure reports), 9 in 2.1.0 (and characters). `python scripts/validate_skill.py`: no broken references.

- Frame comparison on 400 made-up pairs: false alarms 0 % on median and p95, 0.8 % on p99. A real change of 10 % is found every time by the median, 36 % of the time by p95, 4 % by p99.
- The recorder was checked against a known load: nine times the pixels raised the median from 2.5 to 4.2 ms. Before it waited for the card, the same test showed 0.5 and 0.6 ms.
- Two recorded human motion clips were moved to another skeleton with 22 matched bones and no measurable limb error.

## Choice of the right module

Two fresh agents, who had not seen the skill, received plain requests and reported which files it led them to. This is *simulated*: they read, they did not do the work.

| Round | Requests | Clear | Ambiguous | Wrong | Defects in the text |
|---|---|---|---|---|---|
| 1 | 11 | 9 | 2 | 0 | 9 |
| 2, after repairs | 12 | 8 | 4 | 0 | 4 |

Every request reached a fitting workflow both times. The ambiguities and defects of round 2 are repaired in this release; no third round was run.

## Not tested

| What | State |
|---|---|
| Unity, Unreal, Godot, React Three Fiber projects | Blocked: not installed or no project. Their guides are knowledge, not test results |
| Higgsfield and other generators | Blocked: would spend the user's credits |
| Blender through a connected tool (MCP) | Not available in the session; local headless Blender was used |
| macOS, Linux | Not tried |
| Several subagents building one game together | Rules exist; used only for single, separate tasks |
| Faces, motion matching, vehicles, weather, multiplayer | Knowledge only in this release |

## Known limitations

- `browser_test.mjs --frames` adds processor and card time, so it is for before and after, not for the frame rate that a player sees. WebGL only.
- The inspector finds systems by keywords. Open the files before drawing conclusions.
- Scripted play cannot judge fun, feel or sound. A person has to play.
