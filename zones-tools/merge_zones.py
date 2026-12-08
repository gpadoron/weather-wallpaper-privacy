#!/usr/bin/env python3
"""usage: python3 merge_zones.py <zones.json> <new_zones.json> [<parent-city-ids-file-or-cities.json>]
Merges new zones into zones.json (same id replaces; order preserved, new appended). Refuses if the file would exceed 2.5 MB
or a zone's parent is not a built-in city id (when cities.json is given: path to app/src/main/assets/cities.json, or the list
in ../known_cities.json)."""
import sys, json
base = json.load(open(sys.argv[1], encoding='utf-8')); new = json.load(open(sys.argv[2], encoding='utf-8'))
known = None
if len(sys.argv) > 3:
    k = json.load(open(sys.argv[3], encoding='utf-8'))
    known = set(k if isinstance(k, list) else [c['id'] for c in k['cities']])
ids = {z['id']: i for i, z in enumerate(base['zones'])}
for z in new['zones']:
    if known is not None and z['parent'] not in known:
        print("unknown parent", z['id'], z['parent']); sys.exit(1)
    if z['id'] in ids: base['zones'][ids[z['id']]] = z
    else: base['zones'].append(z)
txt = json.dumps(base, ensure_ascii=False, separators=(',', ':'))
if len(txt.encode()) > 2_500_000: print("too big"); sys.exit(1)
open(sys.argv[1], 'w', encoding='utf-8').write(txt)
print("zones now:", len(base['zones']))
