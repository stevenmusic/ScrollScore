// 放踏板、放鍵之後琴音怎麼收(照 App 實際播放,說明見 README.md)。每個音單獨彈,量放開後的音量;只印數字。
// 用法:node pedal.mjs <音源資料夾|builtin> <輸出資料夾> [--root 另一個版本的 App 資料夾]
import { spawnSync } from "node:child_process"; import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), a = process.argv.slice(2);
const i = a.indexOf("--root"), root = path.resolve(i < 0 ? path.join(HERE, "../../..") : a.splice(i, 2)[1]), [dir, out0] = a, out = path.resolve(out0); fs.mkdirSync(out, { recursive: true });
// 每小節一個音,一拍一秒:P1 = 踩踏板 1 秒、P3 = 踩 3 秒(都彈四分音符,只靠踏板留住)、K1 = 不踩踏板按 1 秒
const KEYS = []; for (let k = 24; k <= 88; k += 4) KEYS.push(k);
const NAME = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"], ev = [];
for (const m of ["P1", "P3", "K1"]) for (const k of KEYS) ev.push({ m, k });
const ped = t => `<direction placement="below"><direction-type><pedal type="${t}" line="no"/></direction-type><staff>1</staff></direction>`;
const rest = n => `<note><rest/><duration>${n}</duration><voice>1</voice><type>${n === 1 ? "quarter" : "half"}</type></note>`;
const xml = `<?xml version="1.0"?><score-partwise version="3.1"><work><work-title>Pedal test</work-title></work><part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1">` +
  [...ev, null].map((e, j) => { const at = j ? "" : `<attributes><divisions>1</divisions><key><fifths>0</fifths></key><time><beats>5</beats><beat-type>4</beat-type></time><clef><sign>G</sign><line>2</line></clef></attributes><direction><direction-type><dynamics><mf/></dynamics></direction-type></direction><direction><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>60</per-minute></metronome></direction-type><sound tempo="60"/></direction>`;
    if (!e) return `<measure number="${j + 1}">${at}${rest(2)}${rest(2)}${rest(1)}</measure>`;
    const n = NAME[e.k % 12], nt = `<note><pitch><step>${n[0]}</step>${n[1] ? "<alter>1</alter>" : ""}<octave>${Math.floor(e.k / 12) - 1}</octave></pitch><duration>1</duration><voice>1</voice><type>quarter</type></note>`;
    const body = e.m === "P1" ? ped("start") + nt + ped("stop") + rest(2) + rest(2) : e.m === "P3" ? ped("start") + nt + rest(2) + ped("stop") + rest(2) : nt + rest(2) + rest(2);
    return `<measure number="${j + 1}">${at}${body}</measure>`; }).join("") + "</part></score-partwise>";
const sc = path.join(out, "pedal.musicxml"), w = path.join(out, "pedal.wav"); fs.writeFileSync(sc, xml);
const arg = [path.join(HERE, "../render.mjs"), sc, w, "--root", root, "--ls", JSON.stringify({ scrollscore_prefs: JSON.stringify({ rubatoOn: false }), ss_userPianoSpace: "0", ss_userPianoMem: "1" })];
if (dir !== "builtin") arg.push("--sfzdir", path.resolve(dir), "--sfz", "300 grand compact.sfz");
const r = spawnSync(process.execPath, arg, { encoding: "utf8", maxBuffer: 1 << 28 }); if (r.status) { console.error((r.stderr || "").slice(-2000)); process.exit(1); }
const b = fs.readFileSync(w); fs.unlinkSync(w); const ch = b.readUInt16LE(22), sr = b.readUInt32LE(24), N = (b.length - 44) / 4 / ch, p = new Float64Array(N + 1);
let on0 = -1; for (let n = 0; n < N; n++) { let s = 0; for (let c = 0; c < ch; c++) s += b.readFloatLE(44 + (n * ch + c) * 4) ** 2; if (on0 < 0 && s > 1e-6) on0 = n / sr; p[n + 1] = p[n] + s; }
const db = (t, d) => { const x = Math.max(0, Math.round(t * sr)), y = Math.min(N, x + Math.round(d * sr)); return y > x ? 10 * Math.log10((p[y] - p[x]) / (y - x) + 1e-14) : NaN; };
console.error("第一個音在", on0.toFixed(3), "秒,長度", (N / sr).toFixed(1));
const T = [0.03, 0.06, 0.1, 0.15, 0.2, 0.3, 0.5, 0.8, 1.2], F = x => (Number.isFinite(x) ? x.toFixed(1) : "-").padStart(6);
let last = ""; ev.forEach((e, j) => { let t0 = on0 + j * 5 - 0.3; while (t0 < on0 + j * 5 + 0.3 && db(t0 + 0.01, 0.01) < db(t0 - 0.01, 0.01) + 9) t0 += 0.01; const td = t0 + (e.m === "P3" ? 3 : 1), pre = db(td - 0.1, 0.1);
  if (e.m !== last) { last = e.m; console.log(`\n${{ P1: "踩踏板 1 秒", P3: "踩踏板 3 秒", K1: "不踩踏板按 1 秒" }[e.m]}(放開後的音量,跟放開前 0.1 秒比,dB)\n鍵   放開前/起音 | 秒 ${T.map(x => String(x).padStart(5)).join(" ")} | 掉 20dB  40dB 秒`); }
  const E = []; for (let q = 0; q < 95; q++) E.push(db(td + q * 0.02, 0.02) - pre); const fall = x => { let q = E.length - 1; while (q >= 0 && !(E[q] > -x)) q--; return (q + 1) * 0.02; };
  console.log(String(e.k).padStart(3) + F(pre - db(t0, 0.3)) + "      |   " + T.map(x => F(db(td + x - 0.01, 0.02) - pre)).join("") + " |" + fall(20).toFixed(2).padStart(6) + fall(40).toFixed(2).padStart(6)); });
