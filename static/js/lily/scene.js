'use strict';

function buildScene() {
  const { norm, createRandom } = LilyMath;
  const { rand, rnd } = createRandom(20261110);
  const LIGHT = norm([-0.35, 0.55, 0.78]);
  const PTS = [], HAIR = [], CONN = [], surfSamples = [];

  // Each vertex stores position, color, displacement, seed and tip flag.
  function put(arr, p, c, v, seed, flag) {
    arr.push(...p, ...c, ...v, seed, flag);
  }

  const { addStem, addLeaf, addBud, addLily } = createPlantBuilder({
    rand, rnd, LIGHT, PTS, HAIR, surfSamples, put
  });

  const root = [0.12, -2.5, -0.35];
  const F = [
    { c: [-0.52, 0.80, 0.00], a: [-0.72, 0.28, 0.63], L: 1.15 },
    { c: [0.52, 0.18, 0.28], a: [0.30, 0.02, 0.95], L: 1.2 },
    { c: [-0.60, -0.85, 0.12], a: [-0.42, -0.5, 0.75], L: 1.18 },
  ];
  const wilt = { c: [0.78, -0.8, -0.1], a: [0.22, -0.95, 0.2], L: 0.95 };
  const bud = { c: [0.34, 1.2, -0.3], a: [0.25, 0.95, 0.15], L: 0.72 };
  for (const f of [...F, wilt, bud]) {
    const ax = norm(f.a), back = [f.c[0] - ax[0] * 0.7, f.c[1] - ax[1] * 0.7 - 0.3, f.c[2] - ax[2] * 0.7];
    addStem(f.c, back, root, 0.032);
  }
  addLeaf([0.05, 0.75, -0.3], [0.2, 0.9, 0.3], 0.3, 0.9);
  addLeaf([0.1, -0.2, -0.3], [-0.1, 0.9, 0.3], 2.6, 0.85);
  addLeaf([0.2, -0.5, -0.35], [0.5, 0.7, 0.3], 0.0, 0.95);
  addLeaf([0.1, -1.4, -0.3], [-0.5, 0.6, 0.4], 3.3, 0.8);
  addLeaf([0.55, 0.9, -0.4], [0.6, 0.6, 0.2], 0.4, 0.7);
  addBud(bud.c, bud.a, bud.L);
  addLily(wilt.c, wilt.a, wilt.L, { wilt: true, n: 9000 });
  for (const f of F) addLily(f.c, f.a, f.L);

  addConnections();
  return { points: PTS, hair: HAIR, connections: CONN };

  function addConnections() {
    const bins = new Map(), bh = 0.022;
    surfSamples.forEach((p, i) => { const k = Math.floor(p[1] / bh); if (!bins.has(k)) bins.set(k, []); bins.get(k).push(i); });
    let made = 0, guard = 0;
    while (made < 6000 && guard++ < 200000) {
      const a = surfSamples[rand() * surfSamples.length | 0];
      const row = bins.get(Math.floor(a[1] / bh) + (rand() * 3 | 0) - 1); if (!row) continue;
      const b = surfSamples[row[rand() * row.length | 0]], dx = Math.abs(a[0] - b[0]);
      if (dx < 0.25 || dx > 1.3) continue;
      const z = Math.min(a[2], b[2]) - rnd(0.2, 0.5), g = rnd(0.3, 0.9);
      const col = [g, g * 0.95, g * 0.93];
      put(CONN, [a[0], a[1], z], col, [0, 0, 0], rand(), 0);
      put(CONN, [b[0], b[1], z], col, [0, 0, 0], rand(), 0);
      made++;
    }
  }
}
