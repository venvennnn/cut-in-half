
/* Cut in Half: shared data, planner and drawing. Road, village and school positions are real.
   Fields, trees, houses and traffic are drawn for illustration. */
let LINE=[], CUT=[], OTHER=[], BIG=[], EVEN=[], LENGTH=1, ROAD=[];
export function loadScene(data){
 LINE=data.line;
 CUT=data.cut.map(c=>[c.name,c.people,c.km,c.offset_m,c.x,c.y,c.school,c.sx,c.sy,c.nearest_m,c.same_side_m,c.lo_km,c.hi_km,c.uncertain,c.lon,c.lat]);
 OTHER=data.other.map(o=>[o.km,o.offset_m,o.people,o.x,o.y]);
 BIG=data.compare.map(r=>r.biggest_village_people);
 EVEN=data.compare.map(r=>r.even_spacing_people);
 LENGTH=data.length_km;
 const E0=LINE[0],E1=LINE[1],Z0=LINE[LINE.length-1],Z1=LINE[LINE.length-2];
 const ext=(a,b)=>{const l=Math.hypot(a[0]-b[0],a[1]-b[1])||1;return [a[0]+(a[0]-b[0])/l*3000,a[1]+(a[1]-b[1])/l*3000];};
 ROAD=[ext(E0,E1),...LINE,ext(Z0,Z1)];
}
/* CUT: 0 name, 1 people, 2 km, 3 metres from road, 4 x, 5 y, 6 school, 7 sx, 8 sy, 9 metres to school, 10 metres to nearest on own side, 11-12 stretch where a crossing works */
const num=n=>n.toLocaleString('en-IN'),far=m=>m<1000?m+' m':(m/1000).toFixed(1)+' km';
const sum=l=>l.reduce((a,i)=>a+CUT[i][1],0);
function plan(k,skip){
 const I=CUT.map((c,i)=>i).filter(i=>!skip.includes(i)),pts=[...new Set(I.map(i=>CUT[i][12]))].sort((a,b)=>a-b);
 let cur=new Map([[-1,[0,[]]]]);
 for(let n=0;n<k;n++){const nx=new Map(cur);
  for(const p of pts)for(const [q,[s,l]] of cur){if(q>=p)continue;
   const t=s+sum(I.filter(i=>CUT[i][11]>q&&CUT[i][11]<=p&&p<=CUT[i][12]));
   if(!nx.has(p)||t>nx.get(p)[0])nx.set(p,[t,[...l,p]]);}
  cur=nx;}
 let best=[0,[]];for(const v of cur.values())if(v[0]>best[0])best=v;
 let left=[...I];
 return best[1].map(p=>{const m=left.filter(i=>CUT[i][11]<=p&&p<=CUT[i][12]);left=left.filter(i=>!m.includes(i));
  const lo=Math.max(...m.map(i=>CUT[i][11])),hi=Math.min(...m.map(i=>CUT[i][12]));return {km:Math.round((lo+hi)*5)/10,m};}).filter(s=>s.m.length);
}
function cross(a,b){
 let best=null,bd=1e9;
 for(let i=1;i<ROAD.length;i++){const p=ROAD[i-1],q=ROAD[i],rx=q[0]-p[0],ry=q[1]-p[1],sx=b[0]-a[0],sy=b[1]-a[1],den=rx*sy-ry*sx;
  if(den){const t=((a[0]-p[0])*sy-(a[1]-p[1])*sx)/den,u=((a[0]-p[0])*ry-(a[1]-p[1])*rx)/den;if(t>=0&&t<=1&&u>=0&&u<=1)return {i,p:[p[0]+t*rx,p[1]+t*ry]};}
  const m=[(a[0]+b[0])/2,(a[1]+b[1])/2],l=rx*rx+ry*ry,t=Math.max(0,Math.min(1,((m[0]-p[0])*rx+(m[1]-p[1])*ry)/l)),c=[p[0]+t*rx,p[1]+t*ry],d=Math.hypot(c[0]-m[0],c[1]-m[1]);
  if(d<bd){bd=d;best={i,p:c};}}
 return best;
}
function along(K,dist){let {i,p}=K,dir=Math.sign(dist),left=Math.abs(dist),j=dir>0?i:i-1,at=p;
 while(j>=0&&j<ROAD.length){const q=ROAD[j],d=Math.hypot(q[0]-at[0],q[1]-at[1]);if(d>=left)return [at[0]+(q[0]-at[0])*left/d,at[1]+(q[1]-at[1])*left/d];left-=d;at=q;j+=dir;}return at;}
