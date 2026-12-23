// 在頁面裡執行(render.mjs 的 PROBE):每個同時起音裡,旋律與伴奏「想要的」音量差(力度算的)和錄音實際的音量差
(() => {
  const cache = new Map(), biq = (x, b0, b1, b2, a1, a2) => { let p = 0, q = 0; const y = new Float64Array(x.length); for (let i = 0; i < x.length; i++) { const v = x[i], o = b0 * v + p; p = b1 * v - a1 * o + q; q = b2 * v - a2 * o; y[i] = o; } return y; };
  const kpow = b => { if (cache.has(b)) return cache.get(b); const n = Math.min(b.length, Math.round(0.4 * b.sampleRate)); let s = 0;   // K 加權(48k 係數,44.1k 差很小)
    for (let c = 0; c < b.numberOfChannels; c++) { const y = biq(biq(b.getChannelData(c).slice(0, n), 1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73248077421585), 1, -2, 1, -1.99004745483398, 0.99007225036621); for (const v of y) s += v * v; }
    s /= n; cache.set(b, s); return s; };
  const U = userPiano, out = [];
  events.forEach((ev, i) => {
    const bal = compactChordBalance(ev, U), L = [];
    for (const n of ev.notes) { if (!n.freq || n.drum || !Number.isFinite(n.pvel)) continue;
      const key = Math.round(freqToMidi(n.freq)), regs = userPianoMatch(key, n.pvel, !!(ev.pedalOn || n.autoPedal), "attack", null, U); let p = 0;
      for (const r of regs) { const b = U.buf.get(r.path); if (b) p += kpow(b) * (r.amp * sfzVelAmp(r, n.pvel) * userLayerSmooth(r, n.pvel, U)) ** 2; }
      if (p > 0) L.push([n.pmel ? 1 : 0, key, +n.pvel.toFixed(1), +(10 * Math.log10(p)).toFixed(2), +(20 * Math.log10(pianoVelGain(n.pvel))).toFixed(2), +(20 * Math.log10(bal?.get(n) ?? 1)).toFixed(2)]); }
    if (L.some(x => x[0]) && L.some(x => !x[0])) out.push({ m: ev.mIdx + 1, L });
  });
  return out;
})()
