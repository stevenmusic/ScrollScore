/* 真人演奏神經網路(NN_PERF,使用者 2026-12:「自主深度學習,訓練模型,模擬真人彈奏的情感,主要用於流行歌彈奏」;只用在非古典的鋼琴):
   三個小網路,都只看樂譜(音高、位置、速度),用 Pop1K7 的真人流行鋼琴翻彈訓練(CC BY 4.0;訓練程式與說明見 tools/audiotest/pop_net/README.md):
   ① 力度:每個音比整首平均大聲/小聲多少(標準化,× scale 8.5 = 真人的力度起伏)② 快慢:每半小節的速度,加上每個起音早一點、晚一點 ③ 先後:同時彈的音各早晚幾毫秒。
   段落大小聲仍以 App 的規則為主(使用者聽過、選過的),網路取代「每小節模型」的預測與「小節裡每個音的輕重」;
   網路開著時保護只管「比真人還少見」的突出:伴奏比旋律大 14 以上(onTop)、八度的低音比上面大 10 以上(bassOct)、伴奏和弦高出附近 9 以上(accUp)、
   右手平均沒比左手大 3.5(hands,真人最少的一成);超過的部分收掉六成(keep 0.4)。真人範圍內不動——左右手比例、和弦裡誰大聲,網路已經從真人學到了,規則再壓一次反而聽得出來。
   後面所有保護(導歌往上、段落銜接、副歌不變小、開頭/安靜處下限、伴奏和弦不突出、低音、重音、右手比左手大聲)照舊。
   網路用原調的音高、譜上寫的速度,所以移調、改速度滑桿不會改變演奏。
   2026-12-24 使用者:「推上網站」→ 力度(連同踏板 NN_PEDAL、技巧 POP_TECH)是網站預設,?nn=0 回舊規則;快慢、起音早晚、先後(②③)還沒換:time 只在 ?nn=1 開,
   網站預設的時間照舊由規則決定(彈性速度模型 + 兩手配合 POP_HANDS_TIME)。程式裡用 window.NN_PERF_OVERRIDE({ on:false } / { time:true }) */
