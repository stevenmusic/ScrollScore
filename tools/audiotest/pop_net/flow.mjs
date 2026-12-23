import{tempoFeatures,loadTiming}from"./timing.mjs";
import{mulberry32}from"./velmodel.mjs";
// 流行鋼琴的快慢(第二代):① flowTempo 每半小節一個速度,一個接一個生成(看得到前面怎麼彈、同樣的段落上次怎麼彈)② flowOnsets 每個起音比速度曲線早/晚幾毫秒。
// Python 版在 train/flow/,兩邊逐步驟對過(tau 0 時差 < 1e-3)
const fSoft=x=>Math.log1p(Math.exp(-Math.abs(x)))+Math.max(x,0),fSig=x=>1/(1+Math.exp(-x)),fClip=(x,a,b)=>Math.max(a,Math.min(b,x)),fMed=a=>{const s=Array.from(a).sort((x,y)=>x-y),h=s.length>>1;return s.length%2?s[h]:(s[h-1]+s[h])/2};
const fGelu=x=>.5*x*(1+Math.tanh(Math.sqrt(2/Math.PI)*(x+.044715*x*x*x))),fMod=(a,b)=>((a%b)+b)%b,fDot=(w,o,n,x,s=0)=>{for(let i=0;i<n;i++)s+=w[o*n+i]*x[i];return s};
// 讀譜的部分:空洞卷積;回傳每一格的隱藏向量與「平均會怎麼彈」
function fEncode(N,X,dil){
  const T=X.length,cv=(x,k,d)=>{const[O,I,K]=N[k+'.w#'],w=N[k+'.w'],b=N[k+'.b'],h=K>>1,y=[];for(let t=0;t<T;t++){const r=new Float32Array(O);for(let o=0;o<O;o++){let s=b[o];for(let j=0;j<K;j++){const u=t+(j-h)*d;if(u<0||u>=T)continue;const z=x[u],a=(o*I)*K+j;for(let i=0;i<I;i++)s+=w[a+i*K]*z[i]}r[o]=s}y.push(r)}return y};
  const h=cv(X,'i',1);dil.forEach((d,l)=>{const c=cv(h,'c'+l,d);for(const r of c)for(let i=0;i<r.length;i++)r[i]=fGelu(r[i]);const z=cv(c,'p'+l,1);for(let t=0;t<T;t++)for(let i=0;i<h[t].length;i++)h[t][i]+=z[t][i]});
  return{h,m:cv(h,'m',1).map(r=>r[0])}}
// GRU 一步 + 混合分布的輸出(PyTorch 的算法);st 直接改
function fStep(N,x,st){
  const H=st.length,I=x.length,A=new Float32Array(3*H),B=new Float32Array(3*H);for(let o=0;o<3*H;o++){A[o]=fDot(N.ih,o,I,x,N.bi[o]);B[o]=fDot(N.hh,o,H,st,N.bh[o])}
  for(let j=0;j<H;j++){const r=fSig(A[j]+B[j]),u=fSig(A[H+j]+B[H+j]);st[j]=u*st[j]+(1-u)*Math.tanh(A[2*H+j]+r*B[2*H+j])}
  const K=N.ob.length/3,y=new Float64Array(3*K);for(let o=0;o<3*K;o++){let s=N.ob[o];for(let j=0;j<H;j++)s+=N.o[o*(H+I)+j]*st[j];for(let i=0;i<I;i++)s+=N.o[o*(H+I)+H+i]*x[i];y[o]=s}
  let mx=-1e9,w=0;for(let k=0;k<K;k++)mx=Math.max(mx,y[k]);for(let k=0;k<K;k++)w+=y[k]=Math.exp(y[k]-mx);for(let k=0;k<K;k++)y[k]/=w;return y}
// 每拍的力度(z,整首標準化):全部音平均、最高音、最低音;空的拍沿用前一拍
function fBeatVel(q,p,z,b0,nb){
  const S=Array.from({length:nb},()=>[0,0,-1,-1]);q.forEach((a,i)=>{const b=Math.min(Math.floor(a/12)-b0,nb-1),s=S[b];s[0]+=z[i];s[1]++;if(s[2]<0||p[i]>p[s[2]])s[2]=i;if(s[3]<0||p[i]<p[s[3]])s[3]=i});
  let l=[0,0,0];return S.map(s=>l=s[1]?[s[0]/s[1],z[s[2]],z[s[3]]]:l)}
