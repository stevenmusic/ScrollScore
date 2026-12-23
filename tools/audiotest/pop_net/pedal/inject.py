"""把踏板網路寫進 index.html 的 NN_PEDAL 區塊(單檔架構)。用法:python3 inject.py <model.json> [index.html]"""
import sys,json,os,re
H=os.path.dirname(os.path.abspath(__file__));out=sys.argv[2] if len(sys.argv)>2 else os.path.join(H,'../../../../index.html')
rd=lambda f:open(os.path.join(H,f),encoding='utf8').read().rstrip()
B,E='/* NN_PEDAL 開始:由 tools/audiotest/pop_net/pedal/inject.py 產生,不要直接改 */','/* NN_PEDAL 結束 */'
blk='\n'.join([B,rd('glue.js'),'const NN_PEDAL_MODEL = '+json.dumps(json.load(open(sys.argv[1])),separators=(',',':'),ensure_ascii=False)+';','const NN_LIFT_MODEL = '+rd('lift.json')+';','const NNPED = (() => {',re.sub(r'^export ','',rd('pedal.mjs'),flags=re.M),'return { pedalFeatures, loadPedal, pedalRun };','})();',E])
s=open(out,encoding='utf8').read()
if B in s:i,j=s.index(B),s.index(E)+len(E);s=s[:i]+blk+s[j:]
else:
    k='/* NN_PERF 開始';assert s.count(k)==1;s=s.replace(k,blk+'\n'+k)
open(out,'w',encoding='utf8').write(s);print('ok',len(blk)//1000,'kB')
