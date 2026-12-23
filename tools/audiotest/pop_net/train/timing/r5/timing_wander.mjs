// Plain-JS port of ref.py. node timing.mjs checks golden.json
const tGelu=x=>.5*x*(1+Math.tanh(Math.sqrt(2/Math.PI)*(x+.044715*x*x*x))),tSoft=x=>Math.log1p(Math.exp(-Math.abs(x)))+Math.max(x,0);
export function loadTiming(J){
  return{J,nets:J.nets.map(N=>{const W={};for(const k in N){const d=N[k];if(Array.isArray(d)){W[k]=Float32Array.from(d);continue}
    const s=atob(d.b64),n=s.length,R=d.shape[0],C=n/R,w=new Float32Array(n);for(let i=0;i<n;i++)w[i]=(s.charCodeAt(i)<<24>>24)*d.scale[i/C|0];W[k]=w;W[k+'#']=d.shape}return W})}}
export function tempoFeatures(q,p,bpm,bpb=4){
  const n=q.length,b0=Math.floor(q[0]/12),x=q.map(a=>a-b0*12),nb=Math.max(1,Math.ceil(x[n-1]/12+1e-9)),Z=v=>new Array(nb).fill(v||0),lg2=Math.log2;
  const bt=x.map(a=>Math.min(Math.floor(a/12),nb-1)),ng=Z(),nn=Z(),on=Z(),off=Z(),top=Z(-1),bot=Z(200),mean=Z(),lh=Z(),hasM=Z(),uu=[],um=[];
  const pc=Array.from({length:nb},()=>new Array(12).fill(0)),ch=Array.from({length:nb},()=>new Set());
  for(let i=0;i<n;){let j=i,mx=0;while(j<n&&x[j]===x[i]){const b=bt[j],P=p[j];nn[b]++;mean[b]+=P;if(P>top[b])top[b]=P;if(P<bot[b])bot[b]=P;if(P<60)lh[b]++;if(P>mx)mx=P;pc[b][P%12]++;ch[b].add(P%12+(P<60?12:0));j++}
    const b=bt[i];ng[b]++;if(x[i]%12<=1)on[b]=1;else off[b]=1;uu.push(x[i]/12);if(mx>=60){um.push(x[i]/12);hasM[b]=1}i=j}
  const has=nn.map(a=>a>0);for(let k=0;k<nb;k++)if(has[k])mean[k]/=nn[k];
  const f0=has.indexOf(true);for(const a of[top,bot,mean]){let l=a[f0];for(let k=0;k<nb;k++){if(has[k])l=a[k];a[k]=l}}
  const ga=Z(),gb=Z(),mi=Z(),ms=Z(),last=(A,v)=>{let l=0,h=A.length;while(l<h){const m=l+h>>1;if(A[m]<v)l=m+1;else h=m}return l-1};
  for(let k=0;k<nb;k++){let j=last(uu,k+1);if(j<0)ga[k]=gb[k]=4;else{ga[k]=Math.min((j+1<uu.length?uu[j+1]:k+5)-uu[j],4);gb[k]=Math.min(k+1-uu[j],4)}
    j=last(um,k+1);if(j<0)mi[k]=ms[k]=8;else{mi[k]=Math.min((j+1<um.length?um[j+1]:k+9)-um[j],8);ms[k]=Math.min(k+1-um[j],8)}}
  const avg=a=>a.reduce((s,v)=>s+v,0)/a.length,mt=avg(top),mb=avg(bot),mm=avg(mean),dl=ng.map(a=>lg2(1+a)),md=avg(dl),ts=top.map(a=>(a-mt)/12),dc=dl.map(a=>a-md);
  const nov=(a,k)=>{const l=Math.max(Math.min(k,8),1),r=Math.min(nb-k,8);let s=0,t=0;for(let i=k;i<Math.min(k+8,nb);i++)s+=a[i];for(let i=Math.max(k-8,0);i<k;i++)t+=a[i];return s/r-t/l};
  const pcc=k=>{const A=new Array(12).fill(0),B=new Array(12).fill(0);for(let i=Math.max(k-4,0);i<k;i++)for(let c=0;c<12;c++)A[c]+=pc[i][c];for(let i=k;i<Math.min(k+4,nb);i++)for(let c=0;c<12;c++)B[c]+=pc[i][c];
    const nA=Math.max(Math.hypot(...A),1),nB=Math.max(Math.hypot(...B),1);let s=0;for(let c=0;c<12;c++)s+=A[c]/nA*B[c]/nB;return 1-s};
  const rep=l=>{const o=Z();for(let k=l;k<nb;k++){let c=0;for(const v of ch[k])if(ch[k-l].has(v))c++;o[k]=c/Math.max(ch[k].size,ch[k-l].size,1)}return o.map((_,k)=>{let s=0;for(let i=k;i<Math.min(k+4,nb);i++)s+=o[i];return s/4})};
  const sm=(a,k)=>{let s=0;for(let i=k-4;i<=k+4;i++)s+=a[Math.max(0,Math.min(nb-1,i))];return s/9};
  const L=bpb>=3?bpb:2*bpb,rp=[rep(L),rep(2*L),rep(4*L),rep(8*L)],slot={4:[0,1,2,3],3:[0,1,3],2:[0,2]}[bpb],X=[];
  for(let k=0;k<nb;k++){const a=((k+b0)%bpb+bpb)%bpb,ph=slot?slot[a]:a%4;
    X.push([dl[k]/2,lg2(1+nn[k])/3,on[k],off[k],ts[k],(bot[k]-mb)/12,(mean[k]-mm)/12,hasM[k],lg2(1+lh[k])/2,ga[k]/2-.5,gb[k]-.5,lg2(1+mi[k])/2,lg2(1+ms[k])/2,pcc(k),nov(dl,k),nov(mean,k)/12,nov(top,k)/12,...rp.map(r=>r[k]),
      ph===0?1:0,ph===1?1:0,ph===2?1:0,ph===3?1:0,Math.exp(-(nb-1-k)/4),Math.exp(-(nb-1-k)/16),Math.exp(-k/4),Math.exp(-k/16),k/nb,lg2(bpm/90),k?Math.max(-2,Math.min(2,(top[k]-top[k-1])/12)):0,sm(dc,k),sm(ts,k)])}
  return{X,b0}}
