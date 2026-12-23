#!/usr/bin/env python3
"""真人演奏固定評測:一個指令重跑。App 的程式與聲音都不動,只量數字。
  python3 tools/audiotest/human_eval/run.py                 流行(主要)+ 古典(參考)
  python3 tools/audiotest/human_eval/run.py pop             只跑流行:pop_test.txt 176 首(分「真人速度」與「固定拍」兩組),都不能拿去訓練
  python3 tools/audiotest/human_eval/run.py pop --system 新模型=輸出目錄[:變體]     把別的模型一起逐首配對比較(可重複;格式見 pop_metrics.py)
  python3 tools/audiotest/human_eval/run.py asap            只跑古典:asap_test.txt 22 首
  python3 tools/audiotest/human_eval/run.py retrain         重訓「沒看過測試曲」的每小節模型 → bar_model_clean.json(只給評測當公平基準)
  python3 tools/audiotest/human_eval/run.py repro           CLAUDE.md 舊基準用的 160 首慢歌(含訓練過的歌,只用來核對舊數字)
資料第一次執行時下載到 --data(預設 ~/.cache/scrollscore-eval,或環境變數 SCROLLSCORE_EVAL_DATA),不放進 repo。
需要:python3 -m pip install numpy mido(retrain 另外要 scikit-learn)、node 與 playwright(tools/audiotest 裡 npm ci)。"""
import argparse, concurrent.futures as cf, hashlib, json, os, shutil, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; AT = HERE.parent; ROOT = AT.parent.parent
sys.path[:0] = [str(HERE), str(AT)]
POP_URL = 'https://zenodo.org/api/records/13167761/files/Pop1K7.zip/content'; POP_MD5 = 'a75ead698067502bcaaa332af4880f83'   # CC BY 4.0
ASAP_COMMIT = '4097b45757bed854818cf87e77b92323ebf90615'; ASAP_URL = f'https://raw.githubusercontent.com/CPJKU/asap-dataset/{ASAP_COMMIT}/'   # CC BY-NC-SA 4.0:只評測,不訓練、不散布
CLEAN = HERE / 'bar_model_clean.json'

def names(f): return [l.split('\t')[0].strip() for l in open(HERE / f, encoding='utf8') if l.strip() and not l.startswith('#')]
def groups(): return dict(l.strip().split('\t')[:2] for l in open(HERE / 'pop_test.txt', encoding='utf8') if l.strip() and not l.startswith('#'))
def fetch(url, out, md5=None):
    if out.exists(): return out
    out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_name(out.name + '.part')
    for k in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, 'wb') as w: shutil.copyfileobj(r, w, 1 << 20)
            break
        except OSError as e:
            if k == 3: raise SystemExit(f'下載失敗:{url}\n{e}')
            time.sleep(2 ** (k + 1))
    if md5:
        h = hashlib.md5()
        with open(tmp, 'rb') as r:
            for b in iter(lambda: r.read(1 << 20), b''): h.update(b)
        if h.hexdigest() != md5: raise SystemExit(f'檔案檢查碼不符:{out}')
    tmp.replace(out); return out

def bpm_of(mid):
    import mido
    for m in mido.MidiFile(mid).tracks[0]:
        if m.type == 'marker' and m.text.startswith('global_bpm'): return int(m.text.split('_')[-1])
def _convert(a):
    import pop_cover_to_xml as pc
    mid, xml, js, title = a
    if not (os.path.exists(xml) and os.path.exists(js)): pc.convert(mid, xml + '.tmp', js, title); os.replace(xml + '.tmp', xml)
def pop_midis(data):
    z = zipfile.ZipFile(fetch(POP_URL, data / 'Pop1K7.zip', POP_MD5)); d = data / 'pop_midi'; out = {}
    for n in z.namelist():
        if n.startswith('Pop1K7/midi_analyzed/') and n.endswith('.mid'):
            s, f = n.split('/')[-2:]; p = d / f'{s}_{f}'; out[p.stem] = p
            if not p.exists(): d.mkdir(parents=True, exist_ok=True); p.write_bytes(z.read(n))
    return out
def pop_scores(mids, which, outdir):
    outdir.mkdir(parents=True, exist_ok=True); miss = [n for n in which if n not in mids]
    if miss: raise SystemExit(f'資料集裡找不到 {miss[:5]}')
    with cf.ProcessPoolExecutor() as ex: list(ex.map(_convert, [(str(mids[n]), f'{outdir}/{n}.musicxml', f'{outdir}/{n}.json', 'Pop cover ' + n) for n in which], chunksize=4))
    return outdir

