// Plain-JS port of features.py + ref.py (single thread, no dependencies). node velmodel.mjs -> checks golden.json and times a 3000-note song
export function songFeatures(q,p,bpm,bars){
  const lg=x=>Math.log(1+x),clip=(x,a,b)=>x<a?a:x>b?b:x,n=q.length,spu=5/bpm,os=[],oe=[];
  for(let i=0;i<n;){let j=i+1;while(j<n&&q[j]===q[i])j++;os.push(i);oe.push(j);i=j}
  const m=os.length,oq=os.map(a=>q[a]),top=oe.map(b=>p[b-1]),bot=os.map(a=>p[a]),nb=bars.length,ob=[];
  for(let o=0,k=0;o<m;o++){while(k<nb-1&&oq[o]>=bars[k+1][0])k++;ob.push(k)}
  let sp=0,st=0,sb=0;for(const x of p)sp+=x;for(let o=0;o<m;o++){st+=top[o];sb+=bot[o]}
  const mp=sp/n,mt=st/m,mb=sb/m,Z=()=>new Array(nb).fill(0),bn=Z(),bo=Z(),bs=Z(),bt=Z(),bb=Z(),lo=Z(),sets=[],rh=[];
  for(let b=0;b<nb;b++){sets.push(new Set());rh.push(new Set())}
  for(let o=0;o<m;o++){const b=ob[o],r=oq[o]-bars[b][0];bo[b]++;bt[b]+=top[o];bb[b]+=bot[o];rh[b].add(r);for(let i=os[o];i<oe[o];i++){bn[b]++;bs[b]+=p[i];sets[b].add(r*128+p[i]);if(p[i]<48)lo[b]++}}
  const jac=(A,B)=>{if(!A.size||!B.size)return 0;let c=0;for(const x of A)if(B.has(x))c++;return c/(A.size+B.size-c)};
  const V=[],s=[0,0,0,0],s2=[0,0,0,0];let ne=0;
  for(let b=0;b<nb;b++){if(!bn[b]){V.push(null);continue}const w=[lg(bn[b]*48/bars[b][1]),bt[b]/bo[b],bb[b]/bo[b],bs[b]/bn[b]];V.push(w);ne++;for(let j=0;j<4;j++){s[j]+=w[j];s2[j]+=w[j]*w[j]}}
  const mu=s.map(x=>x/ne),fl=[.15,2,2,2],sd=mu.map((u,j)=>Math.max(fl[j],Math.sqrt(Math.max(0,s2[j]/ne-u*u)))),sim=(D,a,b)=>a>=0&&a<nb&&b>=0&&b<nb?jac(D[a],D[b]):0,A=[];
  for(let b=0;b<nb;b++){
    const L=bars[b][1],e=!bn[b],me=V[b],pv=b>0?V[b-1]:null,nx=b<nb-1?V[b+1]:null,z=e?[0,0,0,0]:me.map((x,j)=>(x-mu[j])/sd[j]),d=(X,Y,j)=>X&&Y?(X[j]-Y[j])/sd[j]:0;
    let best=0,cnt=0;for(let a=0;a<b;a++){const x=jac(sets[a],sets[b]);if(x>best)best=x;if(x>=.4)cnt++}
    A.push([e?1:0,lg(bn[b]*48/L),lg(bo[b]*48/L),e?0:bn[b]/bo[b],e?0:(bs[b]/bn[b]-60)/12,e?0:(bt[b]/bo[b]-60)/12,e?0:(bb[b]/bo[b]-60)/12,...z,b/Math.max(1,nb-1),Math.min(b,16)/16,Math.min(nb-1-b,16)/16,
      sim(sets,b,b-1),sim(sets,b,b-2),sim(sets,b,b-4),sim(sets,b,b-8),best,lg(cnt),sim(sets,b,b+4),sim(rh,b,b-1),sim(rh,b,b-2),sim(rh,b,b-4),sim(rh,b,b-8),d(me,pv,0),d(me,pv,1),d(nx,me,0),d(nx,me,1),Math.log(bpm/80),Math.log(nb/80),Math.log(L*spu/2.5),e?0:lo[b]/bn[b]])}
  const O=[];let lp=0,rp=0,lb=0,rb=0;
  for(let o=0;o<m;o++){
    const t=oq[o],b=ob[o],[S,L,B]=bars[b],r=t-S,ph=(r%B)/B,f=[0,0,0,0,0];
    f[r===0?0:r%B===0?((r*2===L||(B===12&&r===24&&L>36))?1:2):((B!==18&&(r*2)%B===0)||(B===18&&r%6===0))?3:4]=1;
    const ip=o>0?t-oq[o-1]:48,ix=o<m-1?oq[o+1]-t:48,c=oe[o]-os[o],T=top[o],W=bot[o];
    while(oq[lp]<t-12)lp++;while(rp<m&&oq[rp]<=t+12)rp++;while(oq[lb]<t-48)lb++;while(rb<m&&oq[rb]<=t+48)rb++;
    let sT=0,mx=0,rep=0,s1=0;for(let j=lb;j<rb;j++){sT+=top[j];if(top[j]>mx)mx=top[j]}
    if(o>0)for(let i=os[o];i<oe[o];i++)for(let j=os[o-1];j<oe[o-1];j++)if(p[i]===p[j])rep++;
    if(b>0)for(let i=os[o];i<oe[o];i++)if(sets[b-1].has(r*128+p[i]))s1++;
    const wb=2*Math.PI*ph,wl=2*Math.PI*r/L,c2=x=>clip(x,-24,24)/12;
    O.push([...f,r/L,Math.sin(wb),Math.cos(wb),Math.sin(wl),Math.cos(wl),B===18?1:0,L/48,lg(Math.min(ip,96)/3),lg(Math.min(ix,96)/3),Math.log(clip(ip*spu,.03,4)),Math.log(clip(ix*spu,.03,4)),
      lg(c),(T-60)/12,(W-60)/12,(T-W)/12,(T-mt)/12,(W-mb)/12,o>0?c2(T-top[o-1]):0,o<m-1?c2(top[o+1]-T):0,o>0?c2(W-bot[o-1]):0,o<m-1?c2(bot[o+1]-W):0,(T-sT/(rb-lb))/12,lg(o-lp),lg(rp-o-1),lg((oe[rb-1]-os[lb])/8),rep/c,s1/c,T===mx?1:0])}
  const N=new Array(n),H=48,cap=x=>lg(Math.min(x,H)/3);let l=0,h=0;
  for(let o=0;o<m;o++){
    const t=oq[o],a=os[o],z=oe[o],c=z-a;while(oq[l]<t-12)l++;while(h<m&&oq[h]<=t+12)h++;
    const na=os[l],nz=oe[h-1];let mx=0,mn=200;for(let i=na;i<nz;i++){if(p[i]>mx)mx=p[i];if(p[i]<mn)mn=p[i]}
    for(let i=a;i<z;i++){
      const P=p[i];let below=0,sa=H,sn=H,uh=H,sh=H,ul=H,sl=H;for(let j=na;j<nz;j++)if(p[j]<P)below++;
      for(let j=o-1;j>=0&&t-oq[j]<H;j--){const dt=t-oq[j];if(sh===H&&top[j]>P)sh=dt;if(sl===H&&bot[j]<P)sl=dt;if(sa===H)for(let k=os[j];k<oe[j];k++)if(p[k]===P)sa=dt;if(sh<H&&sl<H&&sa<H)break}
      for(let j=o+1;j<m&&oq[j]-t<H;j++){const dt=oq[j]-t;if(uh===H&&top[j]>P)uh=dt;if(ul===H&&bot[j]<P)ul=dt;if(sn===H)for(let k=os[j];k<oe[j];k++)if(p[k]===P)sn=dt;if(uh<H&&ul<H&&sn<H)break}
      let v0=0,v1=0,g=99,ou=0,od=0;if(o>0)for(let k=os[o-1];k<oe[o-1];k++)if(Math.abs(P-p[k])<g){g=Math.abs(P-p[k]);v0=P-p[k]}
      g=99;if(o<m-1)for(let k=os[o+1];k<oe[o+1];k++)if(Math.abs(P-p[k])<g){g=Math.abs(P-p[k]);v1=p[k]-P}
      for(let k=a;k<z;k++){if(p[k]===P+12)ou=1;if(p[k]===P-12)od=1}
      N[i]=[(P-60)/12,(P-mp)/12,i===z-1?1:0,i===a?1:0,c===1?1:0,Math.min(z-1-i,4)/4,Math.min(i-a,4)/4,(top[o]-P)/12,(P-bot[o])/12,i<z-1?clip(p[i+1]-P,0,24)/12:0,i>a?clip(P-p[i-1],0,24)/12:0,ou,od,
        cap(sa),cap(sn),cap(uh),cap(sh),cap(ul),cap(sl),(mx-P)/12,(P-mn)/12,below/Math.max(1,nz-na-1),clip(v0,-12,12)/12,clip(v1,-12,12)/12,(i-a+.5)/c]}}
  return{N,O,A,os,oe,ob}}
