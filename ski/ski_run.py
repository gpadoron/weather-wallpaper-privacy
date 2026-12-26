"""One run: makes the world file and puts it on our server. Started 4 times a day in the cloud (GitHub Actions, .github/workflows/ski.yml); a computer of ours is the reserve.
   python ski_run.py --make          only makes out/snow.bin and out/day.bin, sends nothing
   python ski_run.py                 makes it, sends it, reads it back
   python ski_run.py --reserve 1.4   the same, but only when the server still lacks a forecast that has been there for 1.4 hours: the cloud comes first. Without the cloud it goes on 4 times a day
   python ski_run.py --cloud         in GitHub Actions: no config.json and no key, GitHub itself signs who is asking; ends at once when there is nothing newer
   python ski_run.py --cloud --check   only says whether there is something to do (work=yes / work=no in $GITHUB_OUTPUT), needs nothing installed
   python ski_run.py --config <path>
On a computer the machine name, key file and address come from the config.json that the city queue already has; the key itself is read from its file and never shown.
The snow doesn't depend on the wind: when the wind or the cloud can't be read, day.bin is made and sent without them (255 = not known) and the run says WARNING; the next run finds them missing and tries again. When day.bin can't be made at all, snow.bin is sent alone and the run ends with code 1.
When something else fails: up to 3 tries, 10 minutes apart; then the run ends with code 1 and the file that is on the server stays. The phones say how old it is after 24 hours and show no amounts after 72.
Two runs at the same time do no harm: the server keeps the file of the newer model run and answers 409 to an older one.
work/ski.log says what happened, work/state.json when it last went well."""
import gzip, json, os, struct, subprocess, sys, time, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(H, 'work'); OUT = os.path.join(W, 'out'); os.makedirs(W, exist_ok=True)
FLAGS = 'https://raw.githubusercontent.com/gpadoron/weather-wallpaper-privacy/main/flags.json'; WAIT = int(os.environ.get('SKI_WAIT', 600)); CLOUD = '--cloud' in sys.argv
FILES = ('snow.bin', 'day.bin')      # each is out/<name> and /v1/ski/<name>. After gunzip: model run (u32) at byte 8, made (u32) at byte 12. The snow is made and sent first; day.bin comes from the same run, or not at all
MODELS = ('ecmwf_ifs', 'ncep_gfs013'); META = os.environ.get('SKI_META', 'https://openmeteo.s3.amazonaws.com/data/{}/static/meta.json')
def log(*a):
    s = time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(map(str, a)).encode('ascii', 'replace').decode(); print(s, flush=True); p = os.path.join(W, 'ski.log')
    if os.path.exists(p) and os.path.getsize(p) > 1_000_000: os.replace(p, p + '.old')
    with open(p, 'a', encoding='utf-8') as f: f.write(s + '\n')
def state(**k):
    p = os.path.join(W, 'state.json'); d = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}; d.update(k); open(p + '.tmp', 'w', encoding='utf-8').write(json.dumps(d)); os.replace(p + '.tmp', p); return d
def warn(*a):
    log('WARNING', *a)
    if os.environ.get('GITHUB_ACTIONS'): print('::warning title=ski file::' + ' '.join(map(str, a)).encode('ascii', 'replace').decode().replace('%', '%25').replace('\r', ' ').replace('\n', ' '), flush=True)
def tries(what, f):
    for n in range(3):
        try: return f()
        except Exception as e:
            log(what, 'failed', f'({n + 1} of 3):', str(e)[-300:].replace('\n', ' '))
            if n == 2: raise SystemExit(1)
            time.sleep(WAIT)
def make():
    """-> what snow_meta.json says; day_bytes is in it only when day.bin was made too"""
    t = time.time(); why = ''
    try:
        r = subprocess.run([sys.executable, os.path.join(H, 'ski_daily.py'), OUT], capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1'}, timeout=1800)
        if r.returncode: why = (r.stderr.strip() or f'no message, code {r.returncode}').splitlines()[-1]
    except subprocess.TimeoutExpired: why = 'not done after 30 minutes'
    p = os.path.join(OUT, 'snow_meta.json'); m = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    if m.get('made', 0) < t - 5: raise RuntimeError(why or 'the file is not a new one')          # ski_daily.py writes it only after a good snow.bin
    log('made', m['bytes'], 'bytes' + (f" and {m['day_bytes']}" if 'day_bytes' in m else ''), 'in', round(time.time() - t), 's, model run', time.strftime('%d.%m %H UTC', time.gmtime(m['run'])), 'sha256', m['sha256'])
    if 'day_bytes' not in m: warn('day.bin was not made, the snow goes alone:', (why or 'no message')[-300:])
    for k, v in m.get('missing', {}).items(): warn('day.bin is without', k + ':', v)
    return m
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'outside-ski/1'}), timeout=60).read()
def where():
    """-> address of the server, key of the app (the same in every phone), who we are"""
    from ski_publish import by_github, by_key
    if CLOUD: c = {'url': os.environ.get('SKI_URL'), 'api_key': os.environ.get('SKI_APP_KEY')}
    else: a = sys.argv; p = a[a.index('--config') + 1] if '--config' in a else os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'OutsideCityQ', 'config.json'); c = json.load(open(p, encoding='utf-8-sig'))
    f = {} if c.get('url') and c.get('api_key') else json.loads(get(FLAGS))['reports']
    return (c.get('url') or f['url']).split('/v1/')[0].rstrip('/'), c.get('api_key') or f['key'], by_github if CLOUD else by_key(open(c['key_file'], encoding='utf-8').read().strip(), c['machine'])
