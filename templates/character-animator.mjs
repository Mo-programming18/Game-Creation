// Character animation for Three.js: speed-matched locomotion, one-shot actions, clip events, update budget, baked crowds.
// Copy it into the project and change it there. Works with any renderer setup; React is not needed.
import * as THREE from 'three';

/* const a = new CharacterAnimator(model, gltf.animations, {
     idle: 'Idle', gaits: [{ clip: 'Walk', speed: 1.3 }, { clip: 'Charge', speed: 4.8 }],   // speeds from the clip report
     actions: { Slam: { rank: 2, recover: 0.5 }, Hit: { rank: 3 }, Death: { rank: 9, hold: true } } });
   a.on('Walk', 0.05, () => step());      a.on('Slam', 1.12, () => hitTest());
   a.play('Slam');                         a.update(dt, metersPerSecond);
   Flying, swimming or wounded movement is a second set: modes: { air: { idle: 'Fly_Flap', gaits: [{ clip: 'Fly_Glide', speed: 12 }], free: true } }
   a.play('Take_Off', () => a.setMode('air'));   a.setMode('ground');     free: clips keep their own pace, nothing touches the floor */
export class CharacterAnimator {
  constructor(root, clips, { idle, gaits = [], actions = {}, modes = {}, fade = 0.18, lag = 0.12 } = {}) {
    this.root = root; this.mixer = new THREE.AnimationMixer(root); this.fade = fade; this.lag = lag;
    const sets = Object.entries({ ground: { idle, gaits }, ...modes });
    const need = [...new Set([...sets.flatMap(([, m]) => [m.idle, ...(m.gaits ?? []).map(g => g.clip)]), ...Object.keys(actions)].filter(Boolean))];
    const lost = need.filter(n => !clips.some(c => c.name === n));
    if (lost.length) throw new Error(`clips missing: ${lost.join(', ')}. There are: ${clips.map(c => c.name).join(', ')}`);
    const bones = new Set(); root.traverse(o => bones.add(o.name));
    const make = name => {
      const clip = clips.find(c => c.name === name);
      if (!clip.tracks.some(t => bones.has(THREE.PropertyBinding.parseTrackName(t.name).nodeName))) throw new Error(`${name} moves no bone of this model`);
      const act = this.mixer.clipAction(clip); act.play(); act.paused = true; act.setEffectiveWeight(0);
      return { name, act, len: clip.duration, t: 0, was: 0, w: 0, events: [] };
    };
    this.modes = Object.fromEntries(sets.map(([n, m]) => [n, { idle: m.idle ? make(m.idle) : null, free: !!m.free,
      gaits: (m.gaits ?? []).map(g => Object.assign(make(g.clip), { speed: g.speed, gait: true })).sort((a, b) => a.speed - b.speed) }]));
    this.setMode('ground');
    this.actions = Object.fromEntries(Object.entries(actions).map(([n, o]) => [n, Object.assign(make(n), { rank: 1, recover: Infinity, rate: 1, ...o })]));
    this.all = [...Object.values(this.modes).flatMap(m => [m.idle, ...m.gaits]), ...Object.values(this.actions)].filter(Boolean);
    if (new Set(this.all.map(c => c.name)).size < this.all.length) throw new Error('a clip is used twice: copy it under a second name');
    this.phase = 0; this.speed = 0; this.now = null; this.owed = 0;
    // The bounds of a skinned mesh are those of its rest pose; raised arms or a leap would be culled at the screen edge.
    root.traverse(o => { if (o.isSkinnedMesh) { o.computeBoundingSphere(); o.boundingSphere.radius *= 1.6; } });
    this.update(0, 0);
  }
  on(name, seconds, run) { const c = this.all.find(x => x.name === name); if (!c) throw new Error(`no clip ${name}`); c.events.push({ at: seconds, run }); return this; }
  /* Starts an action. A lower rank cannot interrupt a higher one, except in its recovery. Returns whether it began. */
  play(name, done) {
    const c = this.actions[name], n = this.now;
    if (n && n.rank >= c.rank && n.t < n.recover) return false;
    c.t = c.was = 0; c.done = done; this.now = c; this.fire(c, -1e-6, 0); return true;
  }
  stop() { this.now = null; }
  setMode(name) { const m = this.modes[name]; if (!m) throw new Error(`no mode ${name}`); this.mode = name; this.idle = m.idle; this.gaits = m.gaits; this.free = m.free; }
  get busy() { return this.now !== null; }
  fire(c, from, to) { for (const e of c.events) if (e.at > from && e.at <= to) e.run(c.name); }
  update(dt, speed = this.speed) {
    const ease = s => 1 - Math.exp(-dt / Math.max(1e-4, s));
    this.speed += (speed - this.speed) * ease(this.lag);
    const g = this.gaits, v = Math.abs(this.speed), want = new Map(), now = this.now;
    if (now) {
      now.was = now.t; now.t = Math.min(now.len, now.t + dt * now.rate); this.fire(now, now.was, now.t);
      if (this.now === now && now.t >= now.len && !now.hold) { this.now = null; now.done?.(); }
      else if (now.t >= now.len && now.done) { const f = now.done; now.done = null; f(); }
    }
    if (this.now) want.set(this.now, 1);
    else if (!g.length || v < 0.02) this.idle && want.set(this.idle, 1);
    else if (v < g[0].speed) { const k = Math.min(1, v / (g[0].speed * 0.5)); want.set(g[0], k); if (this.idle) want.set(this.idle, 1 - k); }
    else { const i = Math.max(0, g.findLastIndex(x => x.speed <= v)), a = g[i], b = g[i + 1]; if (!b) want.set(a, 1); else { const k = (v - a.speed) / (b.speed - a.speed); want.set(a, 1 - k); want.set(b, k); } }
    // All gaits share one phase, and the cycle runs as fast as the ground passes, so feet neither slide nor fight in a blend.
    // A blend of two gaits has the blended stride, so its rate follows from that and not from the mean of both rates.
    let stride = 0, total = 0;
    for (const x of g) if (x.w || want.has(x)) { const w = (x.w + (want.get(x) ?? 0)) / 2; stride += w * x.speed * x.len; total += w; }
    const before = this.phase; this.phase += !total ? 0 : this.free ? dt / g.reduce((a, b) => b.w > a.w ? b : a, g[0]).len : dt * v * total / stride;
    const lead = g.reduce((a, b) => (want.get(b) ?? 0) > (want.get(a) ?? 0) ? b : a, g[0]);
    if (lead && (want.get(lead) ?? 0) > 0.5) { const a = before % 1 * lead.len, b = a + (this.phase - before) * lead.len; this.fire(lead, a, b); if (b > lead.len) this.fire(lead, -1e-6, b - lead.len); }
    this.phase %= 1;
    if (this.idle) this.idle.t = (this.idle.t + dt) % this.idle.len;
    const k = dt ? ease(this.fade / 3) : 1; let sum = 0;
    for (const c of this.all) { c.w += ((want.get(c) ?? 0) - c.w) * k; if (c.w < 1e-3) c.w = 0; sum += c.w; }
    for (const c of this.all) { c.act.time = c.gait ? this.phase * c.len : c.t; c.act.setEffectiveWeight(c.w / (sum || 1)); }
    this.mixer.update(0);
  }
  dispose() { this.mixer.stopAllAction(); this.mixer.uncacheRoot(this.root); this.root.traverse(o => o.isSkinnedMesh && o.skeleton.dispose()); }
}

