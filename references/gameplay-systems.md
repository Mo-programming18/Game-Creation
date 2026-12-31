# Gameplay Systems

Rules, data and progress around the core action. Shooting is in `weapon-systems.md`, enemies in `ai-npc.md`, feel in `game-feel.md`.

## Does the game need it?

A system earns its place when it creates a decision that the player makes again and again. Inventory without scarcity, upgrades without trade-offs and crafting without a use are menus, not play. For each candidate write the decision in one line; without one, leave it out.

| Genre | Usually carries the game | Often dead weight |
|---|---|---|
| Shooter | Encounter design, 3-6 distinct weapons, checkpoints | Crafting, large inventory |
| Action adventure | Traversal, combat verbs, exploration rewards | Many currencies |
| Role play | Builds, quests with consequences, loot | Realistic weight limits |
| Survival | Scarcity, base, day cycle | Linear missions |
| Puzzle, platformer | Level order, instant retry | Statistics, equipment |
| Roguelike | Run variety, choice between offers | Mid-run saves that can be copied |

## Data first

Definitions (weapon, item, mission, enemy type) are read-only data with stable string ids; the changing state holds ids and numbers only. A validator runs in the tests and rejects unknown ids, missing text, unreachable goals and impossible values. This one test finds more content faults than playing does.

## Missions and objectives

An objective is a condition on game state (reach, eliminate, hold for a time, interact, protect, survive), a marker and a text. Chain them as data. Evaluate conditions from the state each time instead of counting events, so that an enemy killed before the objective began still counts. Every objective needs an answer to: done early, done twice, target destroyed, player walks away, loaded from a checkpoint in the middle.

## Loadout, inventory, customization

- Slots before grids: two or three weapons and one tool give clear choices and fast switching.
- An attachment changes one or two numbers and something visible or audible, and costs something: a scope narrows vision, a suppressor shortens enemy hearing but takes damage at range. Compute final values from base plus attachments in one function; never write into the definitions.
- Show the comparison at the place of choice. Remember the last loadout.

## Progression and difficulty

Unlock options before power; more health and more damage cancel each other out. Difficulty changes in the order enemy reaction and accuracy, number at once, resources, and health last. Adaptive help (more ammunition after three deaths) stays small and is never announced. Record deaths by place and cause: a spike in one spot is a design fault, not a weak player.

## Save, load, checkpoints

- Save facts, not objects: ids, positions, counts, seeds, objective index, elapsed time. Rebuild the rest.
- A version number and a migration for each step. Unknown fields survive, missing ones take defaults, and a damaged file is set aside and reported instead of crashing. Write to a second file, then swap.
- Checkpoint when the player is safe: no enemy in sight, not falling, health above a floor. Keep the previous one as a way out of a bad save.
- Settings and progress live in separate records, so that resetting one keeps the other.
- **Test:** save, quit the program, load, and compare the state field by field; then load a file from the previous release.

## Modes that reuse content

Survival in waves, time attack, and modified replays give the most play for the least content: they need spawn rules, a score and an end screen. Waves: total threat per wave rises 10-20 percent, a breath of 15-25 s between waves, a new combination every second or third wave, spawns out of sight and at least 15 m away.

## Multiplayer

Decide before the first line of code; it cannot be added late at a fair price. The server owns health, ammunition and hits; the client predicts its own movement and replays inputs after a correction; others are shown about 100 ms in the past; the server rewinds targets when it checks a shot. Without a server plan, offer local or asynchronous play (scores, ghosts).

## Menus and HUD

Play in two clicks from start, resume in one. Pause stops simulation, sound and timers together. The HUD shows what changes the next decision, near the place of attention, and fades otherwise. Rebinding covers every action, and no two actions share a key silently. Text at least 18 px at 1080p, contrast 4.5 to 1, and no meaning by color alone. Options that players look for: sensitivity for looking, aiming and scope separately, inverted axis, hold or toggle for aim and crouch, field of view, shake, volume by group, subtitles.

## Statistics

Count at the source event, keep per run and lifetime, and show those that a player can act on: accuracy, headshots, times spotted, damage taken, best time. Derive ratios when showing them; store only counts.