def without(raw):
    """What is not known anywhere in a day.bin. Head 24 bytes; per resort 8, three heights of 6 x 10 (snow, low, high, wind, gust, rain), sky 10"""
    n = 198; R = range(24, len(raw), n); no = lambda k, c: all(raw[i + k:i + k + c] == b'\xff' * c for i in R)
    return [w for w, x in (('wind', all(no(8 + 60 * h + 30, 20) for h in range(3))), ('sky', no(188, 10))) if x]
def needed(reserve):
    """Is there something to do? When that can't be found out: yes."""
    from ski_publish import Answer, ask, head
    try:
        base, api, _ = where(); got = []; no = []
        for n in FILES:
            try:
                raw = gzip.decompress(ask(f'{base}/v1/ski/{n}', head(api))); got.append(struct.unpack_from('<I', raw, 8)[0])
                if raw[4] == 2: no = without(raw)
            except Answer as e:
                if e.code == 404: log(n, 'is not on the server yet'); return True
                raise
        run = min(got); M = [json.loads(get(META.format(m))) for m in MODELS]; new = min(m['last_run_initialisation_time'] for m in M); f = lambda t: time.strftime('%d.%m %H UTC', time.gmtime(t))
        if run >= new and no: log('something to do: day.bin on the server is without', ' and '.join(no)); return True
        if run >= new: log('nothing to do: the server has the newest model run,', f(run)); return False
        if reserve is not None and time.time() - max(m['last_run_availability_time'] for m in M) < reserve * 3600 and run >= new - 6 * 3600: log('nothing to do yet: the model run', f(new), 'is new, the cloud comes first'); return False
        log('something to do: the server has model run', f(run) + ',', 'there is', f(new)); return True
    except Exception as e: log('could not compare with the server, so this run does the work:', str(e)[-200:].replace('\n', ' ')); return True
def send(files):
    from ski_publish import publish
    base, api, who = where(); say = {'same': 'published, read back the same', 'edge': 'published; the edge still gives the file before (up to 10 minutes)', 'newer': 'the server has a newer file already and kept it'}
    for n in files: log(n, say[publish(open(os.path.join(OUT, n), 'rb').read(), f'{base}/v1/ski/{n}', api, who)])
def main():
    a = sys.argv; reserve = float(a[a.index('--reserve') + 1]) if '--reserve' in a else None
    if '--check' in a:
        w = needed(reserve)
        if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'], 'a').write(f'work={"yes" if w else "no"}\n')
        return
    L = os.path.join(W, 'lock')
    if os.path.exists(L) and time.time() - os.path.getmtime(L) < 2 * 3600: log('another run is still working, this one ends'); return
    open(L, 'w').close(); part = False
    try:
        if '--make' not in a and (CLOUD or reserve is not None) and not needed(reserve): state(checked=int(time.time()), fails=0); return
        m = tries('making', make)
        if '--make' not in a:
            tries('publishing', lambda: send(FILES[:1])); state(ok=int(time.time()), run=m['run'], sha256=m['sha256'], fails=0)       # the snow by itself, so that nothing about day.bin can hold it up
            if 'day_bytes' in m: part = True; tries('publishing', lambda: send(FILES[1:])); part = False; state(day_ok=int(time.time()))
        if 'day_bytes' not in m: part = True; raise SystemExit(1)
    except SystemExit as e:
        if part: log('RUN FAILED in part: snow.bin is fine, day.bin on the server stays as it was'); state(day_failed=int(time.time()))
        elif e.code: d = state(); log('RUN FAILED', state(fails=d.get('fails', 0) + 1, failed=int(time.time()))['fails'], 'in a row; the file on the server stays as it was')
        raise
    finally: os.remove(L)
if __name__ == '__main__': main()