def app_key(*extra):
    """App 或工具一改就換目錄,不會讀到舊結果"""
    h = hashlib.sha256((ROOT / 'index.html').read_bytes())
    for f in extra: h.update(Path(f).read_bytes())
    return h.hexdigest()[:10]
def playwright_ok():
    nm = AT / 'node_modules' / 'playwright'
    if not nm.exists() and Path('/opt/node-tools/node_modules/playwright').exists():   # 雲端環境預裝的那一份
        nm.parent.mkdir(exist_ok=True); nm.symlink_to('/opt/node-tools/node_modules/playwright')
    if not nm.exists(): raise SystemExit('找不到 playwright:請先在 tools/audiotest 執行 npm ci')
def workers(cmds):
    ps = [subprocess.Popen([str(x) for x in c], cwd=cwd) for c, cwd in cmds]; bad = [p.wait() for p in ps]
    if any(bad): print('⚠ 有曲子沒跑成功,報告會列出跳過的歌', file=sys.stderr)
def dump(xml, out, jobs, *more): playwright_ok(); workers([(['node', HERE / 'app_dump.mjs', xml, out, i, jobs, *more], None) for i in range(jobs)]); return out
def save(a, name, md, js):
    a.out.mkdir(parents=True, exist_ok=True); (a.out / f'{name}.md').write_text(md, encoding='utf8')
    (a.out / f'{name}.json').write_text(json.dumps(js, ensure_ascii=False), encoding='utf8'); print(md); print(f'\n報告:{a.out / name}.md、.json')

def pop(a):
    import pop_metrics as M
    test = names('pop_test.txt'); xml = pop_scores(pop_midis(a.data), test, a.data / 'pop_test'); var = 'current,clean' if CLEAN.exists() else 'current'
    out = a.data / 'app' / ('pop_' + app_key(HERE / 'app_dump.mjs', *([CLEAN] if CLEAN.exists() else [])))
    dump(xml, out, a.jobs, '--variants', var, *(['--bar-model', CLEAN] if CLEAN.exists() else []))
    S = {'App 現況': (str(out), 'current')}
    if CLEAN.exists(): S['App 公平基準'] = (str(out), 'clean')
    for x in a.system:
        n, d = x.split('=', 1); d, _, v = d.partition(':'); S[n] = (d, v or 'current')
    base = 'App 公平基準' if CLEAN.exists() else 'App 現況'
    res, sk = M.evaluate(str(xml), S, test); g = groups(); parts = []; js = {}
    for lab, note in (('真人速度', '主要指標:速度會飄,是真人彈的'), ('固定拍', '參考:整首貼合固定速度的格子、力度也很平,多半是電腦編曲或對拍修過,不代表真人表情'), (None, '全部合計')):
        r = {n: x for n, x in res.items() if lab is None or g[n] == lab}; m, j = M.report(r, S, base); js[lab or '全部'] = j; parts.append(f'## {lab or "全部"}:{len(r)} 首({note})\n{m}')
    md = '\n\n'.join(parts)
    head = f'# 流行:{len(res)}/{len(test)} 首(Pop1K7 真人翻彈)\n\n「App 現況」的每小節模型訓練時看過測試曲(≤105 BPM 的 {sum(bpm_of(a.data / "pop_midi" / (n + ".mid")) <= 105 for n in test)} 首),分數偏高;「App 公平基準」換成沒看過的版本,新模型要跟這一欄比。'
    if sk: head += '\n\n跳過:' + '、'.join(f'{n}({w})' for n, w in sk)
    save(a, 'pop', head + '\n\n' + md, dict(js, skipped=sk, per_song=res))

def repro(a):
    import pop_metrics as M
    m = pop_midis(a.data); order = sorted(m, key=lambda n: (n[:7], n[8:] + '.mid')); slow = [n for n in order if bpm_of(m[n]) <= 85][:160]
    xml = pop_scores(m, slow, a.data / 'pop_repro'); out = dump(xml, a.data / 'app' / ('repro_' + app_key(HERE / 'app_dump.mjs')), a.jobs, '--variants', 'current,nobar')
    S = {'App 現況': (str(out), 'current'), '關掉每小節模型': (str(out), 'nobar')}; res, sk = M.evaluate(str(xml), S, slow); md, js = M.report(res, S, 'App 現況')
    save(a, 'repro', f'## 舊基準核對:{len(res)} 首慢歌(≤85 BPM,含訓練過的歌)\n' + md, dict(js, skipped=sk, per_song=res))