/* turn the real map so the highway runs across the picture and the school is above it */
function view(i,W,H,o){
 o=Object.assign({cx:.7,mid:.5,fitW:.42,up:.36,down:.33,tilt:-4},o);
 const c=CUT[i],v=[c[4],c[5]],sc=[c[7],c[8]],K=cross(v,sc);let s=5,A,rot;
 for(let n=0;n<4;n++){const a=along(K,-W*.5/s),b=along(K,W*.5/s);A=-Math.atan2(b[1]-a[1],b[0]-a[0])-o.tilt*Math.PI/180;
  const co=Math.cos(A),si=Math.sin(A);rot=p=>{const x=p[0]-K.p[0],y=p[1]-K.p[1];return [x*co-y*si,-(x*si+y*co)];};
  let pv=rot(v),ps=rot(sc);if(ps[1]>pv[1]){const r0=rot;rot=p=>{const q=r0(p);return [-q[0],-q[1]];};pv=rot(v);ps=rot(sc);}
  s=Math.min(H*o.up/Math.max(3,Math.abs(ps[1])),H*o.down/Math.max(3,Math.abs(pv[1])),W*o.fitW/Math.max(3,Math.abs(ps[0]-pv[0])),14);}
 const pv=rot(v),ps=rot(sc),ox=W*o.cx-(pv[0]+ps[0])/2*s,oy=H*o.mid,P=p=>{const q=rot(p);return [q[0]*s+ox,q[1]*s+oy];};
 let R=ROAD.map(P);for(let n=0;n<2;n++){const r=[R[0]];for(let j=1;j<R.length;j++){const a=R[j-1],b=R[j];r.push([a[0]*.75+b[0]*.25,a[1]*.75+b[1]*.25],[a[0]*.25+b[0]*.75,a[1]*.25+b[1]*.75]);}r.push(R[R.length-1]);R=r;}
 if(R[0][0]>R[R.length-1][0])R.reverse();
 const near=R.map((p,j)=>p[0]>-400&&p[0]<W+400&&p[1]>-400&&p[1]<H+400?j:-1).filter(j=>j>=0);
 R=R.slice(Math.max(0,near[0]-1),near[near.length-1]+2);
 return {R,v:P(v),sc:P(sc),k:P(K.p),s,W,H,i};
}
function roadY(R,x0,x1){let lo=1e9,hi=-1e9;for(let j=1;j<R.length;j++){let a=R[j-1],b=R[j];if(a[0]>b[0])[a,b]=[b,a];if(b[0]<x0||a[0]>x1)continue;
 for(const x of [Math.max(x0,a[0]),Math.min(x1,b[0])]){const y=b[0]===a[0]?a[1]:a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]);lo=Math.min(lo,y);hi=Math.max(hi,y);}}return [lo,hi];}
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};
const segD=(x,y,R)=>{let m=1e9;for(let j=1;j<R.length;j++){const a=R[j-1],b=R[j],rx=b[0]-a[0],ry=b[1]-a[1],l=rx*rx+ry*ry||1,t=Math.max(0,Math.min(1,((x-a[0])*rx+(y-a[1])*ry)/l));m=Math.min(m,Math.hypot(a[0]+t*rx-x,a[1]+t*ry-y));}return m;};
const trace=(g,R)=>{g.beginPath();R.forEach((p,j)=>j?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));};
const offs=(R,d)=>R.map((p,j)=>{const a=R[Math.max(0,j-1)],b=R[Math.min(R.length-1,j+1)],l=Math.hypot(b[0]-a[0],b[1]-a[1])||1;return [p[0]-(b[1]-a[1])/l*d,p[1]+(b[0]-a[0])/l*d];});
const FIELD=['#1F5C3F','#2A6B45','#35784A','#4A8447','#6A8F3E','#24664F','#8A8A3A','#2F7352','#18513B'];
function fields(g,W,H,r,f){
 g.fillStyle='#1F5C3F';g.fillRect(0,0,W,H);
 const cw=170*f,ch=118*f,nx=Math.ceil(W/cw)+3,ny=Math.ceil(H/ch)+4,L=[];
 for(let y=0;y<=ny;y++){L.push([]);for(let x=0;x<=nx;x++)L[y].push([(x-1+(r()-.5)*.5)*cw+(y%2)*cw*.35,(y-1.5+(r()-.5)*.45)*ch+x*ch*.09]);}
 for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){const q=[L[y][x],L[y][x+1],L[y+1][x+1],L[y+1][x]];
  g.save();trace(g,q);g.closePath();g.fillStyle=FIELD[Math.floor(r()*FIELD.length)];g.fill();g.clip();
  const a=(r()<.5?.15:1.65)+r()*.2,cx=q[0][0],cy=q[0][1],step=(5+r()*6)*f,k=r();
  if(k>.22){g.strokeStyle=k>.6?'rgba(255,255,255,.085)':'rgba(0,0,0,.13)';g.lineWidth=step*.42;g.translate(cx+cw/2,cy+ch/2);g.rotate(a);g.beginPath();for(let u=-cw*1.3;u<cw*1.3;u+=step){g.moveTo(-cw*1.4,u);g.lineTo(cw*1.4,u);}g.stroke();}
  g.restore();trace(g,q);g.closePath();g.strokeStyle='rgba(12,48,34,.55)';g.lineWidth=3*f;g.stroke();}
}
function tree(g,x,y,s,r){g.fillStyle='rgba(6,28,20,.38)';g.beginPath();g.ellipse(x+s*.7,y+s*.75,s*1.1,s*.85,.7,0,7);g.fill();
 g.fillStyle=['#0F4A34','#17573A','#2B6E3C'][Math.floor(r()*3)];g.beginPath();g.arc(x,y,s,0,7);g.fill();g.fillStyle='rgba(176,214,110,.34)';g.beginPath();g.arc(x-s*.28,y-s*.3,s*.55,0,7);g.fill();}