export function tempoCurve(M,q,p,bpm,bpb=4,strength=1,lo=-.10,hi=.012,rise=.025,fall=.04,wander=0){
  const{X,b0}=tempoFeatures(q,p,bpm,bpb),nb=X.length,y0=new Float64Array(nb),sg=new Float64Array(nb);
  const conv=(x,w,sh,b,d)=>{const[O,I,K]=sh,h=K>>1,y=Array.from({length:nb},()=>new Float32Array(O));for(let t=0;t<nb;t++)for(let o=0;o<O;o++){let s=b[o];for(let j=0;j<K;j++){const u=t+(j-h)*d;if(u<0||u>=nb)continue;const r=x[u];for(let i=0;i<I;i++)s+=w[(o*I+i)*K+j]*r[i]}y[t][o]=s}return y};
  for(const N of M.nets){const cv=(x,k,d)=>conv(x,N[k+'.w'],N[k+'.w#'],N[k+'.b'],d),h=cv(X,'i',1);
    M.J.dilations.forEach((d,l)=>{const c=cv(h,'c'+l,d);for(const r of c)for(let i=0;i<r.length;i++)r[i]=tGelu(r[i]);const z=cv(c,'p'+l,1);for(let t=0;t<nb;t++)for(let i=0;i<h[t].length;i++)h[t][i]+=z[t][i]});
    const o=cv(h,'o',1);for(let t=0;t<nb;t++){y0[t]+=o[t][0]/M.nets.length;sg[t]+=(tSoft(o[t][2])+.006)/M.nets.length}}
  const y=new Float64Array(nb),w=[1,2,3,2,1];for(let t=0;t<nb;t++)for(let j=0;j<5;j++)y[t]+=w[j]/9*y0[Math.max(0,Math.min(nb-1,t+j-2))];
  const r=Array.from(nb>24?y.slice(0,nb-16):y).sort((a,b)=>a-b),h=r.length>>1,ref=r.length%2?r[h]:(r[h-1]+r[h])/2;
  const wd=wander>0?tempoWander(q,p,b0,nb,bpb):null;
  for(let t=0;t<nb;t++)y[t]=Math.max(lo,Math.min(hi,strength*(y[t]-ref)+(wd?wander*wd[t]:0)));
  for(let t=1;t<nb;t++)y[t]=Math.min(y[t],y[t-1]+rise);for(let t=nb-2;t>=0;t--)y[t]=Math.min(y[t],y[t+1]+fall);
  return{firstBeat:b0,logTempo:y,sigma:sg}}
