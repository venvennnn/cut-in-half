"""First rough count on NH-16 (Chhatrapur to Khordha). Straight lines, PMGSY places only.
Needs: pip install pyshp shapely pyproj. Run: python checks/nh16_first_count.py"""
import json,sys,re,math,shapefile
from collections import Counter
from shapely.geometry import LineString,Point,shape
from shapely.ops import linemerge,unary_union
from pyproj import Transformer
T=Transformer.from_crs(4326,32645,always_xy=True).transform
import os,zipfile,tempfile
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));TMP=tempfile.mkdtemp()
for z in('habitation','facilities'): zipfile.ZipFile(f'{R}/data/raw/pmgsy_{z}_Odisha.zip').extractall(f'{TMP}/{z}')
seg=json.load(open(R+'/reference/nh16_line_from_foresight.geojson'))
print('segs',len(seg['features']),seg['features'][0]['properties'])
co=[]
F=sorted(seg['features'],key=lambda f:f['properties'].get('segment_id') if isinstance(f['properties'].get('segment_id'),int) else f['properties'].get('start_m',f['properties'].get('start_km',0)))
for f in F:
    for x,y,*_ in f['geometry']['coordinates']:
        p=T(x,y)
        if not co or math.dist(co[-1],p)>0.5: co.append(p)
L=LineString(co);print('km',L.length/1000,'max jump',max(math.dist(a,b) for a,b in zip(co,co[1:])))
def side(p):
    d=L.project(p);a,b=L.interpolate(max(0,d-15)),L.interpolate(min(L.length,d+15))
    c=(b.x-a.x)*(p.y-a.y)-(b.y-a.y)*(p.x-a.x);return (1 if c>0 else -1),d,L.distance(p)
bx=L.buffer(6000).bounds
def rd(path):
    r=shapefile.Reader(path,encoding='latin-1',encodingErrors='replace')
    for s in r.iterShapeRecords():
        if s.shape.shapeType==0 or not s.shape.points: continue
        x,y=T(*s.shape.points[0][:2])
        if bx[0]<x<bx[2] and bx[1]<y<bx[3]: yield Point(x,y),s.record.as_dict()
H=[(p,r,*side(p)) for p,r in rd(TMP+'/habitation/Habitation.shp')]
A=[(p,r,*side(p)) for p,r in rd(TMP+'/facilities/Odisha/Facilities.shp')]
end=lambda d:100<d<L.length-100
def kind(s):
    s=s.lower()
    if re.search(r'primary|middle|u\.?p\.?s|anganwadi',s):return None
    if re.search(r'college|iti\b|degree|\+2',s):return 'college'
    if re.search(r'high|secondary|h\.?s\b',s):return 'high school'
    if re.search(r'phc|chc|health|hospital|dispens|medical',s):return 'health'
    if re.search(r'market|mandi|haat|hat\b',s):return 'market'
    if re.search(r'bus',s):return 'bus stop'
D={}
for a in A:
    k=kind(str(a[1]['FAC_DESC']))
    if k:D.setdefault(k,[]).append(a)
print('in box',len(H),len(A),{k:len(v) for k,v in D.items()})

import difflib
def dd(h):
    out=[]
    for x in sorted(h,key=lambda x:(-x[1]['TOT_POPULA'],x[1]['HAB_ID'])):
        if any(y[1]['TOT_POPULA']==x[1]['TOT_POPULA'] and y[0].distance(x[0])<1500 and difflib.SequenceMatcher(None,y[1]['HAB_NAME'].lower(),x[1]['HAB_NAME'].lower()).ratio()>=.7 for y in out): continue
        out.append(x)
    return out
raw=[x for x in H if x[4]<=1000 and end(x[3])];h=dd(raw)
pop=sum(x[1]['TOT_POPULA'] for x in h);print('raw',len(raw),sum(x[1]['TOT_POPULA'] for x in raw),'dedup',len(h),pop)
anyx=set();
for k,v in D.items():
    row=[]
    for mx in(2000,3000,5000):
        near=acr=0;pp=0
        for x in h:
            m=min(v,key=lambda a:a[0].distance(x[0]));d=m[0].distance(x[0])
            if d<=mx:
                near+=1
                if m[2]!=x[2]: acr+=1;pp+=x[1]['TOT_POPULA'];(mx==3000) and anyx.add(x[1]['HAB_ID'])
        row.append(f'<= {mx/1000:.0f} km: {acr} of {near} across, {pp} people')
    print(k,'|',' | '.join(row))
hh=[x for x in h if x[1]['HAB_ID'] in anyx];print('any of five across within 3 km',len(hh),sum(x[1]['TOT_POPULA'] for x in hh))
# fragility: settlement point shift 100 m
import random;random.seed(1);v=D['high school'];res=[]
for _ in range(200):
    c=0
    for x in h:
        p=Point(x[0].x+random.gauss(0,100),x[0].y+random.gauss(0,100));m=min(v,key=lambda a:a[0].distance(p))
        c+= m[0].distance(p)<=3000 and m[2]!=side(p)[0]
    res.append(c)
res.sort();print('HS<=3km across with 100 m noise, 5-95%',res[10],res[189])