/* Spreads the cost of many characters. Near ones move every frame, far ones every 2nd to 6th, unseen ones only keep time.
   Gameplay stays exact, because time is handed over in full. rates: [meters, every n-th frame]. */
export class AnimationBudget {
  constructor(rates = [[18, 1], [40, 2], [80, 4], [Infinity, 6]]) { this.rates = rates; this.frame = 0; this.view = new THREE.Frustum(); this.ball = new THREE.Sphere(); this.m = new THREE.Matrix4(); }
  update(dt, camera, list) {  // list: [{ animator, speed, radius }]
    this.frame++; this.view.setFromProjectionMatrix(this.m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); let done = 0;
    list.forEach((c, i) => {
      const a = c.animator, p = a.root.position, d = p.distanceTo(camera.position); a.owed += dt;
      this.ball.center.copy(p); this.ball.radius = (c.radius ?? 2) * 1.5;
      const every = this.view.intersectsSphere(this.ball) ? this.rates.find(r => d <= r[0])[1] : 15;
      if ((this.frame + i) % every && !a.busy || every === 15 && (this.frame + i) % 15) return;
      a.update(a.owed, c.speed); a.owed = 0; done++;
    });
    return done;
  }
}

/* Hundreds of creatures in one draw call per mesh. Poses are baked into a texture, the graphics card does the skinning.
   No blending between clips and no bone to attach things to: use it beyond the nearest 10 to 30.
   const herd = new BakedCrowd(model, gltf.animations.filter(...), 300); scene.add(herd.group);
   herd.set(i, matrix, 'Walk', offsetSeconds, rate); herd.update(seconds); */
