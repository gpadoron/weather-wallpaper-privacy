#!/usr/bin/env python3
"""Export drawn sites to zone JSON and validate them.

usage: python3 export_zones.py <sites_module.py> <out.json> [--preview prefix]
The module does `from lib import *` and defines sites with @site(...) (see example_wave4.py).
Output: {"version":1,"zones":[...]} ready to merge into ../zones.json (same id = replace).
Validation (exit 1 on failure): see validate.py - half-width <= 180, ops count 1..4000, radius 30..20000,
lat/lon range, id is "z-" + [a-z0-9][a-z0-9_-]* (64 chars max in total), no duplicate ids.
"""
import sys, json, importlib.util, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import Cv
from validate import zones_errors


def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(2)
    mod_path, out = sys.argv[1], sys.argv[2]
    del lib.SITES[:]   # start clean even if lib was already imported
    spec = importlib.util.spec_from_file_location("sites_mod", mod_path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    zones = []
    for s in lib.SITES:
        c = Cv(s['k']); s['f'](c)
        c2 = c.clear2(); ops = c.out()
        zones.append(dict(id=s['id'], parent=s['parent'], he=s['he'], en=s['en'], lat=s['lat'], lon=s['lon'],
                          radiusM=s['rad'], prio=0, clear2=c2, lm={"x": 0, "ops": []}, clear=[], signAt=None,
                          lm2={"x": 0, "ops": ops}))
    bad = zones_errors(zones)
    if bad:
        print("INVALID:", bad); sys.exit(1)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({"version": 1, "zones": zones}, f, ensure_ascii=False, separators=(',', ':'))
    print("ok", len(zones), "zones ->", out)
    if '--preview' in sys.argv:
        import preview
        pre = sys.argv[sys.argv.index('--preview') + 1]
        preview.render(lib.SITES, pre)   # writes pre + ".html"; then: python3 shot.py <abs html> <png> 1900
        print("preview html:", pre + ".html")


main()