// 樂譜看不出來的那部分快慢:每小節一個值,跟著前兩小節慢慢推移,同樣的小節再出現時靠向上次的快慢(係數 = Pop1K7 691 首真人,train/timing/r5/fit.py)
export function tempoWander(q,p,b0,nb,bpb,seed=5){
  let a=seed>>>0;const rnd=()=>{a=a+0x6D2B79F5>>>0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296},gs=()=>Math.max(-2,Math.min(2,Math.sqrt(-2*Math.log(1-rnd()))*Math.cos(2*Math.PI*rnd())));
  const f=Math.floor(b0/bpb),m=Math.floor((b0+nb-1)/bpb)-f+1,W=Array.from({length:m},()=>new Set()),L=bpb*12,r=[];
  for(let i=0;i<q.length;i++){const b=Math.min(m-1,Math.floor(q[i]/L)-f),s=((q[i]%L)+L)%L;W[b].add(Math.round(s)*128+p[i])}
  const J=(x,y)=>{let c=0;for(const v of x)if(y.has(v))c++;return c/Math.max(1,x.size+y.size-c)};
  for(let i=0;i<m;i++){let k=-1,z=-1;for(let j=0;j<i-3;j++){const s=J(W[i],W[j])+(i+1<m?.5*J(W[i+1],W[j+1]):0);if(s>=z){z=s;k=j}}
    const r1=i>0?r[i-1]:0,r2=i>1?r[i-2]:0;let v=.6*r1-.13*r2+.019*gs();if(k>=0&&W[i].size>5&&J(W[i],W[k])>.4)v+=.365*r[k]-.106*(k?r[k-1]:0)-.237*r1;r.push(v)}
  return Float64Array.from({length:nb},(_,t)=>{const x=Math.max(0,Math.min(m-1,(b0+t+.5)/bpb-f-.5)),i=Math.min(m-1,Math.floor(x)),n=Math.min(m-1,i+1);return r[i]+(r[n]-r[i])*(x-i)})}
export function handSplit(P){
  const n=P.length;let j=0,g=-1,s=0;for(let i=0;i<n;i++){s+=P[i];if(i<n-1&&P[i+1]-P[i]>g){g=P[i+1]-P[i];j=i}}
  if(n>1){const sp=P[n-1]-P[0];if(sp>12&&g>=5)return P.map((_,i)=>i>j?1:0);if(sp>14)return P[0]<60&&P[n-1]>=60?P.map(a=>a>=60?1:0):P.map((_,i)=>i>j?1:0)}
  return P.map(()=>s/n>=60?1:0)}
