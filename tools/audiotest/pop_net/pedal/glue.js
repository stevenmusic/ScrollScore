/* 自動踏板照真人(NN_PEDAL,使用者 2026-12:「自主深度學習,訓練模型,模擬真人彈奏的情感,主要用於流行歌彈奏」;只用在非古典的鋼琴、
   譜上沒有踏板記號的地方。譜上有踏板記號照記號,巴洛克不踩,都跟以前一樣)。訓練程式與說明:tools/audiotest/pop_net/pedal/README.md。
   以前:和弦記號一換(沒有和弦記號就每小節)換一次踏板,放鍵後的音用「半踏板」慢慢收。
   現在:小網路看樂譜(兩手的音、最低音、小節位置、速度、和弦記號)決定在哪些十六分音符格換踏板(譜上和弦記號換根音而且低音也換時一定換),兩次換踏板之間整段踩著(音響到放開);
   用 Pop1K7 的真人翻彈訓練(CC BY 4.0;它的音長 = 弦真正停下來的時間,一次收掉一大片 = 踏板放開)。
   新和弦先響、舊和弦晚 PEDAL_CHANGE.lag 秒才收(真人中位數 0.044 秒)。斷音照寫的短。用原調音高與譜上速度,移調、改速度滑桿不會變。
   目前預設關閉,網址加 ?nn=1 才用;程式裡用 window.NN_PEDAL_OVERRIDE({ on:true }) */
const NN_PEDAL = Object.assign({ on: false, th: 0.35, bassTh: 0.2, maxWhole: 4, minNotes: 24 }, window.NN_PEDAL_OVERRIDE || {});
try { const q = new URLSearchParams(location.search).get("nn"); if (q === "0") NN_PEDAL.on = false; else if (q === "1") NN_PEDAL.on = true; } catch (e) {}
let nnPedalModel = null;
// 整首的踏板範圍(記譜位置,全音符);不適用時回傳 null(照以前的規則)
function nnPedalRanges(){
  if (!NN_PEDAL.on) return null;
  const S = 16, T = transposeSemitones || 0, eps = 1e-4, src = ev => ev.srcT != null ? ev.srcT : ev.tWhole;
  const seen = new Set(), q = [], p = [], onset = new Map();   // onset[格] = 這一格第一個起音的位置(剛好在格子上的優先)
  let endW = 0;
  for (const ev of events) {
    const w = src(ev), k = Math.round(w * S); let any = false;
    for (const n of ev.notes) {
      if (n.drum || !n.freq) continue;
      any = true; endW = Math.max(endW, w + n.durWhole);
      const m = Math.round(freqToMidi(n.freq)) - T, id = k * 128 + m;
      if (!seen.has(id)) { seen.add(id); q.push(k); p.push(m); }
    }
    if (any) { const o = onset.get(k); if (o == null || Math.abs(w * S - k) < Math.abs(o * S - k) - eps) onset.set(k, w); }
  }
  const n = Math.ceil(endW * S - eps);
  if (q.length < NN_PEDAL.minNotes || n < 4 * S) return null;
  // 小節裡第幾格(訓練資料是 4/4 與 3/4):比 16 格長的小節(12/8、9/8、6/4)每 12 格算一輪,其他超過的每 16 格
  const pos = new Uint8Array(n), first = events[0];
  measureRanges.forEach((m, i) => {
    const a = Math.round(m.start * S), z = Math.min(n, Math.round(m.end * S)), len = z - a;
    const shift = i === 0 && first.barPos != null ? Math.max(0, Math.round((first.barPos - (src(first) - m.start)) * S)) : 0;   // 弱起小節對齊到小節尾端
    const cyc = len <= 16 ? 16 : len % 12 === 0 || len === 18 ? 12 : 16;
    for (let t = Math.max(0, a); t < z; t++) pos[t] = (t - a + shift) % cyc;
  });
  const chord = chordSymbolTimes.length ? chordSymbolTimes.map(w => Math.round(w * S)) : null;
  // 換低音:這一格彈下的最低音是接下來一拍裡最低的、在中央 C 以下,而且音名跟前一小節最低的不同
  const lo = new Float64Array(n + 4).fill(999); q.forEach((k, i) => { if (k < n) lo[k] = Math.min(lo[k], p[i]); });
  const minIn = (a, b) => { let m = 999; for (let k = Math.max(0, a); k < b; k++) m = Math.min(m, lo[k]); return m; };
  const newBass = k => { const pr = minIn(k - 16, k); return lo[k] < 60 && lo[k] <= minIn(k, k + 4) && pr < 999 && lo[k] % 12 !== pr % 12; };
  // 譜上的和弦記號換了根音:低音也換(或附近沒有左手)就一定換踏板(使用者 2026-10:「和弦跟和弦之間還是會糊在一起」);
  // 低音沒換的和弦記號(多半只是上面的音變)交給網路。真人在「根音與低音都換」處 73% 換踏板、只看根音 55%
  const must = new Set(); let pr = null;
  for (const c of scoreHarmony.chords) { const k = Math.round(c.t * S); if (pr != null && c.root !== pr && (newBass(k) || minIn(k - 16, k + 16) >= 60)) must.add(k); pr = c.root; }
  if (!nnPedalModel) nnPedalModel = NNPED.loadPedal(NN_PEDAL_MODEL);
  const sec = 60 / (scoreSoundTempo > 0 ? scoreSoundTempo : 100) / 4;
  const P = NNPED.pedalRun(nnPedalModel, NNPED.pedalFeatures(q, p, n, sec, pos, chord), n);
  // 放開的地方。反覆記號跳走/跳進來的地方一定換(不然踏板範圍會接到別的段落)
  const cuts = new Set();
  for (let i = 1; i < events.length; i++) {
    const a = events[i - 1], b = events[i], jump = (src(b) - src(a)) - (b.tWhole - a.tWhole);
    if (Math.abs(jump) > eps) { cuts.add(Math.round(src(b) * S)); cuts.add(Math.round((src(b) - jump) * S)); }
  }
  const rel = [];   // [放開的位置, 再踩下的位置]
  let from = 0;
  const keys = [...onset.keys()].sort((a, b) => a - b), nextOn = k => { for (const x of keys) if (x >= k) return onset.get(x); return endW; };
  const add = t => { const w = onset.has(t) ? onset.get(t) : t / S; rel.push([w, onset.has(t) ? w : nextOn(t)]); from = t; };
  for (let t = keys[0] + 1; t < n; t++) {
    if (cuts.has(t) || (must.has(t) && onset.has(t)) || P[t] > (pos[t] === 0 && newBass(t) ? NN_PEDAL.bassTh : NN_PEDAL.th)) { add(t); continue; }
    // 太久沒放(網路整段都不確定):在這段最可能的地方補一次
    if (t - from >= NN_PEDAL.maxWhole * S) { let b = -1; for (let k = from + 1; k <= t; k++) if (onset.has(k) && (b < 0 || P[k] > P[b])) b = k; if (b > 0) { add(b); t = b; } else from = t; }
  }
  const out = []; let s = onset.get(keys[0]);
  for (const [a, b] of rel) { if (a > s + eps) out.push({ start: s, end: a }); s = Math.max(s, b); }
  if (endW > s + eps) out.push({ start: s, end: endW });
  return out;
}
