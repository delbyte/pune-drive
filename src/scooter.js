// The player's scooter and its rider. Two-wheeler physics: you steer by leaning, hills and brakes matter.
import * as T from 'three';
import { plain } from './materials.js';
import { prep, clamp, damp, wrap } from './util.js';
const G = 9.81, WB = 1.26, RF = .233, RR = .217, V = () => new T.Vector3(), Q = () => new T.Quaternion();
const AX = new T.Vector3(0, .888, -.46).normalize(), a = V(), b = V(), c = V(), d = V(), e = V(), f = V(), g = V(), q = Q(), r = Q(), s = Q(), M = new T.Matrix4();

export class Scooter {
  constructor(gl, helmet, world) {
    this.w = world; this.g = new T.Group(); this.tilt = new T.Group(); this.body = new T.Group(); this.g.add(this.tilt); this.tilt.add(this.body); const o = prep(gl.scene), get = n => { let x; o.traverse(k => { if (!x && k.name === n) x = k; }); return x; };
    o.traverse(m => { if (!m.isMesh) return; const k = m.material; if (k.name === 'paint') { k.envMapIntensity = 1.5; k.roughness = .2; } if (k.name === 'mirror' || k.name === 'chrome') k.envMapIntensity = 1.6; if (k.name === 'tail') this.tl = k; });
    this.steerN = get('steer'); this.fw = get('wheelF'); this.rw = get('wheelR'); this.q0 = this.steerN.quaternion.clone(); this.y0 = this.steerN.position.y; this.body.add(o); this.helmet = prep(helmet.scene);
    Object.assign(this, { x: 0, z: 0, y: 0, a: 0, v: 0, vy: 0, steer: 0, lean: 0, slip: 0, pitch: 0, dive: 0, yawR: 0, bump: 0, foot: 1, t: 0, rider: null, acc: 0, wob: 0 });
  }
  place(x, z, a, y) { Object.assign(this, { x, z, a, v: 0, vy: 0, slip: 0, steer: 0, lean: 0, yawR: 0, dive: 0, wob: 0, foot: 1 }); this.y = y ?? this.w.surface(x, z, 1e4); this.pitch = this.grade(); this.sync(0); }
  at(o) { return this.w.surface(this.x + Math.sin(this.a) * o, this.z + Math.cos(this.a) * o, this.y); }
  grade() { const F = clamp(this.at(WB / 2), this.y - .6, this.y + .6), B = clamp(this.at(-WB / 2), this.y - .6, this.y + .6); return Math.atan2(B - F, WB); } // + = nose down
  step(dt, I) {
    const w = this.w, sp = Math.abs(this.v), TOP = 28; let acc = 0;
    if (I.gas > 0) acc += this.v < -.2 ? 6 : I.gas * 5.4 * (1 - (this.v / TOP) ** 2) * (sp < 2 ? .75 + sp * .125 : 1);
    if (I.brake > 0) acc -= this.v > .25 ? I.brake * 8.2 : I.brake * 2.2 * (1 - Math.min(1, -this.v / 2.2)); if (I.hand) acc -= Math.sign(this.v) * Math.min(sp / dt, 4.6);
    acc += G * Math.sin(this.pitch) * (I.gas ? .55 : 1); // the hill
    const drag = .25 + sp * .03 + sp * sp * .0011 + (I.gas ? 0 : .55), hold = !I.gas && !I.brake && sp < .35 && Math.abs(G * Math.sin(this.pitch)) < 2.2; if (hold) { acc = 0; this.v *= Math.exp(-9 * dt); } else acc -= Math.sign(this.v) * Math.min(sp / dt + Math.abs(acc), drag);
    this.v = clamp(this.v + acc * dt, -2.4, TOP + 4); this.acc = damp(this.acc, acc, 8, dt);
    // rider asks for a lean; the lean gives the turn (tan(lean) = v * yaw / g). Near walking pace the bars do the work.
    this.steer = damp(this.steer, I.steer, sp > 8 ? 4.6 : 7, dt); const LM = .68, yMax = Math.min(sp / 2.1, G * Math.tan(LM) / Math.max(sp, 1)), yT = this.steer * yMax * Math.sign(this.v || 1); this.yawR = damp(this.yawR, yT, 9, dt); this.a += this.yawR * dt * (I.hand && sp > 5 ? 1.35 : 1);
    this.slip = damp(this.slip, I.hand && sp > 4 ? clamp(-this.yawR * .42, -.5, .5) : 0, I.hand ? 3.5 : 6, dt);
    this.lean = damp(this.lean, Math.atan2(this.yawR * this.v, G), 10, dt); this.wob *= Math.exp(-3 * dt);
    const h = this.a + this.slip * .6, sx = Math.sin(h), sz = Math.cos(h), n = Math.ceil(sp * dt / .3) || 1; let hit = null; const P = { x: 0, z: 0 };
    for (let k = 0; k < n; k++) { this.x += sx * this.v * dt / n; this.z += sz * this.v * dt / n; for (const o of [.62, -.6]) { const ox = Math.sin(this.a) * o, oz = Math.cos(this.a) * o; P.x = this.x + ox; P.z = this.z + oz; const N = w.collide(P, .36, this.y); if (N) { this.x = P.x - ox; this.z = P.z - oz; const vn = (sx * N[0] + sz * N[1]) * Math.sign(this.v); if (vn < 0) { hit = Math.max(hit || 0, -vn * sp); this.v *= 1 - Math.min(.94, -vn * 1.1) * (k ? .5 : 1); this.a += (N[0] * Math.cos(this.a) - N[1] * Math.sin(this.a)) * .09 * Math.sign(this.v) * o; if (-vn * sp > 3) this.wob = Math.min(1, -vn * sp * .08); } } } }
    const m = w.M; this.x = clamp(this.x, m.x0 + 30, m.x0 + m.nx * m.s - 30); this.z = clamp(this.z, m.z0 + 30, m.z0 + m.ny * m.s - 30);
    const out = {}, gy = w.surface(this.x, this.z, this.y, out); if (out.e) { const [E, k, si, L] = out.e, lim = E[k + 6] - .4; if (E[k + 7] > 1.2 && Math.abs(si) > lim) { const o = si - Math.sign(si) * lim, nx = -(E[k + 4] - E[k + 1]) / L, nz = (E[k + 3] - E[k]) / L; this.x -= nx * o; this.z -= nz * o; this.v *= 1 - Math.min(.5, dt * 2.5); hit = hit || .5; } }
    if (this.y > gy + .1 + sp * .004) { this.vy -= G * dt; this.y += this.vy * dt; this.air = true; if (this.y < gy) { this.y = gy; this.bump = Math.min(1, -this.vy * .14); this.vy = 0; } } else { const ny = damp(this.y, gy, 26, dt); this.vy = clamp((ny - this.y) / Math.max(dt, .001), -2, 7); this.y = ny; this.air = false; }
    if (!this.air) this.pitch = damp(this.pitch, this.grade(), 14, dt); this.dive = damp(this.dive, clamp(-acc * .0065, -.03, .055), 8, dt); this.braking = I.brake > 0 && this.v > .3 || I.hand; this.foot = damp(this.foot, sp < 1.1 && !I.gas ? 1 : 0, 6, dt); this.sync(dt); return hit;
  }
  sync(dt) {
    this.t += dt; const sp = Math.abs(this.v), road = Math.sin(this.t * 31) * .0016 * Math.min(1, sp * .15) + Math.sin(this.t * 47.3) * .0011 * Math.min(1, sp * .08), idle = this.rider ? Math.sin(this.t * 95) * .0005 : 0, L = this.lean + this.foot * -.055 + (this.rider ? 0 : -.09) + Math.sin(this.t * 21) * this.wob * .12;
    this.g.position.set(this.x, this.y, this.z); this.g.rotation.set(this.pitch, this.a + this.slip * .5, 0, 'YXZ'); this.tilt.rotation.z = -L; this.body.position.y = road + idle - this.bump * .05 - Math.max(0, this.dive) * .12; this.body.rotation.x = this.dive; this.bump *= Math.exp(-7 * dt);
    const st = clamp(Math.atan2(WB * this.yawR * Math.sign(this.v || 1), Math.max(sp, .8)) + (sp < 1 ? this.steer * .45 * (1 - sp) : 0) + (this.rider ? 0 : .5), -.7, .7); this.bar = damp(this.bar || 0, st, 14, dt || .1); this.steerN.quaternion.setFromAxisAngle(AX, this.bar).multiply(this.q0);
    this.fw.rotation.x += this.v * dt / RF; this.rw.rotation.x += this.v * dt / RR; if (this.tl) this.tl.emissiveIntensity = this.braking ? 6 : .7;
    if (this.rider) { this.g.updateMatrixWorld(true); this.rider.ride(this, dt); }
  }
  local(v) { return v.applyMatrix4(this.body.matrixWorld); }
}

