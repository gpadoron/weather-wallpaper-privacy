"""The one file every phone reads: snow.bin (gzip). Run 4 times a day.   python ski_daily.py out/   ->  out/snow.bin  out/snow_meta.json
All resorts, 3 heights, 10 local days from yesterday (UTC) on, mean of ECMWF 9 km and GFS 13 km, plus the snow of the season so far at the middle height.
The phone keeps the days that are still ahead. Nothing is written when a check fails: the old file stays where it is and the phone says how old it is.

snow.bin before gzip, little endian:
  'OSKI' u8 version=1 u8 days=10 u16 resorts u32 model run (epoch s) u32 made (epoch s) i32 first day (days since 1970-01-01) u32 0
  per resort, sorted by id: u32 id (FNV-1a 32 of the key) u16 season so far cm (65535 = not known) u16 0, then for each height base, middle, top:
  days x u8 snow code, days x i8 lowest temperature, days x i8 highest temperature.   -128 = not known.   snow code: 0..100 = tenths of a cm, 101..254 = code-90 cm, 255 = not known"""
import asyncio, gzip, hashlib, json, os, struct, sys, time, numpy as np, pandas as pd
from ski_core import *
from ski_season import fill, now_chunk, chunks, RS as RS0
DAYS = 10; HEAD = '<4sBBHIIiI'
def fnv(s):
    h = 0x811c9dc5
    for b in s.encode(): h = (h ^ b) * 0x01000193 & 0xffffffff
    return h
def code(cm): return np.where(np.isnan(cm), 255, np.where(cm < 10.05, np.round(np.nan_to_num(cm) * 10), np.clip(np.round(np.nan_to_num(cm)) + 90, 101, 254))).astype('u1')
def mid(a): return np.concatenate([a[..., :1], (a[..., 1:] + a[..., :-1]) / 2], -1)      # hourly rain is the sum of the hour before, so the mean of both ends

def point(shape, u):
    """one grid point in a file of (points, hours), (1, points, hours) or (rows, columns, hours)"""
    if len(shape) == 2: return (slice(u, u + 1),)
    i, j = divmod(u, shape[1]); return slice(i, i + 1), slice(j, j + 1)

