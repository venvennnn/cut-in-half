#!/usr/bin/env python3
"""Run on a laptop:  python fetch_roads.py     (Python 3.8+, no installs)
Downloads highways, side roads, crossings and nearby places from OpenStreetMap for
NH-16 (Odisha) and NH-2/NH-19 (Barwa-Adda to Panagarh). Makes roads.zip.
If it stops or some tiles fail, run it again: finished tiles are kept."""
import json,os,ssl,sys,time,zipfile,urllib.request,urllib.parse
os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('tiles',exist_ok=True)
try:
    import certifi; CTX=ssl.create_default_context(cafile=certifi.where())
except ImportError: CTX=ssl.create_default_context()
S=os.environ.get('OVERPASS','https://overpass-api.de/api/interpreter,https://overpass.kumi.systems/api/interpreter,https://overpass.private.coffee/api/interpreter').split(',')
WAIT=float(os.environ.get('WAIT','3'))
def tiles(name,ref,s,w,n,e,d=0.5):
    out=[];y=s
    while y<n-1e-9:
        x=w
        while x<e-1e-9: out.append((name,ref,round(y,3),round(x,3),round(min(y+d,n),3),round(min(x+d,e),3)));x+=d
        y+=d
    return out
# NH-2 first: it is the test that decides whether the idea holds up
T=tiles('nh2','2|19',23.35,86.3,23.95,87.6)+tiles('nh16','16',19.0,84.5,22.0,87.7)
def query(ref,s,w,n,e):
    b=f'({s},{w},{n},{e})'
    return f'''[out:json][timeout:170];
way{b}["highway"~"^(motorway|trunk|primary)$"]["ref"~"(^|;) ?(NH)?[ -]?({ref})($|;)"]->.h;
.h out geom;
way(around.h:60)["highway"]["highway"!~"^(proposed|construction)$"]->.near; (.near; - .h;); out geom;
(node(around.h:120)["highway"~"^(crossing|traffic_signals|bus_stop)$"];
 node(around.h:120)["crossing"];
 way(around.h:120)["highway"~"^(footway|path|steps|pedestrian)$"];); out geom;
(nwr(around.h:1500)["amenity"~"^(school|college|hospital|clinic|marketplace|bus_station)$"];
 node(around.h:1500)["place"~"^(village|hamlet|suburb|neighbourhood|town)$"];); out center;'''
bad=[]
for i,(name,ref,s,w,n,e) in enumerate(T,1):
    f=f'tiles/{name}_{s}_{w}.json'
    if os.path.exists(f): continue
    print(f'{i}/{len(T)} {name}',end=' ',flush=True); ok=False
    for k in range(4):
        try:
            time.sleep(WAIT*(1+2*k))
            r=urllib.request.Request(S[k%len(S)],data=urllib.parse.urlencode({'data':query(ref,s,w,n,e)}).encode(),headers={'User-Agent':'HighwaySplit/0.1 (road safety hackathon; one-off run)'})
            j=json.loads(urllib.request.urlopen(r,timeout=200,context=CTX if S[k%len(S)].startswith('https') else None).read().decode('utf-8'))
            if 'error' in j.get('remark','').lower(): raise RuntimeError(j['remark'][:80])
            j['tile']=[name,s,w,n,e]
            with open(f+'.tmp','w',encoding='utf-8') as o: json.dump(j,o)
            os.replace(f+'.tmp',f); print(len(j['elements']),'items'); ok=True; break
        except Exception as x: print('retry:',str(x)[:70],end=' ',flush=True)
    if not ok: bad.append(f); print('FAILED')
fs=sorted(x for x in os.listdir('tiles') if x.endswith('.json'))
json.dump({'run_at':time.strftime('%Y-%m-%d %H:%M %z'),'tiles_expected':len(T),'tiles_ok':len(fs),'failed':bad},open('info.json','w'))
with zipfile.ZipFile('roads.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.write('info.json')
    for x in fs: z.write('tiles/'+x)
print(f'\n{len(fs)} of {len(T)} tiles saved. '+('Run it once more to retry the failed ones, then send roads.zip.' if bad else 'DONE. Send me roads.zip.'))