export class Hero { // walks with motion-captured clips; rides with hands and feet solved onto the scooter
  constructor(gl, world) {
    this.w = world; this.g = prep(gl.scene); this.g.scale.multiplyScalar(.915); /* 1.68 m tall in shoes */ this.mx = new T.AnimationMixer(this.g); this.act = {}; this.bn = {}; this.g.traverse(o => { if (o.isBone) this.bn[o.name.replace(/^Bip01_?\s?/, '').replace(/[_\s]/g, '')] = o; if (o.isSkinnedMesh) o.frustumCulled = false; });
    this.rest = Object.values(this.bn).map(o => [o, o.quaternion.clone(), o.position.clone()]); for (const k of gl.animations) this.act[k.name] = this.mx.clipAction(k).play(); for (const k in this.act) this.act[k].setEffectiveWeight(k === 'idle' ? 1 : 0); this.x = this.z = this.y = this.a = this.v = 0; this.head = 0; this.g.updateMatrixWorld(true);
    this.restQ = {}; for (const k of ['LFoot', 'RFoot', 'LHand', 'RHand', 'Head', 'Pelvis', 'Spine']) { this.restQ[k] = this.bn[k].getWorldQuaternion(Q()); }
  }
  mount(sc) { this.sc = sc; sc.rider = this; sc.body.add(this.g); this.g.position.set(0, 0, 0); this.g.rotation.set(0, 0, 0); this.g.visible = true; this.bn.Head.add(sc.helmet.scene || sc.helmet); this.hm = sc.helmet; this.hm.visible = true; this.fit = 0; }
  dismount(scene) { this.sc.rider = null; for (const [o, k, p] of this.rest) { o.quaternion.copy(k); o.position.copy(p); } scene.add(this.g); this.hm.visible = false; this.sc = null; }
  world(o, v) { o.updateWorldMatrix(true, false); return v.setFromMatrixPosition(o.matrixWorld); }
  setQ(o, k) { o.parent.updateWorldMatrix(true, false); o.quaternion.copy(o.parent.getWorldQuaternion(s).invert()).multiply(k); }
  turn(o, k) { o.updateWorldMatrix(true, false); this.setQ(o, r.copy(k).multiply(o.getWorldQuaternion(s))); } // extra rotation, world space
  aim(o, ch, to) { this.world(o, a); this.world(ch, b); q.setFromUnitVectors(b.sub(a).normalize(), c.copy(to).sub(a).normalize()); this.turn(o, q); }
  ik(A, B, C, to, pole) { // two-bone solver
    this.world(A, d); this.world(B, e); this.world(C, f); const l1 = d.distanceTo(e), l2 = e.distanceTo(f); f.copy(to).sub(d); const L = clamp(f.length(), Math.abs(l1 - l2) + .01, (l1 + l2) * .995); f.normalize(); const x = (l1 * l1 - l2 * l2 + L * L) / (2 * L), y = Math.sqrt(Math.max(0, l1 * l1 - x * x)); g.copy(pole).addScaledVector(f, -pole.dot(f)).normalize(); const kn = d.clone().addScaledVector(f, x).addScaledVector(g, y), tp = d.clone().addScaledVector(f, L); this.aim(A, B, kn); this.aim(B, C, tp);
  }
  ride(sc, dt) {
    const B = this.bn, bq = sc.body.getWorldQuaternion(Q()), dir = (x, y, z) => new T.Vector3(x, y, z).applyQuaternion(bq); for (const [o, k, p] of this.rest) { o.quaternion.copy(k); o.position.copy(p); } this.g.position.set(0, 0, 0); this.g.updateMatrixWorld(true);
    const X = dir(1, 0, 0), tuck = clamp(Math.abs(sc.v) / 28, 0, 1) * .12, brk = clamp(-sc.acc * .012, 0, .08); this.turn(B.Pelvis, new T.Quaternion().setFromAxisAngle(X, -.1)); this.turn(B.Spine, new T.Quaternion().setFromAxisAngle(X, .17 + tuck - brk)); this.turn(B.Spine1, new T.Quaternion().setFromAxisAngle(X, .07)); this.turn(B.Spine2, new T.Quaternion().setFromAxisAngle(X, .05)); this.turn(B.Spine, new T.Quaternion().setFromAxisAngle(dir(0, 0, 1), sc.lean * .22)); // rider sits a little more upright than the machine
    const pel = this.world(B.Pelvis, V()), want = sc.local(new T.Vector3(0, .862, -.27)); this.g.position.add(sc.body.worldToLocal(want).sub(sc.body.worldToLocal(pel))); this.g.updateMatrixWorld(true);
    // feet: on the board, left one on the road when stopped
    for (const [S, sg] of [['L', 1], ['R', -1]]) { const on = sc.local(new T.Vector3(sg * .115, .425, .205)), dn = S === 'L' ? sc.foot : 0; if (dn > .01) { const gd = new T.Vector3(.36, 0, .0).applyMatrix4(sc.g.matrixWorld); gd.y = sc.w.surface(gd.x, gd.z, sc.y) + .105; const k = dn * dn * (3 - 2 * dn); on.lerp(gd, k); on.y += Math.sin(k * Math.PI) * .06; } this.ik(B[S + 'Thigh'], B[S + 'Calf'], B[S + 'Foot'], on, dir(sg * (.28 + dn * .3), .55, 1)); this.setQ(B[S + 'Foot'], q.copy(bq).multiply(this.restQ[S + 'Foot'])); }
    // hands: follow the bars as they turn
    sc.steerN.updateWorldMatrix(true, false); for (const [S, sg] of [['L', 1], ['R', -1]]) {
      const gp = new T.Vector3(sg * .292, 1.036 - .70, .26 - .42).applyMatrix4(sc.steerN.matrixWorld), wr = gp.clone().addScaledVector(dir(0, 0, 1), -.082).addScaledVector(dir(0, 1, 0), .038); this.ik(B[S + 'UpperArm'], B[S + 'Forearm'], B[S + 'Hand'], wr, dir(sg * .75, -.8, -.25));
      const H = B[S + 'Hand'], p0 = this.world(H, V()), k2 = this.world(B[S + 'Finger2'], V()).sub(p0).normalize(), la = this.world(B[S + 'Finger1'], V()).sub(this.world(B[S + 'Finger4'], V())); la.addScaledVector(k2, -la.dot(k2)).normalize(); const up = V().crossVectors(k2, la), tf = gp.clone().add(dir(0, .022, 0)).sub(p0).normalize(), tl = dir(-sg, 0, .08); tl.addScaledVector(tf, -tl.dot(tf)).normalize(); const tu = V().crossVectors(tf, tl), A = new T.Matrix4().makeBasis(k2, la, up), Z = new T.Matrix4().makeBasis(tf, tl, tu); this.turn(H, new T.Quaternion().setFromRotationMatrix(Z.multiply(A.transpose())));
      const cu = dir(1, 0, 0); for (const n of [1, 2, 3, 4]) for (const [j, an] of [['', .75], ['1', 1.15], ['2', .7]]) { const o = B[S + 'Finger' + n + j]; if (o) this.turn(o, new T.Quaternion().setFromAxisAngle(cu, an)); } const th = B[S + 'Finger0']; if (th) this.turn(th, new T.Quaternion().setFromAxisAngle(cu, .7));
    }
    this.head = damp(this.head, clamp(sc.steer * .5 + sc.yawR * .25, -.6, .6), 5, dt); q.setFromAxisAngle(a.set(0, 1, 0), sc.a + this.head).multiply(r.setFromAxisAngle(a.set(1, 0, 0), .06)); this.setQ(B.Head, q.multiply(this.restQ.Head)); if (!this.fit) { this.fit = 1; const o = this.hm, hq = B.Head.getWorldQuaternion(Q()).invert(), hp = this.world(B.Head, V()); o.quaternion.copy(hq).multiply(q.setFromAxisAngle(a.set(0, 1, 0), sc.a + this.head)); B.Head.updateWorldMatrix(true, false); const k = new T.Vector3(0, .105, .028).applyAxisAngle(a.set(0, 1, 0), sc.a + this.head).add(hp); o.position.copy(B.Head.worldToLocal(k)); const sc_ = B.Head.getWorldScale(V()); o.scale.setScalar(1 / sc_.x); }
  }
  step(dt, mx, my, run, yaw) { const m = Math.min(1, Math.hypot(mx, my)); let tv = 0; if (m > .1) { const ta = yaw + Math.atan2(-mx, my); this.a += wrap(ta - this.a) * (1 - Math.exp(-10 * dt)); tv = (run ? 5.2 : 1.6) * m; } this.v = damp(this.v, tv, 8, dt); this.x += Math.sin(this.a) * this.v * dt; this.z += Math.cos(this.a) * this.v * dt; const P = { x: this.x, z: this.z }; this.w.collide(P, .35, this.y); this.x = P.x; this.z = P.z; this.y = damp(this.y, this.w.surface(this.x, this.z, this.y), 16, dt);
    const r = clamp((this.v - 1.7) / 2.6, 0, 1), wk = clamp(this.v / 1.2, 0, 1) * (1 - r); this.act.idle.setEffectiveWeight(1 - Math.max(wk, r)); this.act.walk.setEffectiveWeight(wk); this.act.run.setEffectiveWeight(r); this.act.walk.timeScale = clamp(this.v / 1.45, .5, 1.6); this.act.run.timeScale = clamp(this.v / 4.4, .7, 1.4); this.mx.update(dt); this.g.position.set(this.x, this.y, this.z); this.g.rotation.set(0, this.a, 0); }
}
