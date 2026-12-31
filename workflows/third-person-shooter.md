# Workflow: Third-Person Shooter

Load: `references/camera.md`, `references/animation.md`, `references/game-feel.md`, the engine file. Build on `workflows/character-controller.md`; enemies from `workflows/enemy-ai.md`.

1. **Move, aim, shoot in grey-box.** Free movement when exploring, strafe movement when aiming. Validate with a target range before any art.
2. **Aim.** Camera-to-target ray, then muzzle-to-target ray. Blend camera to the aim preset in 0.12-0.2 s, and keep the reticle honest about blocked shots.
3. **Weapons** one at a time through `workflows/weapon-development.md`. Keep engagement distances and accuracy in the range of the whole arsenal; a scope is an exception, not the center of the game, and must keep the aimed point (see Optics in `references/weapon-systems.md`).
4. **Shot response** seen from behind the character: flash and tracer must read at chase distance, and the camera kick stays smaller than in first person.
5. **Body.** Lower-body strafe blend, upper-body aim offset, spine counter rotation, off-hand IK, foot placement, additive recoil. Reload plays as an upper-body layer.
6. **Cover and space.** Full cover 1.8+ m, half cover 1.0-1.2 m, at consistent heights; gaps of one short sprint; each position has a flank. See `workflows/environment-map.md`.
7. **Enemies.** Perceive, choose cover, telegraph, fire in bursts with initial misses, reposition. Limit how many attack at once.
8. **Near miss, suppression, shake** last, kept small.

Check: aim is stable while strafing and shaking; shots go where the reticle points at 2 m and 50 m; camera behaves with the back to a wall; cancel reload at every stage; ten enemies firing hold the frame budget and a clean mix.