function house(g,x,y,w,h,a,c){g.save();g.translate(x,y);g.save();g.translate(w*.32,w*.36);g.rotate(a);g.fillStyle='rgba(6,28,20,.42)';g.fillRect(-w/2,-h/2,w,h);g.restore();
 g.rotate(a);g.fillStyle=c;g.fillRect(-w/2,-h/2,w,h);g.fillStyle='rgba(0,0,0,.2)';g.fillRect(-w/2,0,w,h/2);g.fillStyle='rgba(255,255,255,.4)';g.fillRect(-w/2,-.8,w,1.6);g.restore();}
const ROOF=['#E4572E','#F07F4F','#D94A3D','#F4EFE3','#C9D3D6','#4F9BD9','#F6A35C'];
function school(g,x,y,f){const u=f*1.05;g.save();g.translate(x,y);g.rotate(-.07);g.fillStyle='#C9955A';g.fillRect(-52*u,-36*u,104*u,76*u);
 g.fillStyle='rgba(6,28,20,.4)';[[-38,-20,92,20],[-38,-20,20,56],[34,-20,20,56]].forEach(b=>g.fillRect(b[0]*u,b[1]*u,b[2]*u,b[3]*u));
 [[-46,-30,92,20],[-46,-30,20,56],[26,-30,20,56]].forEach((b,n)=>{g.fillStyle='#FFD02E';g.fillRect(b[0]*u,b[1]*u,b[2]*u,b[3]*u);g.fillStyle='rgba(120,70,0,.26)';n?g.fillRect((b[0]+10)*u,(b[1]+12)*u,10*u,(b[3]-12)*u):g.fillRect(b[0]*u,(b[1]+10)*u,b[2]*u,10*u);});g.restore();}
function road(g,R,hw,f){g.lineJoin='round';g.lineCap='butt';const st=(w,c,d)=>{g.lineWidth=w;g.strokeStyle=c;g.setLineDash(d||[]);g.stroke();};
 trace(g,R);st(hw*2+18*f,'#A98654');st(hw*2,'#2C2D33');st(hw*2-5*f,'#F3F1E8');st(hw*2-8*f,'#2C2D33');st(9*f,'#F3F1E8');st(6*f,'#3F7F45');
 for(const d of [-1,1]){trace(g,offs(R,d*(hw/2+1.5*f)));st(1.8*f,'rgba(255,255,255,.75)',[15*f,17*f]);}g.setLineDash([]);}
