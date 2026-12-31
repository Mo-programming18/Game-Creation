# AI and NPC Systems

Good game AI is legible: the player can tell what an enemy knows, what it intends, and why it lost. Aim for that before cleverness.

## Choose the decision model

| Model | Fits | Beware |
|---|---|---|
| State machine | Up to about 8 states, clear phases | Transition explosion; go hierarchical |
| Behavior tree | Reusable, prioritized behavior; built into Unreal, add-ons elsewhere | Trees polled every frame; abort rules |
| Utility scoring | Many options weighed by context (cover, target, ability) | Flickering; add inertia and cooldown |
| Planner (GOAP, HTN) | Many combinable actions, few designers | Debugging cost; rarely needed |

Keep what the project has unless it cannot express the behavior. For a new small game: a state machine for behavior plus scoring for target and position.

## Perception

Separate *what is true* from *what the agent knows*. Each agent keeps a memory: last seen position, time, certainty.

- **Sight:** range, then cone (90-120 deg focused, wider and shorter peripheral), then one to three rays to head and chest. Detection fills over 0.3-1.5 s, faster when close, lit or moving.
- **Hearing:** gameplay events carry a radius (step 6 m, sprint 12, unsuppressed shot 60+), reduced by walls. The same event that plays the sound informs AI, so the two agree.
- **Awareness:** unaware, suspicious, searching, engaged, with a readable signal at every change (pose, bark, icon). Lose the target gradually: go to the last known position, search 2-4 points, then return.
- Run perception at 5-10 Hz, staggered over agents. Reaction time 0.2-0.5 s, never zero.

## Navigation

- Use the engine navmesh, with agent radius and height equal to the capsule, links for jumps, ladders and doors, and area costs for danger. Grid A* or flow fields suit tile games and large crowds sharing a goal.
- Repath on a timer (0.2-0.5 s) or when the goal moved over 1 m, not each frame. Follow with corner smoothing; let the controller move the body.
- **Avoidance:** RVO/ORCA or separation steering, with agents stopping at slightly different points.
- **Stuck recovery:** progress under 0.3 m in 1 s: repath, sidestep, then pick a new goal. Destructible or generated worlds must update the navmesh.

- **Reachability sweep:** simulate the agent from a grid of starts to a grid of targets and count failures. It finds stuck spots faster than playing.

## Combat behavior

- **Attack tokens:** 1-3 attackers act at once; others reposition, taunt, threaten. Prevents unfair pile-ups and looks organized.
- **Position scoring:** distance to preferred range, line of fire, cover quality against the player, distance to allies, travel exposure. Evaluate 8-20 candidate points at 1-2 Hz.
- **Suppression:** rounds passing within about 1.5 m or striking cover raise a value that fades in 2-4 s. Above a threshold the agent stays down, shoots less accurately, or falls back. It makes covering fire useful for both sides. Personality sets the threshold.
- **Investigation:** a noise gives a place with an error that grows with distance, not the player's position. One agent goes, a partner covers, the rest stay alert. They look at the spot, check two or three hiding places nearby, and return by another way.
- **Fairness:** first shots miss near the player, accuracy rises with exposure time, no hits from off-screen without warning, telegraph 400-800 ms for heavy attacks.
- **Roles** (rusher, shooter, flanker, support) create combinations from simple agents.
- **Flanking as a pair:** one keeps the player busy from cover while another takes a route outside the player's view; swap when the first reloads. Only start when both have a path, and say it aloud.
- **Group:** a shared blackboard for last known position, tokens and claimed cover. Barks announce intent ("reloading", "flank left").
- Difficulty changes reaction, accuracy, aggression and token count before health.

## Presentation

Locomotion follows actual velocity through the same rules as the player (`character-locomotion.md`): accelerate, bank, stop with a settle. Look at the point of interest before turning the body. Synchronize attacks by animation events, not timers. Idle agents need a purpose: guard post, work, conversation. Crowds: `gpu-particles.md`.

## Cost

AI level of detail: full near the player; no avoidance and 5 Hz logic in the middle; scripted or frozen far away. Budget 1-3 ms in total. Spatial hash for neighbors. Cap path requests per frame.

## Debug and test

Draw state, target, path, cone, memory point and scores above each agent; it is the quickest way to find faults. Test: player behind a thin wall, on an unreachable ledge, leaving during a search; two agents in a doorway; death of a token holder; target destroyed; ten and fifty agents; level reload. Run agents against each other unattended for several minutes to expose stuck states.
