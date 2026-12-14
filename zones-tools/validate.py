"""Shared zone validation, used by export_zones.py and merge_zones.py."""
import re

ID_RE = re.compile(r'^z-[a-z0-9][a-z0-9_-]{0,61}$')   # 64 chars max in total, must start with "z-"
KEYS = ('id', 'parent', 'he', 'en', 'lat', 'lon', 'radiusM', 'prio', 'clear2', 'lm', 'clear', 'signAt', 'lm2')
MAX_BYTES = 2_500_000


def zone_errors(z, known=None):
    """Return a list of problems with one zone object (empty list = valid)."""
    if not isinstance(z, dict):
        return ['not an object']
    zid = z.get('id', '?')
    bad = []
    missing = [k for k in KEYS if k not in z]
    extra = [k for k in z if k not in KEYS]
    if missing: bad.append('missing keys %s' % missing)
    if extra: bad.append('unknown keys %s' % extra)
    if missing:
        return bad
    if not isinstance(zid, str) or not ID_RE.match(zid): bad.append('id')
    if known is not None and z['parent'] not in known: bad.append('unknown parent %r' % z['parent'])
    c2 = z['clear2']
    # clear2 = one or more groups of 5 numbers [cx, half-width, height, anchor, 100]
    if not (isinstance(c2, list) and c2 and len(c2) % 5 == 0): bad.append('clear2 shape')
    else:
        for hw in c2[1::5]:
            if hw > 180: bad.append('half-width %d > 180 (lower k)' % hw)
    ops = (z['lm2'] or {}).get('ops') if isinstance(z['lm2'], dict) else None
    if not isinstance(ops, list) or not (1 <= len(ops) <= 4000):
        bad.append('ops %s' % (len(ops) if isinstance(ops, list) else 'missing'))
    if not (isinstance(z['radiusM'], (int, float)) and 30 <= z['radiusM'] <= 20000): bad.append('radius')
    if not (isinstance(z['lat'], (int, float)) and isinstance(z['lon'], (int, float))
            and -85 <= z['lat'] <= 85 and -180 <= z['lon'] <= 180): bad.append('lat/lon')
    return bad


def zones_errors(zones, known=None):
    """Validate a list of zones, including duplicate ids. Returns [(id, problem), ...]."""
    bad, seen = [], set()
    for z in zones:
        zid = z.get('id', '?') if isinstance(z, dict) else '?'
        for p in zone_errors(z, known):
            bad.append((zid, p))
        if zid in seen: bad.append((zid, 'duplicate id'))
        seen.add(zid)
    return bad


def load_known(path):
    import json
    with open(path, encoding='utf-8') as f:
        k = json.load(f)
    return set(k if isinstance(k, list) else [c['id'] for c in k['cities']])
