#!/usr/bin/env python3
"""usage: python3 merge_zones.py <zones.json> <new_zones.json> [<parent-city-ids-file-or-cities.json>]
Merges new zones into zones.json (same id replaces; order preserved, new appended). Refuses (exit 1, file untouched) if
any new zone is invalid (same checks as export_zones.py), has a duplicate id inside new_zones.json, the result would
exceed 2.5 MB, or a zone's parent is not a built-in city id (when cities.json is given: path to
app/src/main/assets/cities.json, or the list in ../known_cities.json).
The file is written atomically (temp file + rename), so a crash never leaves a half-written zones.json."""
import sys, json, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate import zones_errors, load_known, MAX_BYTES


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(2)
    base_path = sys.argv[1]
    base, new = load(base_path), load(sys.argv[2])
    known = load_known(sys.argv[3]) if len(sys.argv) > 3 else None
    if not (isinstance(new, dict) and new.get('version') == 1 and isinstance(new.get('zones'), list)):
        print("new file must be {\"version\":1,\"zones\":[...]}"); sys.exit(1)
    bad = zones_errors(new['zones'], known)
    if bad:
        print("INVALID:", bad); sys.exit(1)
    ids = {z['id']: i for i, z in enumerate(base['zones'])}
    for z in new['zones']:
        if z['id'] in ids: base['zones'][ids[z['id']]] = z
        else: base['zones'].append(z)
    bad = zones_errors(base['zones'], known)
    if bad:
        print("result INVALID:", bad); sys.exit(1)
    txt = json.dumps(base, ensure_ascii=False, separators=(',', ':'))
    if len(txt.encode()) > MAX_BYTES:
        print("too big"); sys.exit(1)
    d = os.path.dirname(os.path.abspath(base_path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix='.zones-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(txt); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, base_path)
    except BaseException:
        if os.path.exists(tmp): os.unlink(tmp)
        raise
    print("zones now:", len(base['zones']))


main()