export function loadModel(J,b64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0))){
  const q=new Int8Array(b64(J.int8).buffer),fb=b64(J.float32),f=new Float32Array(fb.buffer,fb.byteOffset,fb.byteLength/4),W={};
  for(const t of J.tensors){const n=t.shape.reduce((a,b)=>a*b,1);if(t.dtype==='int8'){const w=new Float32Array(n),R=t.shape[0],C=n/R;for(let r=0;r<R;r++)for(let c=0;c<C;c++)w[r*C+c]=q[t.offset+r*C+c]*f[t.scale+r];W[t.name]=w}else W[t.name]=f.slice(t.offset,t.offset+n)}
  return{J,W,dec:J.dec?loadModel(J.dec,b64):null}}
export function forward(M,F){
  const{W,J}=M,m=F.os.length,nb=F.A.length,n=F.N.length;let macs=0;
  const norm=(X,k)=>{const D=X[0].length,o=new Float32Array(X.length*D),a=W[k+'m'],s=W[k+'s'];X.forEach((r,i)=>{for(let j=0;j<D;j++)o[i*D+j]=Math.max(-5,Math.min(5,(r[j]-a[j])/s[j]))});return o};
  // y += W x + b over T rows
  const mv=(w,I,O,x,xo,y,yo)=>{for(let r=0;r<O;r++){let s=0;const k=r*I;for(let j=0;j<I;j++)s+=w[k+j]*x[xo+j];y[yo+r]+=s}macs+=I*O};
  const lin=(nm,x,I,T,relu)=>{const w=W[nm+'.weight'],b=W[nm+'.bias'],O=b.length,y=new Float32Array(T*O);for(let t=0;t<T;t++){mv(w,I,O,x,t*I,y,t*O);for(let r=0;r<O;r++){y[t*O+r]+=b[r];if(relu&&y[t*O+r]<0)y[t*O+r]=0}}return y};
  const cat=(T,...a)=>{const D=a.reduce((s,[,d])=>s+d,0),o=new Float32Array(T*D);for(let t=0;t<T;t++){let k=t*D;for(const[x,d,ix]of a){const u=(ix?ix[t]:t)*d;for(let j=0;j<d;j++)o[k++]=x[u+j]}}return o};
  const split={};for(const nm of['g1','g2','gb'])J.dilations[nm].forEach((d,k)=>{const w=W[`${nm}.c.${k}.weight`],H=Math.sqrt(w.length/3),p=[0,1,2].map(()=>new Float32Array(H*H));for(let r=0;r<H;r++)for(let c=0;c<H;c++)for(let i=0;i<3;i++)p[i][r*H+c]=w[(r*H+c)*3+i];split[nm+k]=p});
  const tcn=(nm,x,I,T)=>{x=lin(nm+'.inp',x,I,T);const H=x.length/T;J.dilations[nm].forEach((d,k)=>{const c=new Float32Array(T*H),b=W[`${nm}.c.${k}.bias`],w=split[nm+k];
    for(let t=0;t<T;t++){if(t>=d)mv(w[0],H,H,x,(t-d)*H,c,t*H);mv(w[1],H,H,x,t*H,c,t*H);if(t+d<T)mv(w[2],H,H,x,(t+d)*H,c,t*H);for(let r=0;r<H;r++)c[t*H+r]=Math.max(0,c[t*H+r]+b[r])}
    const y=lin(`${nm}.m.${k}`,c,H,T);for(let i=0;i<x.length;i++)x[i]+=y[i]});return x};
  const no=new Int32Array(n);for(let o=0;o<m;o++)for(let i=F.os[o];i<F.oe[o];i++)no[i]=o;
  const fn=F.N[0].length,fo=F.O[0].length,oz=norm(F.O,'o'),e=lin('n2',lin('n1',cat(n,[norm(F.N,'n'),fn],[oz,fo,no]),fn+fo,n,1),W['n1.bias'].length,n,1),E=e.length/n,mean=new Float32Array(m*E),mx=new Float32Array(m*E);
  for(let o=0;o<m;o++){for(let i=F.os[o];i<F.oe[o];i++){for(let j=0;j<E;j++){const v=e[i*E+j];mean[o*E+j]+=v;if(v>mx[o*E+j])mx[o*E+j]=v}}for(let j=0;j<E;j++)mean[o*E+j]/=F.oe[o]-F.os[o]}   // e >= 0
  const x=lin('o1',cat(m,[mean,E],[mx,E],[oz,fo]),2*E+fo,m,1),h1=tcn('g1',x,x.length/m,m),H=h1.length/m,yb=new Float32Array(nb*H),c=new Int32Array(nb);
  for(let o=0;o<m;o++){c[F.ob[o]]++;for(let j=0;j<H;j++)yb[F.ob[o]*H+j]+=h1[o*H+j]}for(let b=0;b<nb;b++)if(c[b])for(let j=0;j<H;j++)yb[b*H+j]/=c[b];
  const fb=F.A[0].length;let y=lin('b1',cat(nb,[yb,H],[norm(F.A,'b'),fb]),H+fb,nb,1);y=tcn('gb',y,y.length/nb,nb);
  const[hd,K,R]=J.att,Q=lin('att.q',y,H,nb),Kk=lin('att.kk',y,H,nb),V=lin('att.v',y,H,nb),rel=W['att.rel'],out=new Float32Array(nb*hd*K),a=new Float64Array(nb);
  for(let h=0;h<hd;h++)for(let i=0;i<nb;i++){let mm=-1e9,s=0;for(let j=0;j<nb;j++){let v=0;for(let k=0;k<K;k++)v+=Q[(i*hd+h)*K+k]*Kk[(j*hd+h)*K+k];a[j]=v/Math.sqrt(K)+rel[h*(2*R+1)+Math.max(-R,Math.min(R,j-i))+R];if(a[j]>mm)mm=a[j]}
    for(let j=0;j<nb;j++){a[j]=Math.exp(a[j]-mm);s+=a[j]}for(let j=0;j<nb;j++)for(let k=0;k<K;k++)out[(i*hd+h)*K+k]+=a[j]/s*V[(j*hd+h)*K+k];macs+=2*nb*K}
  const ao=lin('att.o',out,hd*K,nb);for(let i=0;i<y.length;i++)y[i]+=ao[i];
  const g=lin('o2',cat(m,[h1,H],[y,H,F.ob]),2*H,m,1),h2=tcn('g2',g,g.length/m,m),w=lin('h1',cat(n,[e,E],[h2,H,no],[h1,H,no]),E+2*H,n,1),w3=lin('h3',w,w.length/n,n,1),r=lin('h2',w3,w3.length/n,n),mu=new Float64Array(n),ls=new Float64Array(n);
  for(let i=0;i<n;i++){mu[i]=r[2*i];ls[i]=Math.max(-3,Math.min(2,r[2*i+1]))}return{mu,ls,no,macs,hid:w,HD:w.length/n}}