async def model(b, m, step, idx, base, vs):
    """hours from `base` for DAYS+1 days at the unique points idx"""
    t0 = int(base.timestamp()); n = (DAYS + 1) * 24; U, inv = np.unique(idx, return_inverse=True); out = {}
    meta = json.loads(await b.fs._cat_file(f'openmeteo/data/{m}/static/meta.json')); hour = np.arange(n) + t0 // 3600; ks = np.unique(hour // step)
    for v in vs:
        a = np.full((len(U), n), np.nan)
        for k in ks:
            try: r = await b.open(f'data/{m}/{v}/chunk_{k}.om')
            except FileNotFoundError: continue
            w = np.where(hour // step == k)[0]; s = slice(int(hour[w[0]] - k * step), int(hour[w[-1]] - k * step) + 1)
            x = np.stack(await asyncio.gather(*[b.read(r, point(r.shape, int(u)) + (s,)) for u in U])); a[:, w] = x
        out[v] = a
    return meta, out, inv.reshape(idx.shape)

async def main(out):
    t0 = time.time(); H = heights(RS0); Z = np.load(os.path.join(HERE, 'cells.npz')); now = pd.Timestamp.now(tz='UTC').tz_localize(None); base = now.floor('D') - pd.Timedelta(days=1)
    lon = np.array([r['lo'] for r in RS0]); south = np.array([r['la'] < 0 for r in RS0]); shift = np.round(lon / 15).astype(int); M = []; runs = []
    async with Bucket() as b:
        for m, step, idx, z, vs in (('ecmwf_ifs', 504, Z['ei'], Z['ez'], ('precipitation', 'temperature_2m', 'dew_point_2m')), ('ncep_gfs013', 481, Z['gi'][..., 0] * 3072 + Z['gi'][..., 1], Z['gz'], ('precipitation', 'temperature_2m', 'relative_humidity_2m'))):
            # local day of a resort = UTC hour + shift; read from one day before the first local day
            meta, D, inv = await model(b, m, step, idx, base - pd.Timedelta(days=0), vs); runs.append(meta['last_run_initialisation_time'])
            dT = (-.0065 * (H - z))[..., None]; P = D['precipitation'][inv]; T = D['temperature_2m'][inv] + dT; Tm = mid(T)
            W = wet_td(Tm, mid(np.minimum(D['dew_point_2m'][inv] + .8 * dT, T))) if 'dew_point_2m' in D else wet_rh(Tm, mid(D['relative_humidity_2m'][inv]))
            s = P * snow_part(W) * cm_per_mm(np.nan_to_num(Tm)); h = np.arange(s.shape[-1]); o = np.full((len(RS0), 3, DAYS, 3), np.nan)
            for d in range(DAYS):
                # hour index i covers i-1..i UTC; local day d: d*24 < i+shift <= (d+1)*24.   what lies before the first hour is a day that is over
                k = (h[None] + shift[:, None] > d * 24) & (h[None] + shift[:, None] <= (d + 1) * 24); k = k[:, None, :]; full = (np.where(k, np.isfinite(s) & np.isfinite(T), True)).all(-1) & (k.sum(-1) >= (12 if d == 0 else 23))
                o[:, :, d, 0] = np.where(full, np.where(k, np.nan_to_num(s), 0).sum(-1), np.nan); o[:, :, d, 1] = np.where(full, np.where(k, np.nan_to_num(T, nan=99), 99).min(-1), np.nan); o[:, :, d, 2] = np.where(full, np.where(k, np.nan_to_num(T, nan=-99), -99).max(-1), np.nan)
            M.append(o); print(m, 'run', pd.Timestamp(runs[-1], unit='s'), 'days with data', np.isfinite(o[:, 1, :, 0]).mean(0).round(2).tolist(), b.reads, 'reads', round(time.time() - t0), 's', flush=True)
        # one model alone is still a forecast (its last days); both: the mean
        with np.errstate(all='ignore'): X = np.where(np.isnan(M[0]), M[1], np.where(np.isnan(M[1]), M[0], (M[0] + M[1]) / 2))
        # season so far, from 1 September (south: 1 March) to yesterday
        nw = now_chunk(now); y = now.year; a = pd.Timestamp(y if now.month >= 9 else y - 1, 9, 1); c = pd.Timestamp(y if now.month >= 3 else y - 1, 3, 1); first = now_chunk(min(a, c)); k0 = nw - (now.timestamp() - nw * 504 * 3600 < 2 * 86400)   # a file is kept only two days after its end, when no newer run changes it any more
        old = await fill(chunks(first, k0 - 1), b); cur = await fill(chunks(k0, nw), b, keep=False)
        for k in range(k0, nw + 1): os.remove(os.path.join(HERE, 'cache', f'd_chunk_{k}.npz'))
        old.update(cur); F = pd.concat([pd.DataFrame(old[f].T, index=pd.date_range(t, periods=old[f].shape[1])) for f, t in chunks(first, nw)]); F = F[F.index < now.floor('D')]
        so = np.where(south, F[F.index >= c].sum().values, F[F.index >= a].sum().values)
    # checks
    ok = np.isfinite(X[:, :, 1:9, 0]).mean(); assert ok > .99, f'only {ok:.3f} of the values'
    age = (time.time() - max(runs)) / 3600; assert age < 24, f'newest run is {age:.0f} h old'
    assert 0 <= np.nanmin(X[..., 0]) and np.nanmax(X[..., 0]) < 300 and np.nanmin(X[..., 1]) > -75 and np.nanmax(X[..., 2]) < 55, 'values out of range'
    assert np.nanmax(np.nansum(X[:, 1, :8, 0], -1)) > 5, 'no snow anywhere on earth'
    ids = [fnv(r['k']) for r in RS0]; assert len(set(ids)) == len(ids), 'two resorts with one id'
    raw = bytearray(struct.pack(HEAD, b'OSKI', 1, DAYS, len(RS0), min(runs), int(time.time()), int(base.timestamp()) // 86400, 0)); t8 = lambda v: np.where(np.isnan(v), -128, np.clip(np.round(np.nan_to_num(v)), -127, 127)).astype('i1')
    for i in np.argsort(ids):
        raw += struct.pack('<IHH', ids[i], int(min(65534, round(so[i]))), 0)
        for h in range(3): raw += code(X[i, h, :, 0]).tobytes() + t8(X[i, h, :, 1]).tobytes() + t8(X[i, h, :, 2]).tobytes()
    gz = gzip.compress(bytes(raw), 9, mtime=0); os.makedirs(out, exist_ok=True)
    for n, d in (('snow.bin', gz), ('snow_meta.json', json.dumps(dict(v=1, run=min(runs), made=int(time.time()), resorts=len(RS0), bytes=len(gz), sha256=hashlib.sha256(gz).hexdigest())).encode())):
        open(os.path.join(out, n + '.tmp'), 'wb').write(d); os.replace(os.path.join(out, n + '.tmp'), os.path.join(out, n))
    np.savez_compressed(os.path.join(out, 'debug.npz'), X=X, so=so); print('ok', len(raw) // 1024, 'KB, gzip', len(gz) // 1024, 'KB,', b.reads, 'reads,', round(time.time() - t0), 's')
if __name__ == '__main__': asyncio.run(main(sys.argv[1]))
