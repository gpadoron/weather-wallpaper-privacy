#!/usr/bin/env python3
"""Export drawn sites to zone JSON and validate them.

usage: python3 export_zones.py <sites_module.py> <out.json> [--preview prefix]
The module does `from lib import *` and defines sites with @site(...) (see example_wave4.py).
Output: {"version":1,"zones":[...]} ready to merge into ../zones.json (same id = replace).
Validation (exit 1 on failure): half-width <= 180, ops count 1..4000, radius 30..20000,
lat/lon range, id matches ^[a-z0-9][a-z0-9_-]{0,63}$ and starts with "z-".
"""
import sys, json, re, importlib.util, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import Cv

def main():
    mod_path, out = sys.argv[1], sys.argv[2]
    spec = importlib.util.spec_from_file_location("sites_mod", mod_path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    zones, bad = [], []
    for s in lib.SITES:
        c = Cv(s['k']); s['f'](c)
        c2 = c.clear2(); ops = c.out()
        z = dict(id=s['id'], parent=s['parent'], he=s['he'], en=s['en'], lat=s['lat'], lon=s['lon'],
                 radiusM=s['rad'], prio=0, clear2=c2, lm={"x": 0, "ops": []}, clear=[], signAt=None,
                 lm2={"x": 0, "ops": ops})
        if not re.match(r'^z-[a-z0-9][a-z0-9_-]{0,61}$', z['id']): bad.append((z['id'], 'id'))
        if c2[1] > 180: bad.append((z['id'], 'half-width %d > 180 (lower k)' % c2[1]))
        if not (1 <= len(ops) <= 4000): bad.append((z['id'], 'ops %d' % len(ops)))
        if not (30 <= z['radiusM'] <= 20000): bad.append((z['id'], 'radius'))
        if not (-85 <= z['lat'] <= 85 and -180 <= z['lon'] <= 180): bad.append((z['id'], 'lat/lon'))
        zones.append(z)
    if bad:
        print("INVALID:", bad); sys.exit(1)
    json.dump({"version": 1, "zones": zones}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print("ok", len(zones), "zones ->", out)
    if '--preview' in sys.argv:
        import preview
        pre = sys.argv[sys.argv.index('--preview') + 1]
        preview.render(lib.SITES, pre)   # writes pre + ".html"; then: python3 shot.py <abs html> <png> 1900
        print("preview html:", pre + ".html")

main()
