"""把網路權重與程式寫進 index.html 的 NN_PERF 區塊(單檔架構)。用法:python3 inject.py <力度 model.json> <flow.json> <async.json> [index.html]"""
import sys,json,os,re
H=os.path.dirname(os.path.abspath(__file__));v,t,a=sys.argv[1:4];out=sys.argv[4] if len(sys.argv)>4 else os.path.join(H,'../../../index.html')
src=lambda f:re.sub(r'^(export |import\{.*\n)','',open(os.path.join(H,f),encoding='utf8').read(),flags=re.M)
js=lambda f:json.dumps(json.load(open(f)),separators=(',',':'),ensure_ascii=False)
B,E='/* NN_PERF 開始:由 tools/audiotest/pop_net/inject.py 產生,不要直接改 */','/* NN_PERF 結束 */'
blk='\n'.join([B,src('app_glue.js').rstrip(),f'const NN_VEL_MODEL = {js(v)};',f'const NN_FLOW_MODEL = {js(t)};',f'const NN_ASYNC_MODEL = {js(a)};','const NNP = (() => {',src('velmodel.mjs').rstrip(),src('timing.mjs').rstrip(),src('flow.mjs').rstrip(),'return { loadModel, perform, mulberry32, loadTiming, asynchrony, loadFlow, flowTempo, flowOnsets, flowSongSeed, flowGauss };','})();',E])
s=open(out,encoding='utf8').read()
if B in s: i,j=s.index(B),s.index(E)+len(E);s=s[:i]+blk+s[j:]
else:
    k='/* 伴奏和弦不要突然太強(ACC_STEADY';assert s.count(k)==1;s=s.replace(k,blk+'\n'+k)
open(out,'w',encoding='utf8').write(s);print('ok',len(blk)//1000,'kB')
