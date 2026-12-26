"""Clean counts from the NH-2 crash file. No installs. Run: python checks/nh2_crash_counts.py"""
import csv, os, re
from collections import Counter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = list(csv.DictReader(open(R + '/data/raw/nhai_two_highways.csv', encoding='latin-1')))
def km(s):
    s = s.strip(); m = re.match(r'^(\d+)\+(\d+)$', s)
    try: v = int(m[1]) + int(m[2].ljust(3, '0')) / 1000 if m else float(s)
    except ValueError: return None
    return v / 1000 if v > 10000 else v
K = [c for c in rows[0] if c not in ('Sl No', 'Accident_Index')]
seen, out = set(), []
for r in rows:
    k = km(r['Accident_Location_A_Chainage_km'])
    if k is None or not 398 <= k <= 522: continue
    r['km'] = k; t = tuple(r[c] for c in K)
    if t in seen: continue
    seen.add(t); out.append(r)
veh = lambda r: [r[f'Vehicle_Type_Involved_J_V{i}'].strip() for i in range(1, 5)]
nat = lambda r: [r[f'Nature_of_Accident_B{i}'].strip().lower() for i in (1, 2, 3)]
print('rows', len(rows), 'NH-2 rows after exact duplicates removed', len(out))
for n, p in (('pedestrian', [r for r in out if '9' in veh(r) or '7b' in nat(r)]), ('two-wheeler', [r for r in out if '6' in veh(r)])):
    print(n, len(p), 'deaths', sum(int(r['Number_of_Casualties_Fatel'] or 0) for r in p), '500 m segments', len({int((r['km'] - 398) * 2) for r in p}),
          'rural', sum(r['Accident_Location_A'].strip() == '2' for r in p), 'by 10 km', sorted(Counter(int(r['km'] // 10 * 10) for r in p).items()))
print('wrong-side (7e)', sum('7e' in nat(r) for r in out))