const fStd=z=>{const n=z.length,m=z.reduce((a,b)=>a+b,0)/n,d=Math.sqrt(z.reduce((a,b)=>a+(b-m)**2,0)/n)+1e-6;return Array.from(z,x=>(x-m)/d)};
const fPick=(o,K,nets,u)=>{let k=0;const n=o.length;while(k<n-1&&u>=o[k][0])u-=o[k++][0];return k};
// 每首歌自己的亂數種子:只看音符之間的時間,同一份譜永遠一樣、移調也一樣
export function flowSongSeed(q){let s=q.length|0;for(let i=1;i<q.length;i++)s=(Math.imul(s,31)+Math.round(q[i])-Math.round(q[0]))|0;return s}
// 常態亂數一個
export function flowGauss(seed){const r=mulberry32(seed);return Math.sqrt(-2*Math.log(1-r()))*Math.cos(2*Math.PI*r())}
export function flowTempo(M,q,p,vel,bpm,bpb=4,S=16,blend=.8,tau=1,seed=1){
  q=Array.from(q,Math.round);const z=fStd(vel),{X:F,b0}=tempoFeatures(q,p,bpm,bpb),nb=F.length,len=bpb===3?3:2,s0=fMod(-b0,len),n=Math.max(1,Math.floor((nb-s0)/len)),V=fBeatVel(q,p,z,b0,nb),X=[],A=M.J.tempo,nets=M.tempo;
  const W=Array.from({length:n},()=>new Set()),at=t=>Math.min(Math.floor((Math.floor(t/12)-b0-s0)/len),n-1);
  for(let i=0;i<n;i++){const a=s0+len*i,b=Math.min(a+1,nb-1),x=[...F[a]];if(len===3){const h=fMod((a+b0)/3,2);x[21]=h?0:1;x[22]=0;x[23]=h?1:0;x[24]=0}X.push([...x,...F[b].slice(0,13),F[b][31],...V[a].map((v,j)=>(v+V[b][j])/2),1])}
  q.forEach((a,i)=>{const k=at(a);if(k>=0)W[k].add(fMod(a-(b0+s0)*12,12*len)*128+p[i])});
  const J=(a,b)=>{let c=0;for(const v of a)if(b.has(v))c++;return c/Math.max(1,a.size+b.size-c)},mj=new Int32Array(n).fill(-1),ms=new Float32Array(n);
  for(let i=4;i<n;i++){let bs=-1,bj=-1;for(let j=0;j<i-3;j++){let c=J(W[i],W[j]);if(c>.25){c+=(j>0?.5*J(W[i-1],W[j-1]):0)+(i+1<n?.5*J(W[i+1],W[j+1]):0);if(c>=bs){bs=c;bj=j}}}if(bj>=0&&W[i].size>3){mj[i]=bj;ms[i]=bs/2}}
  const E=nets.map(N=>fEncode(N,X,A.dil)),mean=new Float64Array(n);for(const e of E)e.m.forEach((v,t)=>{mean[t]+=v/nets.length*.03});
  const rnd=mulberry32(seed),nrm=()=>Math.sqrt(-2*Math.log(1-rnd()))*Math.cos(2*Math.PI*rnd()),t5=()=>{let c=0;for(let i=0;i<5;i++)c+=nrm()**2;return fClip(nrm()/Math.sqrt(c/5),-3.25,3.25)},Y=[];
  for(let r=0;r<S;r++){const y=new Float64Array(n),st=nets.map(N=>new Float32Array(N.bh.length/3));let sum=0;
    for(let t=0;t<n;t++){const H=[0,0,0,0,0,0,0,0],j=mj[t];for(let k=0;k<4;k++)if(t>k)H[k]=y[t-1-k]/.03;if(t)H[4]=sum/t/.03;if(j>=0){H[6]=y[j]/.03;H[5]=(y[j]-(j?y[j-1]:0))/.03}H.push(ms[t]);
      const o=[];let m=0;nets.forEach((N,a)=>{const v=fStep(N,[...E[a].h[t],...H],st[a]),K=v.length/3;for(let k=0;k<K;k++){const w=v[k]/nets.length,mu=H[0]+v[K+k];o.push([w,mu,fSoft(v[2*K+k]+(K>1?-1.2+1.8*k/(K-1):-1.2))+.03]);m+=w*mu}});
      const c=o[fPick(o,0,0,rnd())];y[t]=fClip((m+tau*(c[1]+c[2]*t5()-m))*.03,-.3,.3);sum+=y[t]}
    Y.push(y)}
  // 好幾種彈法裡,挑起伏最像「平均會怎麼彈」的那一種,再往平均靠一點
  const sm=(a,w)=>Array.from(a,(_,t)=>{let s=0;for(let i=t-w;i<=t+w;i++)s+=a[fClip(i,0,n-1)];return s/(2*w+1)}),loc=a=>{const x=sm(a,1),l=sm(x,8);return x.map((v,t)=>v-l[t])},cor=(a,b)=>{const u=fStd(a),v=fStd(b);return u.reduce((s,x,i)=>s+x*v[i],0)/n},lm=loc(mean),mm=fMed(mean);
  let best=Y[0],bc=-2;for(const y of Y){const c=cor(loc(y),lm);if(c>bc){bc=c;best=y}}const by=fMed(best);
  return{firstBeat:b0,start:b0+s0,len,nb,y:Array.from(best,(v,t)=>mean[t]-mm+blend*(v-by-(mean[t]-mm))),mean,raw:Y}}
