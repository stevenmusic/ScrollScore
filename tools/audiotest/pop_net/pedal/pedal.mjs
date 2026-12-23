// 踏板網路(純 JS,單執行緒,沒有相依套件)。每個十六分音符格算「踏板在這一格放開」的機率。跟 data.py 的 feats、train.py 的 Net 一樣(check.mjs 對照)
export const PED_NF = 65;
/* q[i] 第 i 個音在第幾格、p[i] 音高(原調)、n 格數、sec 一格幾秒(譜上速度)、pos[t] 小節裡第幾格(0~15)、chord 換和弦的格(沒有和弦記號就 null) */
export function pedalFeatures(q, p, n, sec, pos, chord){
  const F = PED_NF, X = new Float32Array(n * F), lo = new Float64Array(n).fill(999), hi = new Float64Array(n), c1 = new Float64Array(n), c2 = new Float64Array(n);
  for (let i = 0; i < q.length; i++) {
    const a = q[i], m = p[i]; if (a < 0 || a >= n) continue;
    X[a * F + (m < 60 ? 0 : 12) + m % 12] = 1; lo[a] = Math.min(lo[a], m); hi[a] = Math.max(hi[a], m); if (m < 60) c2[a]++; else c1[a]++;
  }
  const last = new Float64Array(12).fill(-99);
  for (let t = 0; t < n; t++) {
    const r = t * F, has = lo[t] < 999;
    if (has) X[r + 24 + lo[t] % 12] = 1;
    X[r + 36 + pos[t]] = 1;
    X[r + 52] = has ? (lo[t] - 50) / 20 : 0; X[r + 53] = hi[t] > 0 ? (hi[t] - 70) / 15 : 0; X[r + 54] = c1[t] / 3; X[r + 55] = c2[t] / 3; X[r + 56] = has ? 1 : 0;
    let mn = 999; for (let k = Math.max(0, t - 8); k < t; k++) mn = Math.min(mn, lo[k]);
    if (has && mn < 999) { X[r + 57] = Math.max(-2, Math.min(2, (lo[t] - mn) / 12)); X[r + 58] = lo[t] <= mn ? 1 : 0; }
    const on = []; for (let c = 0; c < 12; c++) if (X[r + c] + X[r + 12 + c] > 0) on.push(c);
    if (on.length) {
      let cl = 0, nw = 0;
      for (const c of on) { for (const d of [1, 11]) if (t - last[(c + d) % 12] <= 16) cl++; if (t - last[c] > 16) nw++; }
      X[r + 59] = cl / 3; X[r + 60] = nw / on.length; for (const c of on) last[c] = t;
    }
    X[r + 61] = Math.log(sec / 0.15);
    let s = 0; for (let k = t - 8; k < t + 8; k++) if (k >= 0 && k < n) s += c1[k] + c2[k];   // = np.convolve(…, ones(16)/16, 'same')
    X[r + 62] = s / 16 / 1.5;
    if (chord) X[r + 63] = 1;
  }
  if (chord) for (const c of chord) if (c >= 0 && c < n) X[c * F + 64] = 1;
  return X;
}
export function loadPedal(J){
  const W = {};
  for (const k in J.w) {
    const d = J.w[k], s = atob(d.b64), R = d.shape[0], C = s.length / R, w = new Float32Array(s.length);
    for (let i = 0; i < s.length; i++) w[i] = (s.charCodeAt(i) << 24 >> 24) * d.scale[i / C | 0];
    W[k] = w;
  }
  return { W, H: J.hidden, dil: J.dilations, bias: J.bias };
}
export function pedalRun(M, X, n){
  const { W, H, dil, bias } = M;
  // 一維卷積:x [n×I] → y [n×O];w [O×I×K]
  const conv = (x, I, w, b, O, K, d) => {
    const y = new Float32Array(n * O), h = K >> 1;
    for (let t = 0; t < n; t++) for (let o = 0; o < O; o++) {
      let s = b[o];
      for (let j = 0; j < K; j++) { const u = t + (j - h) * d; if (u < 0 || u >= n) continue; const a = u * I; for (let i = 0; i < I; i++) { const v = x[a + i]; if (v) s += w[(o * I + i) * K + j] * v; } }
      y[t * O + o] = s;
    }
    return y;
  };
  let h = conv(X, PED_NF, W.i, bias.i, H, 5, 1); for (let i = 0; i < h.length; i++) if (h[i] < 0) h[i] = 0;
  dil.forEach((d, l) => {
    const a = conv(h, H, W["a" + l], bias["a" + l], 2 * H, 3, d), g = new Float32Array(n * H);
    for (let t = 0; t < n; t++) for (let i = 0; i < H; i++) g[t * H + i] = Math.tanh(a[t * 2 * H + i]) / (1 + Math.exp(-a[t * 2 * H + H + i]));
    const b = conv(g, H, W["b" + l], bias["b" + l], H, 1, 1); for (let i = 0; i < h.length; i++) h[i] += b[i];
  });
  for (let i = 0; i < h.length; i++) if (h[i] < 0) h[i] = 0;
  const o = conv(h, H, W.o, bias.o, 1, 1, 1);
  return Float32Array.from(o, v => 1 / (1 + Math.exp(-v)));
}