def retrain(a):
    m = pop_midis(a.data); ban = set(names('pop_test.txt')) | set(names('pop_exclude.txt')); tr = [n for n in sorted(m) if n not in ban and bpm_of(m[n]) <= 105]
    xml = pop_scores(m, tr, a.data / 'pop_train'); out = dump(xml, a.data / 'app' / ('train_' + app_key(HERE / 'app_dump.mjs')), a.jobs, '--features')
    w = a.data / 'retrain'; w.mkdir(exist_ok=True); d = w / 'dump'; shutil.rmtree(d, ignore_errors=True); d.mkdir()
    for f in out.glob('*.json'):
        x = json.loads(f.read_text()); (d / f.name).write_text(json.dumps(dict(p=x['p'], F=x['F'], notes=x['V']['current'])))
    subprocess.run([sys.executable, str(AT / 'pop_bar_model.py'), str(xml), str(d), '--cv'], cwd=w, check=True); shutil.copy(w / 'bar_model.json', CLEAN); print('寫入', CLEAN)

def asap(a):
    d = a.data / 'asap' / ASAP_COMMIT[:8]; fetch(ASAP_URL + 'metadata.csv', d / 'metadata.csv')
    import csv
    want = names('asap_test.txt'); get = []; mx = []; mm = []; xmls = []
    for f in want:
        i = f.replace('/', '-'); x = d / 'nxml' / f'{i}.musicxml'; get.append((ASAP_URL + f + '/xml_score.musicxml', x)); xmls.append(f'nxml/{i}.musicxml')
        for r in csv.DictReader(open(d / 'metadata.csv')):
            if r['folder'] != f or r['robust_note_alignment'] != '1.0' or not r['match_file']: continue
            s = i + '__' + Path(r['match_file']).stem; get += [(ASAP_URL + r['match_file'], d / 'async/nasap' / (s + '.match')), (ASAP_URL + r['midi_performance'], d / 'async/nmid' / (s + '.mid'))]
            mx.append(f'nasap/{s}.match\t/{i}.musicxml'); mm.append(f'nasap/{s}.match\tnmid/{s}.mid')
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(lambda t: fetch(*t), get))
    (d / 'async/match_xml.txt').write_text('\n'.join(mx) + '\n'); (d / 'async/match_mid.txt').write_text('\n'.join(mm) + '\n')
    pd = f'pd_{app_key(AT / "perf_dump.mjs")}'; (d / pd).mkdir(exist_ok=True); playwright_ok(); L = []
    for k in range(a.jobs): p = d / f'list_{k}.txt'; p.write_text('\n'.join(xmls[k::a.jobs]) + '\n'); L.append((['node', AT / 'perf_dump.mjs', p, pd], d))
    workers(L); r = subprocess.run([sys.executable, '-W', 'ignore', str(AT / 'perf_compare.py'), pd], cwd=d, capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr)
    tail = {l.split()[0]: [float(l.split()[2]), float(l.split()[4])] for l in r.stdout.strip().split('\n\n')[-1].splitlines()}
    lab = dict(vel_note='逐音力度相關', vel_bar='每全音符力度相關', tempo='局部速度相關', vel_sd='力度標準差', bar_sd='每全音符力度標準差', mel='旋律比同時其他音大', tempo_sd='局部速度起伏', ped_frac='踩踏板的比例', ped_agree='踏板一致程度', ped_press='每全音符踩踏板次數')
    done = len([1 for l in r.stdout.splitlines() if '力度相關 App' in l])
    md = f'## 古典(參考):{done}/{len(want)} 首((n)ASAP,每首 ≥ 3 位鋼琴家)\n\n「真人」= 每位鋼琴家跟其他人的平均比,是做得到的上限。App 的彈性速度模型是用整份 ASAP 訓練的,**速度那一列看過這些曲子**,不是乾淨的測試。\n\n| 指標 | App | 真人 |\n|---|---|---|\n' + '\n'.join(f'| {lab.get(k, k)} | {v[0]:.3f} | {v[1]:.3f} |' for k, v in tail.items()) + '\n\n```\n' + r.stdout.strip().rsplit('\n\n', 1)[0] + '\n```'
    save(a, 'asap', md, dict(summary=tail, pieces=want, done=done))

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', nargs='?', default='all', choices=['all', 'pop', 'asap', 'retrain', 'repro']); p.add_argument('--system', action='append', default=[], metavar='名稱=目錄[:變體]')
    p.add_argument('--data', type=Path, default=Path(os.environ.get('SCROLLSCORE_EVAL_DATA', Path.home() / '.cache/scrollscore-eval'))); p.add_argument('--out', type=Path)
    p.add_argument('--jobs', type=int, default=max(1, min(4, os.cpu_count() or 1))); a = p.parse_args(); a.data = a.data.resolve(); a.out = (a.out or a.data / 'report').resolve()
    for f in ([pop, asap] if a.what == 'all' else [globals()[a.what]]): f(a)
