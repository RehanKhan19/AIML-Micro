'use strict';

function createPetalBuilder({ rand, rnd, LIGHT, PTS, HAIR, surfSamples, put }) {
  const { TAU, clamp, smooth, mix3, norm, cross } = LilyMath;

  function petalSurface(o) {
    const N = 140, R = new Float32Array(N + 1), Zt = new Float32Array(N + 1), PH = new Float32Array(N + 1);
    let r = 0.03 * o.L, z = 0;
    for (let i = 0; i <= N; i++) {
      const u = i / N, ph = o.phi0 + o.a1 * u + o.a2 * u * u * u;
      R[i] = r; Zt[i] = z; PH[i] = ph;
      r += Math.sin(ph) * o.L / N; z += Math.cos(ph) * o.L / N;
    }
    const ca = Math.cos(o.az), sa = Math.sin(o.az);
    const width = u => o.W * Math.pow(Math.sin(Math.PI * Math.pow(clamp(u, 0, 1), 0.78)), 0.72);
    function pos(u, v) {
      const uc = clamp(u, 0, 1), f = uc * N, i = Math.min(N - 1, f | 0), t = f - i;
      const rr = R[i] + (R[i + 1] - R[i]) * t, zz = Zt[i] + (Zt[i + 1] - Zt[i]) * t, ph = PH[i] + (PH[i + 1] - PH[i]) * t;
      const w = width(uc);
      const nr = -Math.cos(ph), nz = Math.sin(ph);
      const tw = o.tw * uc, ct = Math.cos(tw), st = Math.sin(tw);
      const off = w * (-o.k * v * v
        + o.ruf * Math.sin(uc * o.fr + o.ph + v * 1.3) * v * v * smooth(0.15, 0.6, uc)
        + o.ruf * 0.5 * Math.sin(uc * o.fr * 2.3 + o.ph * 2 - v * 2.0) * Math.abs(v) * v * v * uc
        - 0.10 * Math.exp(-(v * v) / 0.02));
      const sv = v * w;                      // across
      const sideAmt = sv * ct - off * st, nAmt = sv * st + off * ct;
      const rad = rr + nr * nAmt, zloc = zz + nz * nAmt, tang = sideAmt + o.bend * uc * uc * o.L;
      return [ca * rad - sa * tang, sa * rad + ca * tang, zloc];
    }
    function inner(u) { const i = Math.round(clamp(u, 0, 1) * N), ph = PH[i]; return [-Math.cos(ph) * ca, -Math.cos(ph) * sa, Math.sin(ph)]; }
    return { pos, width, inner };
  }

  const C = {
    crimson: [0.82, 0.07, 0.27], pink: [0.95, 0.33, 0.52], pale: [1.0, 0.86, 0.91], deep: [0.46, 0.01, 0.14],
    nectar: [0.90, 0.82, 0.22], backPink: [0.80, 0.42, 0.55], backGreen: [0.66, 0.70, 0.34],
    wiltY: [0.88, 0.76, 0.26], wiltP: [0.74, 0.40, 0.50], leafD: [0.10, 0.26, 0.08], leafL: [0.32, 0.52, 0.18],
  };

  function addPetal(fr, o, mode, nPts, nHair) {
    const S = petalSurface(o);
    const spots = [];
    if (mode !== 'leaf') for (let i = 0; i < (mode === 'lily' ? 110 : 40); i++)
      spots.push([0.07 + 0.62 * Math.pow(rand(), 1.25), rnd(-0.8, 0.8), rnd(0.004, 0.011) * o.L]);
    for (let i = 0; i < nPts; i++) {
      const u = Math.pow(rand(), 0.85), v = rnd(-1, 1), av = Math.abs(v);
      const P = S.pos(u, v), e = 0.004;
      const Pu = S.pos(u + e, v), Pv = S.pos(u, v + e);
      let nl = norm(cross([Pu[0] - P[0], Pu[1] - P[1], Pu[2] - P[2]], [Pv[0] - P[0], Pv[1] - P[1], Pv[2] - P[2]]));
      const ni = S.inner(u); if (nl[0] * ni[0] + nl[1] * ni[1] + nl[2] * ni[2] < 0) nl = [-nl[0], -nl[1], -nl[2]];
      let n = fr.dir(nl);
      const W = fr.pt(P);
      let front = n[2] > 0; if (!front) n = [-n[0], -n[1], -n[2]];
      let c;
      if (mode === 'leaf') {
        c = mix3(C.leafD, C.leafL, 0.25 + 0.5 * rand() * u); if (av < 0.06) c = mix3(c, C.leafL, 0.6);
      } else if (mode === 'wilt') {
        c = mix3(C.wiltY, C.wiltP, smooth(0.25, 0.9, av) * 0.8 + 0.15 * Math.sin(u * 9 + v * 3));
        c = mix3(c, C.pale, smooth(0.86, 1, av) * 0.8);
      } else if (front) {
        c = mix3(C.crimson, C.pink, smooth(0.3, 0.85, av));
        if (av < 0.12 && u > 0.25) c = mix3(c, C.deep, 0.35 * (1 - av / 0.12));
        c = mix3(c, C.pale, Math.max(smooth(0.8, 1.0, av), smooth(0.86, 1, u) * 0.6));
        const nect = (1 - smooth(0.12, 0.5, u)) * (1 - smooth(0.08, 0.3 + 0.2 * (1 - u), av));
        c = mix3(c, C.nectar, nect);
      } else {
        c = mix3(C.backPink, C.backGreen, (1 - smooth(0.0, 0.35, av)) * 0.75);
        c = mix3(c, C.pale, smooth(0.8, 1, av) * 0.7);
      }
      if (mode !== 'leaf' && (front || mode === 'wilt')) {
        const w = S.width(u);
        for (let s = 0; s < spots.length; s++) {
          const sp = spots[s], du = (u - sp[0]) * o.L, dv = (v - sp[1]) * w;
          if (du * du * 0.5 + dv * dv < sp[2] * sp[2]) { c = mix3(c, C.deep, mode === 'lily' ? 0.9 : 0.5); break; }
        }
      }
      const diff = Math.max(0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]);
      let sh = (0.36 + 0.8 * diff) * (0.55 + 0.45 * smooth(0, 0.3, u)) * (0.84 + 0.3 * rand());
      if (rand() < 0.04) sh *= 1.5;                     // sparkle grains
      c = [Math.min(1, c[0] * sh), Math.min(1, c[1] * sh), Math.min(1, c[2] * sh)];
      put(PTS, W, c, [0, 0, 0], rand(), 0);
      if (i % 14 === 0) surfSamples.push(W);
    }
    for (let i = 0; i < nHair; i++) {
      const u = 0.06 + 0.94 * Math.pow(rand(), 0.8), v = rand() < 0.5 ? -1 : 1;
      const P = S.pos(u, v), Q = S.pos(Math.min(1.02, u + 0.03 * rnd(-1, 2)), v * 1.3);
      let d = norm([Q[0] - P[0], Q[1] - P[1], Q[2] - P[2]]);
      d = norm([d[0] + rnd(-.45, .45), d[1] + rnd(-.45, .45), d[2] + rnd(-.45, .45)]);
      const len = o.L * rnd(0.025, 0.075) * (rand() < 0.08 ? 2.2 : 1) * (mode === 'leaf' ? 0.6 : 1);
      const W = fr.pt(P), V = fr.dir(d).map(x => x * len);
      const base = mode === 'leaf' ? [0.45, 0.6, 0.3] : mode === 'wilt' ? [0.95, 0.88, 0.6] : [0.97, 0.8, 0.86];
      const tip = mode === 'leaf' ? [0.7, 0.8, 0.55] : [1, 0.95, 0.96];
      const seed = rand();
      put(HAIR, W, base, V, seed, 0); put(HAIR, W, tip, V, seed, 1);
    }
  }

  function petalOpts(L, az, inner, droop) {
    return {
      L: L * rnd(0.9, 1.06), W: L * (inner ? rnd(0.2, 0.235) : rnd(0.15, 0.18)), az,
      phi0: droop ? rnd(0.05, 0.25) : rnd(0.7, 0.9),
      a1: droop ? rnd(0.3, 0.7) : rnd(0.9, 1.25),
      a2: droop ? rnd(0.2, 1.2) : rnd(1.2, 2.3),
      tw: rnd(-1.0, 1.0), bend: rnd(-0.18, 0.18), k: rnd(0.22, 0.4),
      ruf: rnd(0.16, 0.3), fr: rnd(16, 26), ph: rnd(0, TAU),
    };
  }

  return { addPetal, petalOpts };
}