export function mulberry32(a){return()=>{a=(a+0x6D2B79F5)|0;let t=Math.imul(a^(a>>>15),a|1);t^=t+Math.imul(t^(t>>>7),t|61);return((t^(t>>>14))>>>0)/4294967296}}
function scales(no,ob,nb,z){
  const n=z.length,c=new Float64Array(nb),bm=new Float64Array(nb),f=[];for(let i=0;i<n;i++){const b=ob[no[i]];c[b]++;bm[b]+=z[i]}for(let b=0;b<nb;b++)if(c[b]){bm[b]/=c[b];f.push(b)}
  for(let b=0;b<nb;b++)if(!c[b]){let l=-1,r=-1;for(const j of f){if(j<b)l=j;else if(r<0)r=j}bm[b]=l<0?bm[r]:r<0?bm[l]:bm[l]+(bm[r]-bm[l])*(b-l)/(r-l)}
  const ct=bm.map((_,b)=>{const a=Math.max(0,b-2),e=Math.min(nb,b+3);let s=0;for(let k=a;k<e;k++)s+=bm[k];return s/(e-a)});return{bm,ct}}
// 起伏的取樣器(第三輪):看得到「前面每個音實際彈得比預期大聲多少」的 GRU,輸出下一個音的分布(幾個常態分布混合)。
// 照彈的順序走:一個起音接一個起音,和弦裡從最高音往下。x = 32 項記憶(見 train/vel/r3/gen3.py),H = 力度網路最後一層
function makeDecoder(D,HD){
  const{W}=D,K=D.J.K,h=D.J.h,NX=W.xm.length,hh=W['ph.bias'].length,A=!!W['f.bias'],hd=A?W.a.length:0,NI=NX+hh+2*hd,f=new Float64Array(NI),e=new Float64Array(h),st=new Float64Array(h),nh=new Float64Array(h),o1=new Float64Array(h),o=new Float64Array(3*K),sg=x=>1/(1+Math.exp(-x));
  const dot=(w,r,n,x)=>{let s=0;const k=r*n;for(let j=0;j<n;j++)s+=w[k+j]*x[j];return s},nz=new Float64Array(HD),cat=new Float64Array(2*h),Wi=W['g.weight_ih_l0'],Wh=W['g.weight_hh_l0'],bi=W['g.bias_ih_l0'],bh=W['g.bias_hh_l0'];
  // 第十七輪:① 每首歌一組固定的隨機習慣 z(整首不變)② 記憶:找前面類似的音(同一個鍵、同一位置、同一個音名、剛剛的同角色),照學到的相似度加權,看當時彈得比預期大聲還是小聲
  let zi=null,zo=null;const d=A?W['f.bias'].length/hd:0,GR=[[12,(p,c,r)=>p],[12,(p,c,r)=>1e3+c*8+r],[8,(p,c,r)=>1e6+c*128+p],[8,(p,c,r)=>1e8+p%12*8+r],[8,(p,c,r)=>1e9+r]],by=new Map(),ex=A?[W.t,W.c].map(w=>Array.from(w,Math.exp)):null;
  const recall=(P,c,r,t,f)=>{   // f 前段已放好 ph 的輸出;回傳時把 2×hd 個記憶值接在後面
    const inp=new Float64Array(hh+3),k=new Float64Array(hd*d),I=new Set();for(let j=0;j<hh;j++)inp[j]=f[NX+j];inp[hh]=(P-60)/12;inp[hh+1]=Math.sin(c/6*Math.PI);inp[hh+2]=Math.cos(c/6*Math.PI);
    for(let j=0;j<hd*d;j++)k[j]=dot(W['f.weight'],j,hh+3,inp)+W['f.bias'][j];
    for(const[m,g]of GR){const l=by.get(g(P,c,r));if(l)for(let j=Math.max(0,l.length-m);j<l.length;j++)I.add(l[j])}
    const su=new Float64Array(hd),sw=new Float64Array(hd);
    for(const e of I){const lt=Math.log1p(Math.max(0,t-e.t)/12),b=[P===e.P,(P-e.P)%12===0,c===e.c,r===e.r];for(let q=0;q<hd;q++){let l=W.a[q]-ex[0][q]*lt;for(let j=0;j<d;j++){const v=k[q*d+j]-e.k[q*d+j];l-=v*v}for(let j=0;j<4;j++)if(!b[j])l-=W.b[q*4+j];const w=Math.exp(Math.min(10,l));sw[q]+=w;su[q]+=w*e.u}}
    for(let q=0;q<hd;q++){f[NX+hh+q]=su[q]/(sw[q]+ex[1][q]);f[NX+hh+hd+q]=sw[q]/(sw[q]+ex[1][q])}
    const e={P,c,r,t,k,u:0};for(const[,g]of GR){const y=g(P,c,r);let l=by.get(y);if(!l)by.set(y,l=[]);l.push(e)}return e};
  const NC=W['oc.bias']?W['oc.bias'].length:0,cw=NC?Array.from(W.cw,v=>Math.exp(Math.max(-4,Math.min(0,v)))):null;
  return(x,H,at,tau,rnd,P,c,r0,t,cp,sd)=>{   // cp:前面可以「照彈一次」的音的音量(換算成這個音的單位),sd:這個音的單位
    if(A&&!zi){const n=W['zi.weight'].length/h,z=Array.from({length:n},()=>Math.sqrt(-2*Math.log(1-rnd()))*Math.cos(2*Math.PI*rnd()));zi=new Float64Array(h);zo=new Float64Array(h);for(let r=0;r<h;r++){zi[r]=dot(W['zi.weight'],r,n,z);zo[r]=dot(W['zo.weight'],r,n,z)}}
    for(let j=0;j<NX;j++)f[j]=Math.max(-6,Math.min(6,(x[j]-W.xm[j])/W.xs[j]));
    for(let j=0;j<HD;j++)nz[j]=(H[at+j]-W.hm[j])/W.hs[j];
    for(let r=0;r<hh;r++)f[NX+r]=Math.tanh(dot(W['ph.weight'],r,HD,nz)+W['ph.bias'][r]);
    const me=A?recall(P,c,r0,t,f):null;
    for(let r=0;r<h;r++)e[r]=Math.tanh(dot(W['inp.weight'],r,NI,f)+W['inp.bias'][r]+(A?zi[r]:0));
    for(let r=0;r<h;r++){const R=sg(dot(Wi,r,h,e)+bi[r]+dot(Wh,r,h,st)+bh[r]),Z=sg(dot(Wi,h+r,h,e)+bi[h+r]+dot(Wh,h+r,h,st)+bh[h+r]);nh[r]=(1-Z)*Math.tanh(dot(Wi,2*h+r,h,e)+bi[2*h+r]+R*(dot(Wh,2*h+r,h,st)+bh[2*h+r]))+Z*st[r]}
    st.set(nh);cat.set(e);cat.set(st,h);
    for(let r=0;r<h;r++)o1[r]=Math.max(0,dot(W['o1.weight'],r,2*h,cat)+W['o1.bias'][r]+(A?zo[r]:0));
    for(let r=0;r<3*K;r++)o[r]=dot(W['o2.weight'],r,h,o1)+W['o2.bias'][r];
    // 第十八輪:分布裡多幾個很窄的峰 = 「跟之前那個音彈得一樣大聲」(同一個鍵、上一小節同位置、和弦裡上面那個音…),機率由網路決定
    const lw=[],me_=[],sg_=[];for(let k=0;k<K;k++){lw.push(o[k]);me_.push(o[K+k]);sg_.push(Math.exp(Math.max(-3.5,Math.min(1.5,o[2*K+k]))))}
    for(let k=0;k<NC;k++)if(cp[k]===cp[k]){lw.push(dot(W['oc.weight'],k,h,o1)+W['oc.bias'][k]);me_.push(cp[k]);sg_.push(cw[k]/sd)}
    const N=lw.length,mx=Math.max(...lw),w=[];let s=0,m=0;for(let k=0;k<N;k++)s+=w[k]=Math.exp(lw[k]-mx);for(let k=0;k<N;k++){w[k]/=s;m+=w[k]*me_[k]}
    let u=rnd(),k=0;while(k<N-1&&u>=w[k])u-=w[k++];
    const g=Math.sqrt(-2*Math.log(1-rnd()))*Math.cos(2*Math.PI*rnd());
    const u1=Math.max(-3.5,Math.min(3.5,m+tau*(me_[k]-m+sg_[k]*Math.max(-2.5,Math.min(2.5,g)))));if(me)me.u=u1;return u1}}