// 每個起音(同時間的音算一個)的早晚(秒,正 = 晚)。grid 1 = 記憶裡也加上轉譜的 32ms 格子誤差(訓練時的樣子);0 = 不加,比較像真人
export function flowOnsets(M,q,p,vel,bpm,T,barLen=48,level=0,tau=1,seed=1,grid=0){
  q=Array.from(q,Math.round);const z=fStd(vel),n=q.length,st=[],per=60/bpm,A=M.J.onset,nets=M.onset;for(let i=0;i<n;i++)if(!i||q[i]!==q[i-1])st.push(i);const G=st.length,b0=T.firstBeat,u=st.map(i=>q[i]-b0*12);st.push(n);
  const g=u.map((_,k)=>{const a=st[k],e=st[k+1],P=p.slice(a,e);let ht=a;for(let i=a;i<e;i++)if(p[i]>p[ht])ht=i;return{top:Math.max(...P),bot:Math.min(...P),n:e-a,nl:P.filter(x=>x<60).length,vm:z.slice(a,e).reduce((s,x)=>s+x,0)/(e-a),vt:z[ht],set:new Set(P.map(x=>x%12+(x<60?12:0)))}});
  const nb=T.nb,cnt=new Array(nb).fill(0),bt=u.map(a=>Math.min(Math.floor(a/12),nb-1)),mp=new Map(u.map((a,k)=>[a,k])),prev=[],next=[];bt.forEach(b=>cnt[b]++);
  for(let k=0,l=-1;k<G;k++){prev.push(l>=0?Math.min(48,u[k]-u[l]):48);if(g[k].top>=60)l=k}for(let k=G-1,l=-1;k>=0;k--){next[k]=l>=0?Math.min(48,u[l]-u[k]):48;if(g[k].top>=60)l=k}
  const ip=k=>k>0?Math.min(48,u[k]-u[k-1]):48,ix=k=>k<G-1?Math.min(48,u[k+1]-u[k]):48,L=a=>Math.log2(1+a)/3,c24=x=>fClip(x,-24,24),rep=(k,d)=>{const j=mp.get(u[k]-d);if(j===undefined)return 0;let c=0;for(const x of g[k].set)if(g[j].set.has(x))c++;return c/Math.max(g[k].set.size,g[j].set.size)};
  const rl=new Array(G).fill(0),rr=new Array(G).fill(0),d=k=>u[k+1]-u[k];for(let k=2;k<G;k++)rl[k]=d(k-1)===d(k-2)?rl[k-1]+1:0;for(let k=G-3;k>=0;k--)rr[k]=d(k)===d(k+1)?rr[k+1]+1:0;
  const sec=per/12,X=[];
  for(let k=0;k<G;k++){const o=g[k],ab=u[k]+b0*12,s12=fMod(ab,12),b4=Math.floor(fMod(ab,barLen)/12),a=ip(k),e=ix(k),pt=k?g[k-1].top:o.top,nt=k<G-1?g[k+1].top:o.top;let k4=0;for(let b=Math.max(bt[k]-2,0);b<Math.min(bt[k]+3,nb);b++)k4+=cnt[b];
    const dv=k?o.vm-g[k-1].vm:0,f=[L(a),L(e),L(k?ip(k-1):48),L(k<G-1?ix(k+1):48),L(next[k]),L(prev[k]),Math.log2((e+1)/(a+1))/2,o.n/4-.7,o.nl/3-.4,(o.top-o.bot)/24-.7,o.top/12-6,o.bot/12-4,c24(o.top-pt)/12,c24(nt-o.top)/12,c24(o.bot-(k?g[k-1].bot:o.bot))/12,o.top>=60?1:0,k4/5/3-1,Math.log2(bpm/90),rep(k,barLen),rep(k,4*barLen),o.bot<48?1:0,o.nl>=2?1:0,k&&o.top===pt?1:0,Math.log2(Math.max(20,a*sec*1000)/250)/2,Math.log2(Math.max(20,e*sec*1000)/250)/2,Math.min(rl[k],16)/8,Math.min(rr[k],16)/8,u[G-1]-u[k]<96?1:0,Math.exp(-u[k]/48),...[0,2,3,4,6,8,9,10].map(v=>s12===v?1:0),...[0,1,2,3].map(v=>b4===v?1:0),[1,5,7,11].includes(s12)?1:0];
    X.push([...f,o.vm,o.vt,dv,(k<G-1?g[k+1].vm:0)-o.vm,1,level])}
  // level 給 [加多少, 每首差多少]:先從樂譜猜這首歌通常彈得多緊多鬆(A.habit:每個特徵的平均與標準差),再抽這首歌自己的鬆緊(同一首歌、同一份譜永遠一樣;移調不變)
  if(Array.isArray(level)){let v=A.habit.b;for(let i=0;i<42;i++){let m=0,w=0;for(const x of X)m+=x[i]/G;for(const x of X)w+=(x[i]-m)**2/G;v+=A.habit.w[i]*m+A.habit.w[42+i]*Math.sqrt(w)}
    level=fClip(v+level[0]+level[1]*flowGauss(flowSongSeed(q)),-1.2,.6);for(const x of X)x[x.length-1]=level}
  // 同一個位置、最像的前面那一小節:上次在這裡是早還是晚
  const bars=new Map();u.forEach((a,k)=>{const ab=a+b0*12,b=Math.floor(ab/barLen);if(!bars.has(b))bars.set(b,new Map());bars.get(b).set(fMod(ab,barLen),k)});const ks=[...bars.keys()].sort((a,b)=>a-b),m=new Int32Array(G).fill(-1),sim=new Float32Array(G);
  ks.forEach((b,j)=>{const A1=bars.get(b);let bs=0,bh=null;for(let h=0;h<j;h++){const B1=bars.get(ks[h]);let c=0,r=0;for(const[s,k]of A1)if(B1.has(s)){r++;if(g[B1.get(s)].top===g[k].top)c++}const w=A1.size+B1.size,v=c/Math.max(1,w-c)+.5*r/Math.max(1,w-r);if(v>=bs){bs=v;bh=B1}}if(bh&&bs>.3)for(const[s,k]of A1)if(bh.has(s)){m[k]=bh.get(s);sim[k]=bs/1.5}});
  const E=nets.map(N=>fEncode(N,X,A.dil)),rnd=mulberry32(seed+77),Q=1.6*grid,hs=new Float64Array(G),out=new Float64Array(G),sl=new Map(),h=nets.map(N=>new Float32Array(N.bh.length/3));let v=1.5;
  for(let t=0;t<G;t++){const H=new Array(10).fill(0),j=m[t],s=fMod(u[t]+b0*12,barLen),e=sl.get(s)||[0,0];sl.set(s,e);for(let k=0;k<4;k++)if(t>k)H[k]=hs[t-1-k];if(j>=0){H[4]=hs[j];if(j)H[5]=hs[j-1]}H[6]=sim[t];H[7]=e[0]/(e[1]+3);H[8]=Math.log1p(e[1])/3;H[9]=v-1.5;
    const o=[];let mu=0;nets.forEach((N,a)=>{const r=fStep(N,[...E[a].h[t],...H],h[a]),K=r.length/3;for(let k=0;k<K;k++){const w=r[k]/nets.length;o.push([w,r[K+k],fSoft(r[2*K+k]-1.2+2*k/(K-1))+.05]);mu+=w*r[K+k]}});
    const c=o[fPick(o,0,0,rnd())],U=.02+.96*rnd(),x=fClip(mu+tau*(c[1]+c[2]*Math.log(U/(1-U))-mu),-9,9);out[t]=x*.01;hs[t]=x+(Q>0?Q*(rnd()+rnd())*2-2*Q:0);e[0]+=hs[t];e[1]++;v+=.02*(Math.abs(hs[t])-v)}
  return{start:st.slice(0,G),dt:out,X,m,sim,level}}
export function loadFlow(J){return{J,tempo:loadTiming({nets:J.tempo.nets}).nets,onset:loadTiming({nets:J.onset.nets}).nets}}
