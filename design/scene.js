
/* Cut in Half: shared data, planner and drawing. Road, village and school positions are real.
   Fields, trees, houses and traffic are drawn for illustration. */
(function(){
const LINE=[[0,0],[192,64],[254,79],[294,96],[316,96],[390,80],[469,83],[499,102],[571,185],[587,191],[653,201],[710,242],[788,258],[800,263],[864,309],[947,387],[1049,450],[1070,456],[1148,449],[1195,456],[1255,480],[1268,490],[1277,502],[1283,515],[1410,948],[1428,1028],[1472,1269],[1535,1452],[1547,1511],[1556,1598],[1556,1647],[1548,1698],[1550,1770],[1537,1792],[1508,1811],[1495,1824],[1488,1839],[1486,1852],[1514,2063],[1522,2079],[1566,2138],[1573,2155],[1573,2287],[1584,2335],[1588,2373],[1704,2618],[1737,2657],[1740,2669],[1741,2703],[1758,2747],[1773,2765],[1783,2772],[1806,2775],[1834,2773],[1842,2778],[1842,2799],[1854,2847],[1869,2881],[1896,2979],[1920,3032],[1972,3077],[2005,3112],[2169,3319],[2195,3365],[2275,3464],[2318,3528],[2473,3715],[2505,3762],[2521,3859],[2539,3936],[2552,4066],[2568,4133],[2592,4266],[2592,4316],[2579,4388],[2582,4422],[2589,4455],[2597,4476],[2657,4564],[2692,4597],[2723,4637],[2761,4672],[2827,4715],[2842,4728],[2890,4823],[2915,4854],[2933,4867],[3061,4933],[3122,4980],[3142,4986],[3184,4994],[3214,5006],[3297,5081],[3319,5108],[3343,5147],[3356,5160],[3375,5173],[3418,5191],[3471,5220],[3508,5272],[3543,5300],[3603,5368],[3610,5384],[3623,5448],[3637,5468],[3657,5478],[3780,5508],[3797,5518],[3858,5569],[3905,5597],[3949,5618],[4012,5673],[4162,5836],[4286,5946],[4402,6032],[4452,6091],[4512,6149],[4586,6197],[4645,6242],[4674,6270],[4707,6303],[4714,6317],[4713,6332],[4699,6357],[4696,6372],[4708,6431],[4752,6487],[4760,6534],[4768,6552],[4827,6606],[4845,6616],[4904,6629],[4940,6643],[4994,6642],[5019,6648],[5201,6812],[5253,6865],[5275,6882],[5376,6950],[5501,7020],[5556,7055],[5632,7095],[5654,7115],[5693,7164],[5722,7188],[5752,7250],[5772,7280],[5829,7324],[5946,7400],[6010,7469],[6152,7609]];
const CUT=[["Belapada (km 21)",1237,20.81,-292,1474,1118,"TRW High School",1448,1148,398,1796],["Haripur Burudi",1328,25.01,539,1496,1534,"Langaleswar High School",1551,1529,547,3893],["Singadapalli",839,43.4,-160,2046,3138,"Ananta Gunjar High School",2021,3229,941,2106],["Gorapali",1103,44.47,-308,2124,3213,"Ananta Gunjar High School",2021,3229,1041,2656],["Langeleswar",1742,47.7,48,2289,3492,"H H Dev High School",2380,3283,2285,2327],["Patharakata",250,50.19,-337,2474,3663,"Kishore Pallai Science Higher Secondary School",2421,3684,565,3914],["Akhupokhara",264,52.22,-218,2544,3861,"Kishore Pallai Science Higher Secondary School",2421,3684,2160,2302],["Nuagada",1685,53.49,428,2502,3996,"Chilika Govt High School, Barkul",2609,4082,1378,3222],["Rautrapalli",594,55.76,897,2493,4229,"Chilika Govt High School, Barkul",2609,4082,1876,2001],["Khadikapalli",429,56.13,211,2569,4256,"Chilika Govt High School, Barkul",2609,4082,1785,2612],["Niikheta",1058,57.28,-736,2655,4379,"Narayanmansingh High School",2577,4642,2741,3002],["Ranasingh Prasad",297,57.95,-82,2592,4430,"Narayanmansingh High School",2577,4642,2118,3486],["Belapada (km 58)",401,58.35,-264,2618,4458,"Narayanmansingh High School",2577,4642,1880,3762],["Padanpur",513,59.6,-222,2680,4557,"Narayanmansingh High School",2577,4642,1338,4800],["Gopinnathpur",85,59.82,-673,2729,4540,"Narayanmansingh High School",2577,4642,1834,4735],["Gopinathpura",1376,60.53,-382,2753,4613,"Govt High School, Khanata",2788,4784,1739,5017],["Dhuanla",952,62.23,-524,2902,4727,"Govt High School, Khanata",2788,4784,1267,3158],["Kotari",895,63.28,-399,2934,4816,"Govt High School, Khanata",2788,4784,1495,2339],["Patajoshipursasan",259,70.39,445,3444,5257,"Jubajyoti High School, Kumandala",3550,5051,2314,3139],["Baradihi",1875,70.48,111,3477,5244,"Jubajyoti High School, Kumandala",3550,5051,2068,3364],["Kandha Ambajhara",1054,72.88,917,3528,5448,"Godabarish High School, Nachuni",3728,5473,2013,2071],["Bhabanipur",189,75.27,328,3796,5560,"Godabarish High School, Nachuni",3728,5473,1100,4441],["Chandeswar",3278,84.16,-570,4519,6077,"Pari Orada High School",4507,6165,895,6261],["Sanakusumi",846,85.39,-194,4589,6175,"Pari Orada High School",4507,6165,822,5064],["Nachhipur",51,87.05,-81,4709,6294,"Pari Orada High School",4507,6165,2393,3377],["Nuagaon",437,88.45,630,4650,6456,"Ramachandi High School",4934,6546,2973,3245],["Gourachandrapur",838,90.68,979,4778,6691,"Ramachandi High School",4934,6546,2134,3674],["Upendrapur",416,93.4,799,5023,6759,"Panchayat High School",5224,6825,2117,4902],["Champagarh",1439,96,331,5246,6902,"Panchayat High School",5224,6825,795,2957],["Bagheiput",478,105.16,851,5911,7487,"Rameswar High School",6152,7406,2544,2776],["Jankia",1266,107.43,155,6123,7602,"Bhagabatdev Govt High School",6152,7600,293,3577]];
const RNG=[["Belapada",1237,20.81,-292,20.6,21.3],["Haripur Burudi",1328,25.01,539,24.7,25.3],["Singadapalli",839,43.4,-160,43.1,44.1],["Gorapali",1103,44.47,-308,43.7,44.8],["Langeleswar",1742,47.7,48,46.9,48],["Patharakata",250,50.19,-337,49.7,50.5],["Akhupokhara",264,52.22,-218,49.8,52.4],["Nuagada",1685,53.49,428,53.2,54.6],["Rautrapalli",594,55.76,897,54.2,55.8],["Khadikapalli",429,56.13,211,54.4,56.3],["Niikheta",1058,57.28,-736,57.6,59.7],["Ranasingh Prasad",297,57.95,-82,57.7,59.4],["Belapada",401,58.35,-264,58.1,59.5],["Padanpur",513,59.6,-222,59.1,60],["Gopinnathpur",85,59.82,-673,59,60.3],["Gopinathpura",1376,60.53,-382,60.3,61.9],["Dhuanla",952,62.23,-524,61.6,62.8],["Kotari",895,63.28,-399,62,63.5],["Patajoshipursasan",259,70.39,445,69.5,70.7],["Baradihi",1875,70.48,111,69.8,70.8],["Kandha Ambajhara",1054,72.88,917,72.4,74.4],["Bhabanipur",189,75.27,328,74,75.3],["Chandeswar",3278,84.16,-570,83.9,84.9],["Sanakusumi",846,85.39,-194,84.4,85.6],["Nachhipur",51,87.05,-81,84.5,87.2],["Nuagaon",437,88.45,630,88.2,90.4],["Gourachandrapur",838,90.68,979,90.2,91.7],["Upendrapur",416,93.4,799,93.5,95.5],["Champagarh",1439,96,331,95.1,96.1],["Bagheiput",478,105.16,851,104.7,106.4],["Jankia",1266,107.43,155,107.2,107.6]]; RNG.forEach((r,i)=>CUT[i].push(r[4],r[5]));
const OTHER=[[31.76,-620,6492,1634,2144],[41.79,-4,5938,1921,3033],[91.33,-773,5565,4909,6551],[10.28,-862,5504,972,294],[19.08,179,5480,1394,958],[92.59,-555,4671,5034,6594],[88,937,3623,4606,6408],[3.81,-106,2845,362,74],[8.45,845,2550,752,337],[41.86,668,2542,1879,3086],[77.69,-583,2174,4055,5634],[74.36,-200,2118,3740,5477],[59.67,974,2015,2603,4648],[42.78,86,1952,1988,3105],[22.6,-416,1943,1520,1284],[12.07,972,1905,1036,548],[7.61,863,1888,636,295],[45.68,75,1861,2167,3330],[81.47,585,1852,4240,5984],[48.59,50,1839,2342,3565],[73.59,-403,1690,3670,5439],[6.61,-209,1596,600,172],[54.61,-915,1448,2650,4076],[54.69,-883,1422,2650,4090],[71.9,-240,1382,3598,5326],[105.18,-428,1264,6008,7403],[6.29,781,1257,521,246],[45.25,669,1237,2097,3336],[72.5,-147,1232,3626,5388],[61.8,178,1223,2818,4730],[78.6,653,1101,4026,5785],[36.72,928,1075,1633,2679],[48.02,333,1072,2282,3535],[16.28,-372,1068,1368,675],[62.08,655,894,2792,4771],[103.81,663,883,5832,7403],[34.55,-46,877,1618,2424],[65.7,-155,870,3119,4958],[16.43,882,864,1252,723],[69.52,-284,809,3417,5160],[97.05,-220,754,5364,6916],[25.59,-148,753,1570,1585],[67.38,-960,702,3321,4972],[60.03,329,689,2671,4624],[59.24,508,675,2601,4573],[63.61,525,664,2900,4908],[63.8,425,617,2925,4911],[94.99,-250,587,5210,6786],[64.81,-183,583,3043,4903],[57.37,495,580,2532,4364],[42.77,-626,578,2041,3057],[62.7,834,555,2800,4828],[58.88,871,549,2550,4563],[65.42,-969,546,3146,4874],[33.14,46,526,1569,2293],[102.84,975,519,5732,7373],[58.74,834,502,2547,4551],[60.68,600,498,2698,4696],[55.25,-294,498,2603,4159],[103.83,755,484,5828,7412],[32.26,74,477,1567,2205],[68.62,-927,475,3414,5086],[55.15,-304,457,2603,4149],[59.64,304,421,2647,4598],[24.23,-857,412,1615,1422],[64.79,-286,402,3045,4893],[39.79,-48,342,1858,2844],[27.15,-161,339,1566,1740],[84.95,253,316,4528,6189],[56.74,956,314,2497,4304],[82.67,365,310,4354,6042],[44.17,352,304,2053,3230],[68.42,-64,300,3330,5114],[58.62,495,283,2567,4521],[35.22,-161,283,1657,2479],[86.53,189,282,4653,6276],[69.55,-991,267,3447,5096],[35.33,-627,259,1704,2470],[26.39,-289,252,1581,1671],[57.17,332,245,2552,4347],[57.1,291,235,2558,4341],[35.61,-999,221,1750,2479],[58.67,512,210,2569,4526],[106.74,-800,189,6143,7488],[71.46,-753,171,3606,5259],[61.09,650,167,2731,4731],[33.87,528,165,1534,2373],[35.33,258,165,1624,2508],[80.74,52,163,4223,5894],[89.05,-900,162,4816,6422],[32.43,-995,158,1673,2224],[86.26,75,157,4642,6250],[35.36,-38,151,1652,2498],[97.93,-912,141,5470,6898],[14.51,-844,135,1364,492],[26.49,-67,129,1557,1677],[41,-161,120,1905,2956],[45.4,81,115,2152,3310],[26.16,-457,99,1601,1646],[57.3,359,82,2547,4361],[37.27,-932,80,1830,2644],[58.26,554,66,2539,4480],[10.38,-342,61,944,338],[68.61,-698,51,3394,5097],[55.28,-369,48,2611,4161],[37.25,-46,15,1744,2662],[54.52,-920,5,2648,4068],[7.86,411,5,690,278],[103.79,-355,3,5886,7317]];
const BIG=[0,4175,6309,8051,9736,11591,12967,14295,15561,16798,17901,19657,20711,22558,22558,22558,23397];
const EVEN=[0,1685,0,2122,416,1685,1847,5860,4361,2122,5326,4681,3069,8809,3360,4826,8706];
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
/* road, carried on straight past both ends so it never stops mid-picture */
const E0=LINE[0],E1=LINE[1],Z0=LINE[LINE.length-1],Z1=LINE[LINE.length-2];
const ext=(a,b)=>{const l=Math.hypot(a[0]-b[0],a[1]-b[1]);return [a[0]+(a[0]-b[0])/l*3000,a[1]+(a[1]-b[1])/l*3000];};
const ROAD=[ext(E0,E1),...LINE,ext(Z0,Z1)];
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
 const mq=matchMedia('(prefers-reduced-motion: reduce)');let id=0,off=false;
 const draw=t=>{g.setTransform(1,0,0,1,0,0);g.drawImage(b,0,0);g.scale(dpr,dpr);frame(g,t);};
 const loop=n=>{if(off)return;draw(n/1000);if(!mq.matches)id=requestAnimationFrame(loop);};
 const ch=()=>{cancelAnimationFrame(id);id=requestAnimationFrame(loop);};draw(1);id=requestAnimationFrame(loop);mq.addEventListener('change',ch);
 return ()=>{off=true;cancelAnimationFrame(id);mq.removeEventListener('change',ch);};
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
/* the whole 107.7 km, pulled straight */
const KX=(km,W)=>W*.025+km/107.7*W*.95,KY=(o,H)=>H*.5-Math.sign(o)*(H*.115+Math.abs(o)/1000*H*.32);
function strip(cv,W,H,S,skip){
 const f=.8,hw=24,R=[[-60,H/2],[W/2,H/2],[W+60,H/2]],ok=S.flatMap(s=>s.m),cars=traffic(R,hw,.62,9,120);
 const clump=(g,c,x,y,mode,r)=>{const n=Math.max(3,Math.min(17,Math.round(Math.sqrt(c)/3.6))),rad=7+3.6*Math.sqrt(n);
  if(mode){g.beginPath();g.arc(x,y,rad+5,0,7);if(mode==='won'){g.fillStyle='#FFD02E';g.fill();}else{g.fillStyle='rgba(18,20,22,.62)';g.fill();g.setLineDash([5,4]);g.lineWidth=2.5;g.strokeStyle='#FFFFFF';g.stroke();g.setLineDash([]);}}
  for(let j=0;j<n;j++){const a=j*2.4,d=4.1*Math.sqrt(j)*1.15;house(g,x+Math.cos(a)*d,y+Math.sin(a)*d*.9,7.5,5.5,(j%3-1)*.4,mode==='won'?['#E4572E','#C73E2B','#2F6FB5'][j%3]:mode?['#8D9499','#B4BABD'][j%2]:'rgba(206,222,196,.62)');}};
 const still=g=>{const r=rng(4);fields(g,W,H,r,.62);for(let n=0;n<260;n++){const x=r()*W,y=r()*H;if(Math.abs(y-H/2)>hw+16)tree(g,x,y,3+r()*4,r);}
  OTHER.forEach(o=>clump(g,o[2],KX(o[0],W),KY(o[1],H),0,r));road(g,R,hw,.62);
  S.forEach(s=>{const x=KX(s.km,W);g.lineCap='round';s.m.forEach(i=>{g.beginPath();g.moveTo(x,H/2+(CUT[i][3]>0?-hw-4:hw+4));g.lineTo(KX(CUT[i][2],W),KY(CUT[i][3],H));g.lineWidth=4;g.strokeStyle='#FFD02E';g.stroke();});});
  CUT.forEach((c,i)=>{if(!skip.includes(i))clump(g,c[1],KX(c[2],W),KY(c[3],H),ok.includes(i)?'won':'lost',r);});};
 const frame=(g,t)=>{cars(g,t);S.forEach(s=>{const x=KX(s.km,W);g.fillStyle='#16201B';g.fillRect(x-11,H/2-hw-7,22,hw*2+14);g.fillStyle='#FFD02E';for(let u=-hw-3;u<hw+3;u+=8.6)g.fillRect(x-8,H/2+u,16,5);});};
 return run(cv,W,H,still,frame);
}
window.CIH={CUT,OTHER,BIG,EVEN,num,far,sum,plan,view,roadY,scene,strip};
})();