export function perform(M,q,p,bpm,bars,tau,seed,F){
  F=F||songFeatures(q,p,bpm,bars);const{os,oe,ob}=F,{mu,ls,no,macs,hid,HD}=forward(M,F),n=q.length,nb=bars.length,rnd=mulberry32(seed),[gc,gb]=M.J.gain,u=new Float64Array(n),e=new Float64Array(n);
  // 取樣的起伏「記得前面怎麼彈」:同一個音型再出現時,真人的彈法幾乎一樣(Pop1K7 同一小節重複:偏差相關 0.73),所以看得到前面小節同位置同一個音的偏差、同位置同角色的平均偏差、同角色 1/4、1/2、1、2 小節前的偏差
  if(tau>0){const mem=new Map(),hist=new Map(),pr=new Map(),lag=new Map(),rm=[0,1,2,3].map(()=>[0,0]),J=new Map(),E=[[0,0,24],[0,0,96],[0,0,384]],step=makeDecoder(M.dec,HD),x=new Float64Array(M.dec.W.xm.length),pit=new Map(),pcm=new Map(),pos=new Int32Array(n),role=new Int8Array(n),sets=Array.from({length:nb},()=>new Set());
    for(let o=0;o<os.length;o++)for(let i=os[o];i<oe[o];i++){pos[i]=q[i]-bars[ob[o]][0];role[i]=i===oe[o]-1&&p[i]>=60?0:i===os[o]&&p[i]<60?1:p[i]>=60?2:3;sets[ob[o]].add(pos[i]*128+p[i])}
    let lT=0,lR=0,lB=0,tl=q[0],cb=ob[0],b0=0;const cK=new Map(),cP=new Map(),cL=new Map(),cR=new Map(),cp=new Float64Array(5),cpy=M.dec.W['oc.bias'];const add=(e,v)=>{e[0]+=v;e[1]++},get=(m,k)=>{let y=m.get(k);if(!y)m.set(k,y=[0,0]);return y};
    for(let o=0;o<os.length;o++){const a=os[o],z=oe[o],t=q[a],dt=t-tl,c=z-a,b=ob[o],L=bars[b][1];tl=t;let sm=0,up=0;
      if(b!==cb){let m=0;if(a-b0>2){for(let i=b0;i<a;i++)m+=u[i];m/=a-b0}   // 彈完的小節放進記憶(跟那一小節平均的差)
        for(let i=b0;i<a;i++){const v=u[i]-m,k=pos[i]*128+p[i];if(!hist.has(k))hist.set(k,[]);hist.get(k).push([cb,v]);add(get(pr,pos[i]*4+role[i]),v);add(rm[role[i]],v)}cb=b;b0=a}
      for(const k of E){const d=Math.exp(-dt/k[2]);k[0]*=d;k[1]*=d}
      for(let j=0;j<c;j++){const i=z-1-j,mm=mem.get(p[i]),h=hist.get(pos[i]*128+p[i]),dm=mm?Math.exp(-(t-mm[0])/48):0,y=pr.get(pos[i]*4+role[i])||[0,0],w=rm[role[i]];let bj=0,bv=0,sw=0,sv=0;
        if(h)for(const[B,v]of h.slice(-24)){const k=B*nb+b;let s=J.get(k);if(s===undefined){let g=0;for(const e of sets[B])if(sets[b].has(e))g++;J.set(k,s=g/(sets[B].size+sets[b].size-g))}if(s>=bj){bj=s;bv=v}const g=s*s+.02;sw+=g;sv+=g*v}
        [E[0][0]/(E[0][1]+1),E[1][0]/(E[1][1]+2),E[2][0]/(E[2][1]+4),lT,lR,lB,up,j?sm/j:0,j===0?1:0,j===c-1&&c>1?1:0,mm?mm[1]*dm:0,dm,mu[i],ls[i],bv*bj,bj,sv/(sw+.05),sw/(sw+.05),bv*bj**4,bj**4,y[0]/(y[1]+3),y[1]/(y[1]+3),w[0]/(w[1]+20),role[i]===0?1:0].forEach((v,k)=>{x[k]=v});
        [L>>2,L>>1,L,2*L].forEach((d,k)=>{const g=lag.get((t-d)*4+role[i]);x[24+2*k]=g?g[0]/g[1]:0;x[25+2*k]=g?1:0});
        // 前一個十六分/八分音符、4 與 8 小節前的同角色;這個鍵、這個音名整首到目前為止平均偏大聲還是偏小聲(真人同一個鍵會一直偏同一邊)
        if(x.length>32){[3,L>>3,4*L,8*L].forEach((d,k)=>{const g=lag.get((t-d)*4+role[i]);x[32+2*k]=g?g[0]/g[1]:0;x[33+2*k]=g?1:0});const y1=pit.get(p[i])||[0,0],y2=pcm.get(p[i]%12)||[0,0];x[40]=y1[0]/(y1[1]+3);x[41]=y1[1]/(y1[1]+3);x[42]=y2[0]/(y2[1]+6);x[43]=y2[1]/(y2[1]+6)}
        if(cpy){[cK.get(p[i]),cP.get((t-L)*128+p[i]),cL.get((t-L)*4+role[i]),j?i+1:undefined,cR.get(role[i])].forEach((g,k)=>{cp[k]=g===undefined?NaN:(mu[g]+Math.exp(ls[g])*u[g]-mu[i])/Math.exp(ls[i])});cK.set(p[i],i);cP.set(t*128+p[i],i);cL.set(t*4+role[i],i);cR.set(role[i],i)}
        u[i]=step(x,hid,i*HD,tau,rnd,p[i],pos[i],role[i],t,cp,Math.exp(ls[i]));up=u[i];sm+=up}
      for(let i=a;i<z;i++){mem.set(p[i],[t,u[i]]);add(get(lag,t*4+role[i]),u[i]);add(get(pit,p[i]),u[i]);add(get(pcm,p[i]%12),u[i]);e[i]=(u[i]+(M.J.dec.bias?M.J.dec.bias[role[i]]:0))*Math.exp(ls[i])}   // bias:逐音生成時會慢慢偏向旋律(每個音很小、但一直同方向),照驗證曲量到的平均扣回來
     
      lT=u[z-1];if(c>1)lB=u[a];if(c>2)lR=(sm-u[a]-u[z-1])/(c-2);for(const k of E){k[0]+=sm/Math.sqrt(c);k[1]+=Math.sqrt(c)}}}
  const A=scales(no,ob,nb,mu),R=scales(no,ob,nb,e),z=new Float64Array(n);for(let i=0;i<n;i++){const b=ob[no[i]];z[i]=gc*A.ct[b]+gb*(A.bm[b]-A.ct[b])+(mu[i]-A.bm[b])+(e[i]-R.bm[b])}
  return{mu,ls,z,macs,u}}