export class BakedCrowd {
  constructor(model, clips, count, { fps = 20 } = {}) {
    const root = model; root.position.set(0, 0, 0); root.quaternion.identity(); root.updateMatrixWorld(true);
    const skins = []; root.traverse(o => o.isSkinnedMesh && skins.push(o));
    if (!skins.length) throw new Error('no skinned mesh');
    this.group = new THREE.Group(); this.time = { value: 0 }; this.clips = {}; this.meshes = []; let rows = 0;
    for (const c of clips) { const n = Math.max(2, Math.round(c.duration * fps)); this.clips[c.name] = { start: rows, n, len: c.duration }; rows += n; }
    const mixer = new THREE.AnimationMixer(root), m = new THREE.Matrix4();
    const data = skins.map(s => new Float32Array(s.skeleton.bones.length * 16 * rows));
    for (const c of clips) {
      const act = mixer.clipAction(c).play(), { start, n } = this.clips[c.name];
      for (let f = 0; f < n; f++) {
        act.time = c.duration * f / n; mixer.update(0); root.updateMatrixWorld(true);
        skins.forEach((s, k) => s.skeleton.bones.forEach((b, j) => m.multiplyMatrices(b.matrixWorld, s.skeleton.boneInverses[j]).multiply(s.bindMatrix).toArray(data[k], ((start + f) * s.skeleton.bones.length + j) * 16)));
      }
      act.stop();
    }
    this.anim = new THREE.InstancedBufferAttribute(new Float32Array(count * 4), 4); // first row, rows, offset, rows per second
    skins.forEach((s, k) => {
      const tex = new THREE.DataTexture(data[k], s.skeleton.bones.length * 4, rows, THREE.RGBAFormat, THREE.FloatType); tex.needsUpdate = true;
      const geo = s.geometry.clone(); geo.setAttribute('crowd', this.anim);
      const patch = mat => { mat.onBeforeCompile = sh => {
        sh.uniforms.poses = { value: tex }; sh.uniforms.clock = this.time;
        sh.vertexShader = `uniform highp sampler2D poses; uniform float clock; attribute vec4 crowd, skinIndex, skinWeight;
          mat4 bone(float j, int y) { int x = int(j) * 4; return mat4(texelFetch(poses, ivec2(x, y), 0), texelFetch(poses, ivec2(x + 1, y), 0), texelFetch(poses, ivec2(x + 2, y), 0), texelFetch(poses, ivec2(x + 3, y), 0)); }
          mat4 pose(int y) { return bone(skinIndex.x, y) * skinWeight.x + bone(skinIndex.y, y) * skinWeight.y + bone(skinIndex.z, y) * skinWeight.z + bone(skinIndex.w, y) * skinWeight.w; }
          mat4 crowdPose() { float f = mod(crowd.z + clock * crowd.w, crowd.y), a = floor(f); return pose(int(crowd.x + a)) * (1. - f + a) + pose(int(crowd.x + mod(a + 1., crowd.y))) * (f - a); }
          mat4 posed; // once per vertex, before anything else: shadow shaders skip the normal part
          ` + sh.vertexShader.replace('void main() {', 'void main() {\nposed = crowdPose();')
          .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nobjectNormal = mat3(posed) * objectNormal;')
          .replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed = (posed * vec4(transformed, 1.)).xyz;');
      }; mat.customProgramCacheKey = () => 'baked-crowd'; return mat; };
      const mesh = new THREE.InstancedMesh(geo, patch(s.material.clone()), count);
      mesh.customDepthMaterial = patch(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }));
      mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; mesh.userData.poses = tex; this.meshes.push(mesh); this.group.add(mesh);
    });
  }
  set(i, matrix, clip, offset = 0, rate = 1) {
    const c = this.clips[clip]; if (!c) throw new Error(`no clip ${clip}`);
    const perSecond = c.n / c.len; this.anim.setXYZW(i, c.start, c.n, offset * perSecond, rate * perSecond); this.anim.needsUpdate = true;
    for (const m of this.meshes) { m.setMatrixAt(i, matrix); m.instanceMatrix.needsUpdate = true; }
  }
  update(seconds) { this.time.value = seconds; }
  dispose() { for (const m of this.meshes) { m.userData.poses.dispose(); m.geometry.dispose(); m.material.dispose(); m.customDepthMaterial.dispose(); m.dispose(); } this.group.removeFromParent(); }
}