function traffic(R,hw,f,seed,every){
 const r=rng(seed),mk=d=>{const q=offs(R,d),l=[0];for(let j=1;j<q.length;j++)l.push(l[j-1]+Math.hypot(q[j][0]-q[j-1][0],q[j][1]-q[j-1][1]));return {q,l,T:l[l.length-1]};};
 const lanes=[-.72,-.3,.3,.72].map(t=>mk(t*hw)),cars=[];
 lanes.forEach((L,n)=>{const v=(n===1||n===2?150:98)*f;let p=r()*120;while(p<L.T-60){const k=r();
  const t=k<.3?{w:46,h:13,c:['#E4572E','#2F6FB5','#F2A71B','#2E8B6B'][Math.floor(r()*4)],k:'truck'}:k<.42?{w:44,h:13,c:'#F3F1E8',k:'bus'}:k<.72?{w:21,h:10,c:['#F3F1E8','#C7CCD1','#B8322A','#22405F'][Math.floor(r()*4)],k:'car'}:{w:11,h:4.5,c:'#111418',k:'bike'};
  cars.push(Object.assign(t,{L,p,v,d:n<2?1:-1}));p+=(every||150)*f*(.6+r()*1.1)+40;}});
 return (g,t)=>{for(const c of cars){let p=c.d>0?(c.p+c.v*t)%c.L.T:((c.p-c.v*t)%c.L.T+c.L.T)%c.L.T;const l=c.L.l;let a=0,b=l.length-1;while(b-a>1){const m=a+b>>1;l[m]<=p?a=m:b=m;}
  const A=c.L.q[a],B=c.L.q[b],u=(p-l[a])/(l[b]-l[a]||1),w=c.w*f,h=c.h*f;
  g.save();g.translate(A[0]+(B[0]-A[0])*u,A[1]+(B[1]-A[1])*u);g.fillStyle='rgba(0,0,0,.35)';g.save();g.translate(4*f,5*f);g.rotate(Math.atan2(B[1]-A[1],B[0]-A[0])+(c.d<0?Math.PI:0));g.fillRect(-w/2,-h/2,w,h);g.restore();
  g.rotate(Math.atan2(B[1]-A[1],B[0]-A[0])+(c.d<0?Math.PI:0));g.fillStyle=c.c;g.fillRect(-w/2,-h/2,w,h);
  if(c.k==='truck'){g.fillStyle='#FFD02E';g.fillRect(w/2-11*f,-h/2,11*f,h);g.fillStyle='#1B2B33';g.fillRect(w/2-5*f,-h/2+1.5*f,3*f,h-3*f);g.fillStyle='rgba(0,0,0,.2)';g.fillRect(-w/2+3*f,-h/2+3*f,w-17*f,h-6*f);}
  else if(c.k==='bus'||c.k==='car'){g.fillStyle='#1B2B33';g.fillRect(w/2-6*f,-h/2+1.5*f,3.5*f,h-3*f);if(c.k==='bus'){g.fillStyle='#2F6FB5';g.fillRect(-w/2,-1.5*f,w-8*f,3*f);}}
  else{g.fillStyle='#FFD02E';g.beginPath();g.arc(0,0,3*f,0,7);g.fill();}
  g.restore();}};
}
function run(cv,W,H,still,frame){
 const dpr=Math.min(2,window.devicePixelRatio||1);cv.width=W*dpr;cv.height=H*dpr;const g=cv.getContext('2d'),b=document.createElement('canvas');b.width=cv.width;b.height=cv.height;const bg=b.getContext('2d');bg.scale(dpr,dpr);still(bg);
 const mq=matchMedia('(prefers-reduced-motion: reduce)');let id=0,off=false,seen=true;
 const draw=t=>{g.setTransform(1,0,0,1,0,0);g.drawImage(b,0,0);g.scale(dpr,dpr);frame(g,t);};
 const loop=n=>{if(off)return;if(document.hidden||!seen){id=0;return;}draw(n/1000);if(!mq.matches)id=requestAnimationFrame(loop);};
 const kick=()=>{if(!off&&!id&&!document.hidden&&seen)id=requestAnimationFrame(loop);};
 const ch=()=>{cancelAnimationFrame(id);id=0;kick();};
 const vis=()=>kick();
 const io=new IntersectionObserver(es=>{seen=es.some(e=>e.isIntersecting);if(seen)kick();else{cancelAnimationFrame(id);id=0;}});
 io.observe(cv);
 draw(1);id=requestAnimationFrame(loop);mq.addEventListener('change',ch);document.addEventListener('visibilitychange',vis);
 return ()=>{off=true;cancelAnimationFrame(id);mq.removeEventListener('change',ch);document.removeEventListener('visibilitychange',vis);io.disconnect();};
}
/* the big aerial picture. q.crossing: [x,y] draws a planned crossing there */
function scene(cv,V,q){
 q=q||{};const {W,H,R,v,sc,k}=V,f=q.f||Math.max(.62,Math.min(1.12,W/1280)),hw=34*f,cars=traffic(R,hw,f,V.i+5);
 const dir=[k[0]-v[0],k[1]-v[1]],dl=Math.hypot(...dir)||1,rd=segD(v[0],v[1],R);let stop=v;for(let t=0;t<1;t+=.01){const p=[v[0]+dir[0]*t,v[1]+dir[1]*t];if(segD(p[0],p[1],R)<hw+15*f)break;stop=p;}
 for(let n=0;n<200&&segD(stop[0],stop[1],R)<hw+15*f;n++)stop=[stop[0],stop[1]+2];
 const below=(x,y)=>roadY(R,x,x)[0]<y;
 let start=sc;for(let t=0;t<1;t+=.01){const p=[sc[0]+(k[0]-sc[0])*t,sc[1]+(k[1]-sc[1])*t];if(segD(p[0],p[1],R)<hw+13*f)break;start=p;}
 const still=g=>{const r=rng(V.i*97+11);fields(g,W,H,r,f);
  const sh=g.createLinearGradient(0,0,W*.62,0);sh.addColorStop(0,'rgba(9,38,27,.5)');sh.addColorStop(1,'rgba(9,38,27,0)');if(!q.crossing){g.fillStyle=sh;g.fillRect(0,0,W,H);}
  g.lineCap='round';g.strokeStyle='#B98D55';g.lineWidth=11*f;trace(g,[v,stop]);g.stroke();trace(g,[sc,start]);g.stroke();
  const N=Math.round(Math.max(12,Math.min(64,Math.sqrt(CUT[V.i][1])*1.05))),hs=[];
  for(let n=0;n<N*3&&hs.length<N;n++){const a=n*2.4+r(),d=(13+15*Math.sqrt(n))*f,x=v[0]+Math.cos(a)*d*1.2+r()*7,y=v[1]+Math.sin(a)*d*.86+r()*7;if(below(x,y)&&segD(x,y,R)>hw+24*f&&segD(x,y,[v,stop])>14*f&&Math.hypot(x-sc[0],y-sc[1])>80*f)hs.push([x,y]);}
  for(let n=0;n<230;n++){const x=r()*W,y=r()*H,c=1+Math.floor(r()*4);for(let m=0;m<c;m++){const X=x+(r()-.5)*46*f,Y=y+(r()-.5)*34*f,s=(6+r()*8)*f;if(segD(X,Y,R)>hw+22*f&&Math.hypot(X-sc[0],Y-sc[1])>74*f&&segD(X,Y,[v,stop])>18*f&&segD(X,Y,[sc,start])>18*f&&!hs.some(h=>Math.hypot(h[0]-X,h[1]-Y)<21*f))tree(g,X,Y,s,r);}}
  road(g,R,hw,f);hs.sort((a,b)=>a[1]-b[1]).forEach(h=>house(g,h[0],h[1],(17+r()*9)*f,(13+r()*5)*f,(r()-.5)*.5+(r()<.3?1.57:0),ROOF[Math.floor(r()*ROOF.length)]));
  school(g,sc[0],sc[1],f);
  if(q.crossing){const p=q.crossing,a=R.reduce((m,z,j)=>j&&Math.hypot(z[0]-p[0],z[1]-p[1])<m[0]?[Math.hypot(z[0]-p[0],z[1]-p[1]),Math.atan2(z[1]-R[j-1][1],z[0]-R[j-1][0])]:m,[1e9,0])[1];g.save();g.translate(p[0],p[1]);g.rotate(a);g.fillStyle='#FFD02E';for(let u=-hw;u<hw;u+=12*f)g.fillRect(-15*f,u,30*f,7*f);g.restore();}};
 const frame=(g,t)=>{cars(g,t);g.lineCap='round';
  g.setLineDash([1,13*f]);g.lineWidth=6*f;g.strokeStyle='#FFFFFF';g.lineDashOffset=-t*20*f;trace(g,[v,stop]);g.stroke();g.lineDashOffset=0;g.globalAlpha=.75;trace(g,[start,sc]);g.stroke();g.globalAlpha=1;g.setLineDash([]);
  if(!q.crossing){const u=t%1.6/1.6;g.strokeStyle=`rgba(255,255,255,${(1-u).toFixed(3)})`;g.lineWidth=3*f;g.beginPath();g.arc(stop[0],stop[1],(10+30*u)*f,0,7);g.stroke();}
  [[0,0],[-11,7],[10,9],[-3,15],[17,19]].forEach((o,n)=>{const x=stop[0]+o[0]*f,y=stop[1]+(o[1]+Math.sin(t*2+n)*.8)*f;g.fillStyle='rgba(0,0,0,.35)';g.beginPath();g.arc(x+3*f,y+3*f,4.6*f,0,7);g.fill();g.fillStyle='#FFFFFF';g.beginPath();g.arc(x,y,4.8*f,0,7);g.fill();g.fillStyle='#16201B';g.beginPath();g.arc(x,y,2.7*f,0,7);g.fill();});};
 return run(cv,W,H,still,frame);
}
/* the whole stretch, pulled straight */
const KX=(km,W)=>W*.025+km/LENGTH*W*.95,KY=(o,H)=>H*.5-Math.sign(o)*(H*.115+Math.abs(o)/1000*H*.32);
function strip(cv,W,H,S,skip,served){
 served=served||[];
 const f=.8,hw=24,R=[[-60,H/2],[W/2,H/2],[W+60,H/2]],ok=S.flatMap(s=>s.m),cars=traffic(R,hw,.62,9,120);
 const clump=(g,c,x,y,mode,r)=>{const n=Math.max(3,Math.min(17,Math.round(Math.sqrt(c)/3.6))),rad=7+3.6*Math.sqrt(n);
  if(mode==='won'||mode==='lost'){g.beginPath();g.arc(x,y,rad+5,0,7);if(mode==='won'){g.fillStyle='#FFD02E';g.fill();}else{g.fillStyle='rgba(18,20,22,.62)';g.fill();g.setLineDash([5,4]);g.lineWidth=2.5;g.strokeStyle='#FFFFFF';g.stroke();g.setLineDash([]);}}
  if(mode==='served'){g.beginPath();g.arc(x,y,rad+5,0,7);g.fillStyle='rgba(180,195,184,.9)';g.fill();}
  for(let j=0;j<n;j++){const a=j*2.4,d=4.1*Math.sqrt(j)*1.15;house(g,x+Math.cos(a)*d,y+Math.sin(a)*d*.9,7.5,5.5,(j%3-1)*.4,mode==='won'?['#E4572E','#C73E2B','#2F6FB5'][j%3]:mode==='served'?['#7E9A88','#A9BBAF']:mode?['#8D9499','#B4BABD'][j%2]:'rgba(206,222,196,.62)');}};
 const still=g=>{const r=rng(4);fields(g,W,H,r,.62);for(let n=0;n<260;n++){const x=r()*W,y=r()*H;if(Math.abs(y-H/2)>hw+16)tree(g,x,y,3+r()*4,r);}
  OTHER.forEach(o=>clump(g,o[2],KX(o[0],W),KY(o[1],H),0,r));road(g,R,hw,.62);
  S.forEach(s=>{const x=KX(s.km,W);g.lineCap='round';s.m.forEach(i=>{g.beginPath();g.moveTo(x,H/2+(CUT[i][3]>0?-hw-4:hw+4));g.lineTo(KX(CUT[i][2],W),KY(CUT[i][3],H));g.lineWidth=4;g.strokeStyle='#FFD02E';g.stroke();});});
  CUT.forEach((c,i)=>{if(served.includes(i))clump(g,c[1],KX(c[2],W),KY(c[3],H),'served',r);else if(!skip.includes(i))clump(g,c[1],KX(c[2],W),KY(c[3],H),ok.includes(i)?'won':'lost',r);});};
 const frame=(g,t)=>{cars(g,t);S.forEach(s=>{const x=KX(s.km,W);g.fillStyle='#16201B';g.fillRect(x-11,H/2-hw-7,22,hw*2+14);g.fillStyle='#FFD02E';for(let u=-hw-3;u<hw+3;u+=8.6)g.fillRect(x-8,H/2+u,16,5);});};
 return run(cv,W,H,still,frame);
}
export function sceneApi(){return {CUT,OTHER,BIG,EVEN,LENGTH,num,far,sum,plan,view,roadY,scene,strip};}
