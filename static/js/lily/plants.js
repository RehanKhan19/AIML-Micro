'use strict';

function createPlantBuilder(scene) {
  const { TAU, norm, cross, frame, mix3, smooth } = LilyMath;
  const { rand, rnd, LIGHT, PTS, HAIR, surfSamples, put } = scene;
  const { addPetal, petalOpts } = createPetalBuilder(scene);

  function addStamens(fr, L) {
    const base = rnd(0, TAU);
    for (let i = 0; i < 7; i++) {
      const pist = i === 6, a = pist ? rnd(0, TAU) : base + i * TAU / 6 + rnd(-.25, .25);
      const len = L * (pist ? 0.78 : rnd(0.55, 0.68)), spread = pist ? 0.12 : rnd(0.28, 0.42);
      const ca = Math.cos(a), sa = Math.sin(a);
      const at = t => { const r = spread * len * t * t, z = len * t * (1 - 0.15 * t); return [ca * r, sa * r, z]; };
      for (let k = 0; k < 520; k++) {
        const t = rand(), p = at(t), j = 0.007 * L;
        const c = pist ? [0.72, 0.8, 0.42] : mix3([0.80, 0.86, 0.36], [0.97, 0.80, 0.2], t);
        const sh = rnd(0.7, 1.15);
        put(PTS, fr.pt([p[0] + rnd(-j, j), p[1] + rnd(-j, j), p[2] + rnd(-j, j)]), c.map(x => Math.min(1, x * sh)), [0, 0, 0], rand(), 0);
      }
      const tip = at(1), t0 = at(0.96), ax = norm([tip[0] - t0[0], tip[1] - t0[1], tip[2] - t0[2]]);
      const side = norm(cross(ax, [ca, sa, 0.3]));
      for (let k = 0; k < (pist ? 160 : 420); k++) {     // anther / stigma
        const s = rnd(-1, 1), th = rnd(0, TAU), rr = (pist ? 0.022 : 0.02) * L * Math.sqrt(1 - s * s);
        const along = pist ? ax : side, o2 = cross(along, pist ? side : ax), hl = (pist ? 0.02 : 0.075) * L;
        const p = [0, 1, 2].map(q => tip[q] + along[q] * s * hl + (o2[q] * Math.cos(th) + (pist ? side[q] : ax[q]) * Math.sin(th)) * rr);
        const c = pist ? [0.45, 0.5, 0.22] : mix3([0.55, 0.2, 0.05], [0.9, 0.5, 0.15], rand());
        put(PTS, fr.pt(p), c, [0, 0, 0], rand(), 0);
      }
    }
  }

  function addLily(center, axis, L, opts = {}) {
    const fr = frame(center, axis), base = rnd(0, TAU), droop = !!opts.wilt;
    const n = opts.n || 15000;
    for (let k = 0; k < 2; k++) for (let i = 0; i < 3; i++) {
      const az = base + i * TAU / 3 + (k ? TAU / 6 : 0) + rnd(-.12, .12);
      addPetal(fr, petalOpts(L, az, k === 1, droop), droop ? 'wilt' : 'lily', k ? n : n * 0.8 | 0, droop ? 400 : 700);
    }
    if (!droop) addStamens(fr, L);
  }

  function addLeaf(origin, axis, az, L) {
    const fr = frame(origin, axis);
    addPetal(fr, { L, W: L * 0.13, az, phi0: rnd(0.9, 1.3), a1: rnd(0.2, 0.6), a2: rnd(0, 0.5), tw: rnd(-.5, .5), bend: rnd(-.1, .1), k: 0.5, ruf: 0.05, fr: 9, ph: rnd(0, TAU) }, 'leaf', 6500, 160);
  }

  function addBud(center, axis, L) {
    const fr = frame(center, axis);
    for (let i = 0; i < 9000; i++) {
      const s = rand(), th = rnd(0, TAU), rib = Math.cos(3 * th);
      const rad = 0.17 * L * Math.pow(Math.sin(Math.PI * Math.pow(s, 0.72)), 0.8) * (1 + 0.1 * rib);
      const p = fr.pt([rad * Math.cos(th), rad * Math.sin(th), s * L]);
      let n = fr.dir(norm([Math.cos(th), Math.sin(th), 0.25 - s * 0.5])); if (n[2] < 0) n = n.map(x => -x);
      let c = mix3([0.28, 0.46, 0.14], [0.88, 0.84, 0.3], smooth(0.05, 0.55, s));
      if (rib < -0.75) c = mix3(c, [0.3, 0.4, 0.1], 0.6);
      const sh = (0.3 + 0.8 * Math.max(0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2])) * rnd(0.85, 1.15);
      put(PTS, p, c.map(x => Math.min(1, x * sh)), [0, 0, 0], rand(), 0);
      if (i % 14 === 0) surfSamples.push(p);
      if (i % 22 === 0) {
        const d = fr.dir(norm([Math.cos(th) + rnd(-.4, .4), Math.sin(th) + rnd(-.4, .4), rnd(-.3, .5)])).map(x => x * L * rnd(0.02, 0.05));
        const seed = rand(); put(HAIR, p, [0.9, 0.88, 0.5], d, seed, 0); put(HAIR, p, [1, 1, 0.85], d, seed, 1);
      }
    }
  }

  function addStem(a, ctrl, b, rad) {
    for (let i = 0; i < 4200; i++) {
      const t = rand(), m = 1 - t, th = rnd(0, TAU);
      const c = [0, 1, 2].map(q => m * m * a[q] + 2 * m * t * ctrl[q] + t * t * b[q]);
      const n = [Math.cos(th), 0, Math.sin(th)];
      const p = [c[0] + n[0] * rad, c[1], c[2] + n[2] * rad];
      const sh = (0.25 + 0.75 * Math.max(0, n[0] * LIGHT[0] + Math.abs(n[2]) * LIGHT[2])) * rnd(0.8, 1.15);
      put(PTS, p, [0.22 * sh, 0.42 * sh, 0.13 * sh], [0, 0, 0], rand(), 0);
      if (i % 40 === 0) surfSamples.push(p);
    }
  }

  return { addStem, addLeaf, addBud, addLily };
}