// ms offset per note; the highest note of each group stays at 0, positive = later. skip(startIndex) -> true leaves a group alone
export function asynchrony(M,q,p,v,bpm,mean=1,spread=1,cap=25,seed=1,rng,skip,at){
  const mem=new Map(),KEEP=.9;
  const N=M.nets[0],n=q.length,out=new Float64Array(n),st=[],U=[];for(let i=0;i<n;i++)if(!i||q[i]!==q[i-1]){st.push(i);U.push(q[i])}
  const G=st.length;st.push(n);const P=U.map((_,g)=>Array.from(p.slice(st[g],st[g+1]))),HH=P.map(handSplit),prv=[],nxt=[],has=(g,h)=>HH[g].includes(h);
  for(let g=0,l=[-1,-1];g<G;g++){prv.push([...l]);for(const h of[0,1])if(has(g,h))l[h]=g}for(let g=G-1,l=[-1,-1];g>=0;g--){nxt[g]=[...l];for(const h of[0,1])if(has(g,h))l[h]=g}
  const T=d=>Math.log2(1+Math.min(Math.max(d,0),48)/3),D=(a,b)=>a>=0&&b>=0&&a<G?T(U[a]-U[b]):T(48),cen=(g,h)=>{let s=0,c=0;P[g].forEach((a,i)=>{if(HH[g][i]===h){s+=a;c++}});return s/c},cl=(x,a,b)=>Math.max(a,Math.min(b,x));
  const lin=(k,x)=>{const w=N[k+'.w'],b=N[k+'.b'],I=x.length;return Array.from(b,(s,o)=>{for(let i=0;i<I;i++)s+=w[o*I+i]*x[i];return s})},R=()=>Math.sqrt(-2*Math.log(1-rng()))*Math.cos(2*Math.PI*rng()),ar=[0,0],RH=Math.sqrt(1-.85*.85);
  for(let g=0;g<G;g++){const a=st[g],c=st[g+1]-a;if(c<2)continue;const pp=P[g],h=HH[g],V=pp.map((_,i)=>v[a+i]),mx=Math.max(...V),mv=V.reduce((s,x)=>s+x,0)/c,prev=g>0&&U[g]-U[g-1]<=6?P[g-1]:[],ph=(((U[g]%12)+12)%12)/12*2*Math.PI,E=[];
    for(let j=0;j<c;j++){const x=h[j],S=pp.filter((_,i)=>h[i]===x),o=V.filter((_,i)=>h[i]!==x),pj=pp[j],gp=prv[g][x];let r=0;for(const s of S)if(s<pj)r++;
      E.push(lin('a',[V[j]/64-1,(V[j]-mx)/20,(V[j]-V[c-1])/20,(V[j]-mv)/20,(pj-60)/24,(pp[c-1]-pj)/24,(pj-pp[0])/24,j===c-1?1:0,j===0?1:0,Math.min(c,10)/5-.6,(pp[c-1]-pp[0])/36,j<c-1?Math.min(pp[j+1]-pj,24)/12:0,j?Math.min(pj-pp[j-1],24)/12:0,x,x===h[c-1]?1:0,S.length/3-.7,(S[S.length-1]-S[0])/12,pj===S[S.length-1]?1:0,pj===S[0]?1:0,r/Math.max(1,S.length-1),
        D(g,g-1),D(g+1,g),D(g,gp),D(nxt[g][x],g),prev.includes(pj)?1:0,gp>=0?cl((cen(g,x)-cen(gp,x))/12,-2,2):0,Math.sin(ph),Math.cos(ph),U[g]%48===0?1:0,U[g]%12!==0?1:0,Math.log2(bpm/90),o.length?(V[j]-o.reduce((s,q)=>s+q,0)/o.length)/20:0]).map(tGelu))}
    const m=E[0].map((_,k)=>E.reduce((s,e)=>s+e[k],0)/c),O=E.map(e=>lin('c',lin('b',[...e,...m]).map(tGelu))),hs=tSoft(O.reduce((s,o)=>s+o[2],0)/c)*32;
    for(const k of[0,1])ar[k]=.85*ar[k]+RH*R();const zh=[0,1].map(k=>.5*ar[k]+Math.sqrt(.75)*R()),zn=O.map(()=>cl(R(),-2,2)),key=(at?at(a):U[g]%48)+':'+pp.join(),old=mem.get(key);
    if(old){const s=Math.sqrt(1-KEEP*KEEP);zh.forEach((_,k)=>{zh[k]=KEEP*old[0][k]+s*zh[k]});zn.forEach((_,k)=>{zn[k]=KEEP*old[1][k]+s*zn[k]})}mem.set(key,[zh,zn]);   // 同一個和弦在小節同一個位置再出現:先後照上次的習慣(Pop1K7 扣掉 32ms 量化誤差,約八成會重複)
    const y=O.map((o,j)=>mean*o[0]*32+spread*((tSoft(o[1])+.02)*32*zn[j]+hs*zh[h[j]])),ref=y[c-1],lim=Math.min(cap,g+1<G?.25*(U[g+1]-U[g])*5000/bpm:1e9);
    if(!skip||!skip(a))for(let j=0;j<c;j++)out[a+j]=cl(y[j]-ref,-lim,lim)}
  return out}
