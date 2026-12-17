#!/usr/bin/env python3
"""Which demand cells were already handled, without publishing where they are.

zones_handled.json stores each cell only as HMAC-SHA256(key, cell) with its outcome and date. Without the key
nobody can tell which locations are in it. The key comes from the environment variable ZONES_STATE_KEY
(64 hex chars, held by the scheduled task; never write it in files, commits or messages).

usage (run from the repo root or pass --file):
  ZONES_STATE_KEY=... python3 zones-tools/handled.py filter < zonereq.json   # prints the Worker JSON with handled cells removed
  ZONES_STATE_KEY=... python3 zones-tools/handled.py has "12.34,56.78"      # exit 0 = handled, 1 = not handled
  ZONES_STATE_KEY=... python3 zones-tools/handled.py add "12.34,56.78" published|skipped|pending
"""
import sys, os, json, hmac, hashlib, datetime, tempfile

OUTCOMES = ('published', 'skipped', 'pending')


def key():
    k = os.environ.get('ZONES_STATE_KEY', '').strip()
    try:
        b = bytes.fromhex(k)
    except ValueError:
        b = b''
    if len(b) < 32:
        print("ZONES_STATE_KEY is missing or invalid (need 64 hex chars). Stop: do not process cells without it.",
              file=sys.stderr)
        sys.exit(3)
    return b


def norm(cell):
    return ','.join(p.strip() for p in str(cell).split(','))


def tag(k, cell):
    return hmac.new(k, norm(cell).encode(), hashlib.sha256).hexdigest()


def load(path):
    if not os.path.exists(path):
        return {"version": 1, "handled": {}}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(path, d):
    txt = json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + '\n'
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)), prefix='.handled-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(txt)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp): os.unlink(tmp)
        raise


def main(argv):
    path = 'zones_handled.json'
    if '--file' in argv:
        i = argv.index('--file'); path = argv[i + 1]; del argv[i:i + 2]
    if len(argv) < 2 or argv[1] not in ('filter', 'has', 'add'):
        print(__doc__); sys.exit(2)
    k = key(); d = load(path); h = d['handled']
    cmd = argv[1]
    if cmd == 'filter':
        req = json.load(sys.stdin)
        req['cells'] = [c for c in req.get('cells', []) if tag(k, c['cell']) not in h]
        json.dump(req, sys.stdout, ensure_ascii=False); print()
    elif cmd == 'has':
        sys.exit(0 if tag(k, argv[2]) in h else 1)
    elif cmd == 'add':
        outcome = argv[3] if len(argv) > 3 else ''
        if outcome not in OUTCOMES:
            print("outcome must be one of", OUTCOMES, file=sys.stderr); sys.exit(2)
        h[tag(k, argv[2])] = {"outcome": outcome, "date": datetime.date.today().isoformat()}
        save(path, d)
        print("ok", outcome)


if __name__ == '__main__':
    main(list(sys.argv))