const NN_PERF = Object.assign({ on: true, time: false, scale: 8.5, within: 1, line: [1.35, 1.18], chord: 1.1, lineTop: 99, hands: 3.5, onTop: -14, bassOct: 10, accUp: 9, accDown: 11, keep: 0.4, range: 0.6, bar: 0.75, barMarks: 0.35, tau: 0.5, tempo: 1, flowTries: 1, flowBlend: 0, flowLo: -0.15, flowHi: 0.09, flowRise: 0.05, flowSharp: 0, flowGain: [1.2, 0], onset: 0, onsetLevel: [0.1, 0.45], onsetGrid: 0, onsetEven: 0.05, runSec: [0.26, 0.4], onsetCap: 0.5, async: 1, asyncSpread: 1, asyncCap: 25, minNotes: 24 }, window.NN_PERF_OVERRIDE || {});
try { const q = new URLSearchParams(location.search).get("nn"); if (q === "0") NN_PERF.on = false; else if (q === "1") NN_PERF.on = NN_PERF.time = true; } catch (e) {}
let nnCache = null, nnModels = null;
function nnOn(){ return NN_PERF.on && NN_VEL_MODEL && classicalProbInfo().p < 0.5; }
function nnTimeOn(){ return NN_PERF.time && nnOn(); }   // 快慢、起音早晚、先後也用網路(只在 ?nn=1)
function nnActive(){ return nnOn() && nnScore().ok; }   // 這首真的用網路(太短的曲子照舊規則)
// 樂譜 → 網路的輸入(照演奏順序,反覆記號已展開)。同一時間同一個鍵(兩個聲部重疊)算一個音;倚音、裝飾音不算
function nnScore(){
  if (nnCache && nnCache.events === events) return nnCache;
  const c = nnCache = { events, ok: false }, T = transposeSemitones || 0, U = 48;   // 48 單位 = 一個全音符
  const bars = [], beat = [];   // beat[小節] = { b0: 這小節從第幾拍開始, len: 一拍多長(全音符), n: 幾拍 }
  const info = new Map(); for (const ev of events) if (ev.mIdx != null && !info.has(ev.mIdx)) info.set(ev.mIdx, ev);
  let cum = 0, prev = { barLen: 1, beatLen: 0.25 };
  perfMeasures.forEach((m, i) => {
    const e = info.get(i) || prev; if (info.get(i)) prev = e;
    // 開頭的弱起小節:barPos 已經對齊到小節尾端,小節起點往前補滿
    const shift = i === 0 && info.get(0) ? Math.max(0, (e.barPos || 0) - (e.tWhole - m.start)) : 0;
    const s = Math.round((m.start - shift) * U), z = Math.round((perfMeasures[i + 1] ? perfMeasures[i + 1].start : m.end) * U), bl = e.beatLen > 0 ? e.beatLen : 0.25;
    const B = Math.round(bl * U); bars.push([s, Math.max(1, z - s), B === 18 || B === 24 ? B : 12]);
    const nb = Math.max(1, Math.round((z - s) / U / bl)); beat.push({ s: s / U, b0: cum, len: bl, n: nb }); cum += nb;
  });
  const by = new Map();
  for (const ev of events) {
    if (ev.mIdx == null || !beat[ev.mIdx]) continue;
    const b = beat[ev.mIdx], q = Math.round(ev.tWhole * U), fq = (b.b0 + (ev.tWhole - b.s) / b.len) * 12;
    for (const n of ev.notes) {
      if (n.drum || !n.freq) continue;
      const p = Math.round(freqToMidi(n.freq)) - T, k = q * 128 + p; let r = by.get(k);
      if (!r) by.set(k, r = { q, p, fq, bar: ev.mIdx, roll: false, refs: [] });
      r.refs.push(n); if (n.rollIndex != null || ev.arpCount) r.roll = true;
    }
  }
  const N = c.notes = [...by.values()].sort((a, b) => a.q - b.q || a.p - b.p);
  if (N.length < NN_PERF.minNotes || bars.length < 4) return c;
  for (let i = 1; i < N.length; i++) if (N[i].q === N[i - 1].q) N[i].fq = N[i - 1].fq;
  if (!nnModels) nnModels = { vel: NNP.loadModel(NN_VEL_MODEL), async: NNP.loadTiming(NN_ASYNC_MODEL) };
  // 一小節幾拍:最常見的拍號
  const cnt = {}; for (const b of beat) cnt[b.n] = (cnt[b.n] || 0) + 1;
  c.bpb = +Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a])[0]; c.bars = bars; c.beat = beat;
  c.qpm = scoreSoundTempo > 0 ? scoreSoundTempo : 100; c.felt = c.qpm * 0.25 / prev.beatLen; c.ok = true;
  return c;
}
// 每個音的力度(標準化,整首平均 0)與每小節平均
function nnRawVelocity(){
  const c = nnScore(); if (!c.ok || c.z) return c;
  // 每首歌有自己的彈奏習慣(網路裡一組隨機數,整首不變):種子由樂譜算出來,同一首每次一樣、移調也一樣,不同的歌不一樣。以前每首都用同一個種子 = 每首歌同一種習慣,一聽就認得出來
  let h = 2166136261; for (const x of c.notes) h = Math.imul(h ^ (x.q * 128 + x.p), 16777619);
  c.z = NNP.perform(nnModels.vel, c.notes.map(x => x.q), c.notes.map(x => x.p), c.qpm, c.bars, NN_PERF.tau, h | 0).z;
  return c;
}
function nnVelocity(){
  const c = nnRawVelocity(); if (!c.ok || c.zb) return c;
  const N = c.notes, r = c; c.zb = new Map(); const s = {}, k = {};
  N.forEach((x, i) => { s[x.bar] = (s[x.bar] || 0) + r.z[i]; k[x.bar] = (k[x.bar] || 0) + 1; });
  for (const b in s) c.zb.set(+b, s[b] / k[b]);
  // 小節裡的輕重分三份:旋律/伴奏整體差多少(× within)、同一個角色的線條隨時間的起伏(× line [旋律, 伴奏])、同一個角色同時彈的音彼此的差別(× chord)。
  // 網路的平均會縮(線條起伏只有真人的一半,但方向是對的),所以把線條放大回真人的幅度。以前改用隨機數補滿(tau 1):大小對、位置不對,聽起來忽大忽小;
  // 全拿掉(tau 0)又太規律、重複的小節一模一樣。tau 0.5 時重複小節每個音差 1.24(真人 1.34;tau 1 是 2.36、tau 0 約 0.9)
  const rs = {}, role = x => x.bar * 2 + (x.refs.some(n => n.pmel) ? 1 : 0);
  N.forEach((x, i) => { const e = rs[role(x)] = rs[role(x)] || [0, 0]; e[0] += r.z[i]; e[1]++; });
  const on = {}, chord = x => x.q * 2 + role(x) % 2; N.forEach((x, i) => { const e = on[chord(x)] = on[chord(x)] || [0, 0]; e[0] += r.z[i]; e[1]++; });
  const g = Array.isArray(NN_PERF.line) ? NN_PERF.line : [NN_PERF.line, NN_PERF.line];
  c.of = new Map(); N.forEach((x, i) => { const a = role(x) % 2, e = rs[role(x)], m = e[0] / e[1], o = on[chord(x)], h = o[0] / o[1], v = [m - c.zb.get(x.bar), (h - m) * (a ? g[0] : g[1]) + (r.z[i] - h) * NN_PERF.chord]; for (const n of x.refs) c.of.set(n, v); });
  return c;
}
// 取代 popBarModel:小節平均 = App 規則與網路混合(都先標準化,再照 App 的起伏大小換回來),小節裡的輕重 = 網路 + 譜上寫的漸強漸弱
function nnApplyVelocity(hasMarks){
  const c = nnVelocity(); if (!c.ok) return false;
  const w = hasMarks ? NN_PERF.barMarks : NN_PERF.bar, B = new Map();
  for (const ev of events) for (const n of ev.notes) { if (!c.of.has(n) || n.pvel == null) continue; let b = B.get(ev.mIdx); if (!b) B.set(ev.mIdx, b = { v: 0, l: 0, k: 0 }); b.v += n.pvel; b.l += n._lvl || 0; b.k++; }
  const idx = [...B.keys()].sort((a, b) => a - b), A = idx.map(i => B.get(i).v / B.get(i).k), Z = idx.map(i => c.zb.get(i));
  const st = a => { const m = a.reduce((s, x) => s + x, 0) / a.length, d = Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / a.length) || 1; return [a.map(x => (x - m) / d), m, d]; };
  const [za, ma, da] = st(A), [zn] = st(Z), [zm] = st(za.map((x, i) => (1 - w) * x + w * zn[i]));
  // 每小節「App 要的大小 − 網路自己的大小」放在小節中點、中間內插(不會在小節線跳一階)。只內插這個差:網路的音本來就會慢慢漸強漸弱,
  // 以前內插整個小節平均,小節裡的漸強漸弱等於算了兩次
  // lineTop:超過的部分只留四成(99 = 不收;新的起伏模型突出的音跟真人一樣多)
  const top = y => { const k = NN_PERF.lineTop; return y > k ? k + 0.4 * (y - k) : y; };
  const T = idx.map((_, i) => ma + da * zm[i]), at = new Map(idx.map((m, i) => [m, i])), G = T.map((x, i) => x - NN_PERF.scale * Z[i]);
  for (const ev of events) for (const n of ev.notes) {
    if (!c.of.has(n) || n.pvel == null) continue;
    const i = at.get(ev.mIdx), b = B.get(ev.mIdx), ps = i + Math.max(0, Math.min(1, (ev.barPos || 0) / (ev.barLen || 1)));
    n.pvel = Math.max(8, Math.min(124, barGlide(G, ps) + NN_PERF.scale * (Z[i] + NN_PERF.within * c.of.get(n)[0] + top(c.of.get(n)[1])) + (n._lvl || 0) - b.l / b.k));
  }
  return true;
}
// 整首大小聲的範圍(NN_PERF.range):1 = 照 App 的段落起伏(使用者選過的寬動態,每小節力度的標準差約 11);0.5 左右 = 流行鋼琴翻彈真人的幅度(約 6);0.6 = 使用者選的折衷(2026-12-23)。
// 只縮每小節平均離整首平均的距離(小節中點內插),小節裡的輕重不變;譜上寫的力度記號、漸強漸弱(_lvl)不縮
function nnRange(){
  const k = NN_PERF.range; if (k === 1 || !nnActive()) return;
  const B = new Map(); let S = 0, C = 0;
  for (const ev of events) for (const n of ev.notes) { if (n.drum || !n.freq || n.pvel == null) continue; let b = B.get(ev.mIdx); if (!b) B.set(ev.mIdx, b = [0, 0]); const v = n.pvel - (n._lvl || 0); b[0] += v; b[1]++; S += v; C++; }
  if (!C) return;
  const idx = [...B.keys()].sort((a, b) => a - b), D = idx.map(i => (k - 1) * (B.get(i)[0] / B.get(i)[1] - S / C)), at = new Map(idx.map((m, i) => [m, i]));
  for (const ev of events) { if (!at.has(ev.mIdx)) continue; const d = barGlide(D, at.get(ev.mIdx) + Math.max(0, Math.min(1, (ev.barPos || 0) / (ev.barLen || 1))));
    for (const n of ev.notes) if (!n.drum && n.freq && n.pvel != null) n.pvel = Math.max(8, Math.min(124, n.pvel + d)); }
}
// 同時彈的音的先後(取代 pianoVelocityAsync / popChordSpread 的亂數與兩手各自的偏移)。最高音在拍點上;譜上寫的琶音不動
function nnApplyAsync(multiStaff){
  const c = nnScore(); if (!c.ok || !(NN_PERF.async > 0)) return false;
  const N = c.notes, v = N.map(x => Math.max(...x.refs.map(n => n.pvel || 60)));
  const ms = NNP.asynchrony(nnModels.async, N.map(x => x.fq), N.map(x => x.p), v, c.felt, NN_PERF.async, NN_PERF.asyncSpread, NN_PERF.asyncCap, 1, NNP.mulberry32(1), i => N[i].roll, i => N[i].q - c.bars[N[i].bar][0]);
  N.forEach((x, i) => { if (!x.roll) for (const n of x.refs) n.pdt = ms[i] / 1000; });
  // 正在彈等距快速單音音型的那隻手留在拍點上(連續的十六分音符要平均;跟 pianoVelocityAsync 同一條規則)
  const run = pianoRunHands(multiStaff);
  for (const ev of events) { const h = run && run.get(ev); if (h) for (const n of ev.notes) if (!n.drum && n.freq && h.has(multiStaff ? (n.staff || 1) : 1)) n.pdt = 0; }
  return true;
}
// 每個事件的速度倍率(< 1 慢);取代彈性速度模型對非古典的預測。譜上 rit./延長記號/a tempo、曲尾漸慢、快歌縮小照舊在後面處理。
// 第二代(NN_FLOW_MODEL,flow.mjs):每半小節一個速度,一個接一個生成,看得到前面怎麼彈、同樣的段落上次怎麼彈、這裡彈多大聲;
// 試彈 flowTries 種,挑最像「平均會怎麼彈」的那一種。半小節之間內插,不會突然換速度(flowSharp 把內插抹掉的差別補回來);每半小節最多加快 flowRise
function nnFlowScore(){
  const c = nnScore(); if (!c.ok || c.flow) return c.flow;
  nnRawVelocity();   // 只要音本身的大小(這時還沒分旋律/伴奏)
  if (!nnModels.flow) nnModels.flow = NNP.loadFlow(NN_FLOW_MODEL);
  const N = c.notes, q = N.map(x => Math.round(x.fq)), p = N.map(x => x.p), X = NN_PERF;
  const o = q.map((_, i) => i).sort((a, b) => q[a] - q[b] || p[a] - p[b]), at = a => o.map(i => a[i]), Q = at(q), P = at(p), Z = at(c.z);
  const seed = NNP.flowSongSeed(Q), t = NNP.flowTempo(nnModels.flow, Q, P, Z, c.felt, c.bpb, X.flowTries, X.flowBlend, 1, seed), y = t.y, L = y.length - 1;
  // flowGain [整體, 每首差多少]:真人有的歌很穩、有的歌很自由;每首歌抽一個自己的自由程度(同一首永遠一樣),最自由不超過一個標準差,免得忽快忽慢
  const free = X.flowGain[0] * Math.exp(X.flowGain[1] * Math.max(-2, Math.min(1, NNP.flowGauss(seed + 7)))), y0 = Array.from(y, v => v * free);
  // flowSharp:訓練資料的速度是從錄音「擬合」出來的,本來就被抹平一次,App 彈出來再被抹平一次 → 先把半小節之間的差別放大一點補回來
  for (let i = 0; i <= L; i++) y[i] = y0[i] + X.flowSharp * (y0[i] - (y0[Math.max(0, i - 1)] + y0[i] + y0[Math.min(L, i + 1)]) / 3);
  for (let i = 0; i < y.length; i++) y[i] = Math.max(X.flowLo, Math.min(X.flowHi, y[i]));
  for (let i = 1; i < y.length; i++) y[i] = Math.min(y[i], y[i - 1] + X.flowRise);
  const e = X.onset > 0 && NNP.flowOnsets(nnModels.flow, Q, P, Z, c.felt, t, c.bpb === 3 ? 36 : 48, X.onsetLevel, 1, 1, X.onsetGrid);
  return c.flow = { t, e, q: Q, order: o };
}
function nnTempoMult(scale){
  const c = nnScore(); if (!c.ok || !(NN_PERF.tempo > 0)) return null;
  const { t } = nnFlowScore(), Y = t.y, L = Y.length - 1, at = (a, k) => a[Math.max(0, Math.min(L, k))];
  // 半小節中點之間內插會把起伏抹平一截:先反推中點的值,讓每半小節的平均剛好是網路給的速度
  let y = Y; for (let k = 0; k < 4; k++) y = Y.map((v, i) => y[i] + v - (at(y, i - 1) + 6 * y[i] + at(y, i + 1)) / 8);
  return events.map(ev => {
    const b = c.beat[ev.mIdx]; if (!b) return 1;
    const x = (b.b0 + (ev.tWhole - b.s) / b.len - t.start) / t.len - 0.5, i = Math.floor(x), f = x - i;
    return Math.exp(scale * NN_PERF.tempo * (at(y, i) * (1 - f) + at(y, i + 1) * f));
  });
}
// 每個起音早一點、晚一點(兩手一起移,單位秒)。連續等距的快速音(每個音 ≤ runSec[0] 秒,到 runSec[1] 慢慢放開)相鄰兩個間隔最多差 onsetEven:使用者要十六分音符平均;
// 最多移到前後間隔的 onsetCap 倍;彈性速度關掉時不套用;播放速度調快時等比例縮小
function nnFlowOn(){ return nnTimeOn() && NN_PERF.onset > 0 && nnScore().ok; }   // 起音早晚由網路決定時,規則的拍內鬆緊(POP_MICRO)、律動感(POP_GROOVE)不用
function nnApplyOnsets(){
  const X = NN_PERF, c = nnScore(); if (!c.ok || !(X.onset > 0) || !rubatoEnabled()) return false;
  const { e, q, order } = nnFlowScore(), S = e.start, u = 5 / c.felt, fast = Math.min(1, c.qpm / Math.max(1, bpm())), L = S.length;
  const gap = k => k > 0 && k < L ? (q[S[k]] - q[S[k - 1]]) * u : 9, near = S.map((_, k) => Math.min(gap(k), gap(k + 1)));
  const d = Array.from(e.dt, (x, k) => Math.max(-X.onsetCap * near[k], Math.min(X.onsetCap * near[k], X.onset * x)));
  // 快速等距的音:這個音離「前後兩個音的正中間」最多多少,換算成相鄰兩個間隔最多差 onsetEven。慢慢推移照樣留著,只收掉一長一短
  const lim = near.map((z, k) => Math.abs(gap(k) - gap(k + 1)) < 1e-6 && z < X.runSec[1] ? X.onsetEven * z / 2 * (1 + 7 * Math.max(0, (z - X.runSec[0]) / (X.runSec[1] - X.runSec[0]))) : 0);
  for (let t = 0; t < 12; t++) for (let k = 1 + t % 2; k < L - 1; k += 2) if (lim[k]) { const m = (d[k - 1] + d[k + 1]) / 2; d[k] = m + Math.max(-lim[k], Math.min(lim[k], d[k] - m)); }
  S.forEach((a, k) => { for (let i = a; i < (k + 1 < L ? S[k + 1] : q.length); i++) for (const n of c.notes[order[i]].refs) n.pdt = (n.pdt || 0) + fast * d[k]; });
  return true;
}
