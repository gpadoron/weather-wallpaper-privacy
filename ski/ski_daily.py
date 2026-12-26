"""The one file every phone reads: snow.bin (gzip, version 4.4.7 of the app), or day.bin (the versions after it). Run 4 times a day.   python ski_daily.py out/   ->  out/snow.bin  out/day.bin  out/snow_meta.json
All resorts, 3 heights, 10 local days from yesterday (UTC) on, mean of ECMWF 9 km and GFS 13 km, plus the snow of the season so far at the middle height.
The phone keeps the days that are still ahead. Nothing is written when a check fails: the old file stays where it is and the phone says how old it is.

snow.bin before gzip, little endian:
  'OSKI' u8 version=1 u8 days=10 u16 resorts u32 model run (epoch s) u32 made (epoch s) i32 first day (days since 1970-01-01) u32 0
  per resort, sorted by id: u32 id (FNV-1a 32 of the key) u16 season so far cm (65535 = not known) u16 0, then for each height base, middle, top:
  days x u8 snow code, days x i8 lowest temperature, days x i8 highest temperature.   -128 = not known.   snow code: 0..100 = tenths of a cm, 101..254 = code-90 cm, 255 = not known
day.bin: the same first 24 bytes with version=2, and per resort after id, season and u16 0 for each height: snow, lowest, highest as above, then
  days x u8 strongest wind of the day, days x u8 strongest gust (both km/h : 2, 255 = not known), days x u8 rain in mm (codes as for snow); after the three heights days x u8 sky: 0 clear 1 partly cloudy 2 mostly cloudy 3 cloudy 4 rain 5 snow 255 not known
Both files come from one run with the same run and made. snow.bin is finished and written first. The wind and the cloud are read after it, each by itself and twice when needed; when one fails, day.bin is written all the same with 255 in wind and gust, or in sky,
and snow_meta.json says so in `missing`. When the snow fails nothing is written.
Wind: a mountain top stands far above the ground of a 9 km model, so the plain model wind is much too low there. From 100 to 350 m above the ground of the model it goes over to the wind of the free air at the real height
(ECMWF 0.25 degree, 925 to 500 hPa). The numbers were fitted to 526 stations above 1,200 m, January to March 2025, first forecast day, and checked on stations that were left out: on tops the mean error fell from 25 to 13 km/h."""
import asyncio, gzip, hashlib, json, os, struct, sys, time, numpy as np, pandas as pd
from ski_core import *
from ski_season import fill, now_chunk, chunks, RS as RS0
DAYS = 10; HEAD = '<4sBBHIIiI'; WIND_S, SKY_S = 400, 150        # seconds for one try; there are two, and ski_run.py ends the whole after 1800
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

LEVELS = (925, 850, 700, 600, 500)
async def free_air(b, z, base):
    """m/s of the free air at the heights z (resorts x 3) for each hour, from 3-hourly pressure levels"""
    t0 = int(base.timestamp()) // 3600; n = (DAYS + 1) * 24; hour = np.arange(n) + t0; la = np.array([r['la'] for r in RS0]); lo = np.array([r['lo'] for r in RS0])
    P = np.round((la + 90) / .25).astype(int) * 1440 + np.round((lo + 180) / .25).astype(int) % 1440; U, inv = np.unique(P, return_inverse=True); step = 312
    async def get(v):
        a = np.full((len(U), n), np.nan); three = hour[hour % 3 == 0]
        for k in np.unique(hour // step):
            try: r = await b.open(f'data/ecmwf_ifs025/{v}/chunk_{k}.om')
            except FileNotFoundError: continue
            w = three[three // step == k]
            if not len(w): continue
            q = step // r.shape[-1]; s = slice(int(w[0] - k * step) // q, int(w[-1] - k * step) // q + 1); a[:, w - t0] = np.stack(await asyncio.gather(*[b.read(r, point(r.shape, int(u)) + (s,)) for u in U]))[:, ::3 // q]
        i = np.where(hour % 3 == 0)[0]; j = np.minimum(np.searchsorted(i, np.arange(n), 'right') - 1, len(i) - 2).clip(0); w = ((np.arange(n) - i[j]) / 3).clip(0, 1); x = a[:, i[j]]; y = a[:, i[j + 1]]
        return np.where(w == 0, x, np.where(w == 1, y, x * (1 - w) + y * w))[inv]
    G, A, B = [np.stack([await get(f'{v}_{l}hPa') for l in LEVELS]) for v in ('geopotential_height', 'wind_u_component', 'wind_v_component')]
    out = np.full(z.shape + (n,), np.nan)
    for i in range(len(LEVELS) - 1):
        w = (z[..., None] - G[i][:, None]) / (G[i + 1] - G[i])[:, None]; s = np.hypot(A[i][:, None] * (1 - w) + A[i + 1][:, None] * w, B[i][:, None] * (1 - w) + B[i + 1][:, None] * w); out = np.where((w >= 0) & (w <= 1), s, out)
    return out

def day_hours(n, shift, d): l = np.arange(n)[None] + shift[:, None]; return l, (l > d * 24) & (l <= (d + 1) * 24)      # local hour, and whether it belongs to day d

async def wind(b, idx, z, H, base, shift):
    """-> strongest wind and gust of each day in km/h (resorts, 3 heights, days, 2)"""
    _, D, inv = await model(b, 'ecmwf_ifs', 504, idx, base, ('wind_u_component_10m', 'wind_v_component_10m', 'wind_gusts_10m')); F = await free_air(b, H, base)
    s10 = np.hypot(D['wind_u_component_10m'], D['wind_v_component_10m'])[inv]; g10 = D['wind_gusts_10m'][inv]; F = np.where(np.isfinite(F), F, s10); w = np.clip((H - z - 100) / 250, 0, 1)[..., None]
    wi = 1.34 * s10 * (1 - w) + 1.04 * F * w; gu = np.maximum(1.03 * g10 * (1 - w) + (.41 * g10 + 1.06 * F) * w, wi); X2 = np.full((len(RS0), 3, DAYS, 2), np.nan)
    for d in range(DAYS):
        k = day_hours(wi.shape[-1], shift, d)[1][:, None]
        for i, a in enumerate((wi, gu)): X2[:, :, d, i] = np.where((k & np.isfinite(a)).sum(-1) >= (12 if d == 0 else 23), np.where(k & np.isfinite(a), a, 0).max(-1) * 3.6, np.nan)
    ok = np.isfinite(X2[:, :, 1:9]).mean(); assert ok > .97, f'only {ok:.3f} of the wind'; assert np.nanmax(X2) < 450 and 0 <= np.nanmin(X2) and np.nanmax(X2[..., 0]) > 30, 'wind out of range'; return X2

async def cloud(b, idx, base, shift):
    """-> cloud in percent, mean of the local hours 8 to 17 (resorts, days)"""
    _, C, ci = await model(b, 'ecmwf_ifs', 504, idx, base, ('cloud_cover_low', 'cloud_cover_mid', 'cloud_cover_high')); cl = np.maximum(C['cloud_cover_low'], np.maximum(.8 * C['cloud_cover_mid'], .35 * C['cloud_cover_high']))[ci]; CL = np.full((len(RS0), DAYS), np.nan)
    for d in range(DAYS): l, k = day_hours(cl.shape[-1], shift, d); k = k & (l % 24 >= 8) & (l % 24 <= 17) & np.isfinite(cl); CL[:, d] = np.where(k.sum(-1) >= 6, np.where(k, np.nan_to_num(cl), 0).sum(-1) / np.maximum(1, k.sum(-1)), np.nan)
    ok = np.isfinite(CL[:, 1:9]).mean(); assert ok > .97, f'only {ok:.3f} of the cloud'; assert 0 <= np.nanmin(CL) and np.nanmax(CL) < 101, 'cloud out of range'; return CL

async def soft(b, what, sec, f, empty, missing):
    """The part that may fail: two tries, the second one on new connections. Then what it would give is not known, and nothing else is touched."""
    for n in range(2):
        before = asyncio.all_tasks()
        try:
            if n == 0: r = await asyncio.wait_for(f(b), sec)
            else:
                await asyncio.sleep(5); type(b.fs).clear_instance_cache()          # otherwise fsspec gives the same connections again
                async with Bucket() as c: r = await asyncio.wait_for(f(c), sec)
            missing.pop(what, None); return r
        except Exception as e:
            for t in asyncio.all_tasks() - before: t.cancel()                    # reads that are still waiting would hold up what comes next
            missing[what] = f'{type(e).__name__}: {e}'[:200].replace('\n', ' '); print('WARNING', what, 'failed', f'({n + 1} of 2):', missing[what], flush=True)
    return empty

sha = lambda x: hashlib.sha256(x).hexdigest()
def put(out, n, d):
    p = os.path.join(out, n); open(p + '.tmp', 'wb').write(d); os.replace(p + '.tmp', p)

async def main(out):
    t0 = time.time(); H = heights(RS0); Z = np.load(os.path.join(HERE, 'cells.npz')); now = pd.Timestamp.now(tz='UTC').tz_localize(None); base = now.floor('D') - pd.Timedelta(days=1)
    lon = np.array([r['lo'] for r in RS0]); south = np.array([r['la'] < 0 for r in RS0]); shift = np.round(lon / 15).astype(int); M = []; runs = []; RA = []
    async with Bucket() as b:
        for m, step, idx, z, vs in (('ecmwf_ifs', 504, Z['ei'], Z['ez'], ('precipitation', 'temperature_2m', 'dew_point_2m')), ('ncep_gfs013', 481, Z['gi'][..., 0] * 3072 + Z['gi'][..., 1], Z['gz'], ('precipitation', 'temperature_2m', 'relative_humidity_2m'))):
            # local day of a resort = UTC hour + shift; read from one day before the first local day
            meta, D, inv = await model(b, m, step, idx, base - pd.Timedelta(days=0), vs); runs.append(meta['last_run_initialisation_time'])
            dT = (-.0065 * (H - z))[..., None]; P = D['precipitation'][inv]; T = D['temperature_2m'][inv] + dT; Tm = mid(T)
            W = wet_td(Tm, mid(np.minimum(D['dew_point_2m'][inv] + .8 * dT, T))) if 'dew_point_2m' in D else wet_rh(Tm, mid(D['relative_humidity_2m'][inv]))
            s = P * snow_part(W) * cm_per_mm(np.nan_to_num(Tm)); wet = P * (1 - snow_part(W)); ra = np.full((len(RS0), 3, DAYS), np.nan); h = np.arange(s.shape[-1]); o = np.full((len(RS0), 3, DAYS, 3), np.nan)
            for d in range(DAYS):
                # hour index i covers i-1..i UTC; local day d: d*24 < i+shift <= (d+1)*24.   what lies before the first hour is a day that is over
                k = (h[None] + shift[:, None] > d * 24) & (h[None] + shift[:, None] <= (d + 1) * 24); k = k[:, None, :]; full = (np.where(k, np.isfinite(s) & np.isfinite(T), True)).all(-1) & (k.sum(-1) >= (12 if d == 0 else 23))
                o[:, :, d, 0] = np.where(full, np.where(k, np.nan_to_num(s), 0).sum(-1), np.nan); o[:, :, d, 1] = np.where(full, np.where(k, np.nan_to_num(T, nan=99), 99).min(-1), np.nan); o[:, :, d, 2] = np.where(full, np.where(k, np.nan_to_num(T, nan=-99), -99).max(-1), np.nan)
                ra[:, :, d] = np.where(full, np.where(k, np.nan_to_num(wet), 0).sum(-1), np.nan)
            M.append(o); RA.append(ra)
            print(m, 'run', pd.Timestamp(runs[-1], unit='s'), 'days with data', np.isfinite(o[:, 1, :, 0]).mean(0).round(2).tolist(), b.reads, 'reads', round(time.time() - t0), 's', flush=True)
        # one model alone is still a forecast (its last days); both: the mean
        with np.errstate(all='ignore'): X = np.where(np.isnan(M[0]), M[1], np.where(np.isnan(M[1]), M[0], (M[0] + M[1]) / 2)); RA = np.where(np.isnan(RA[0]), RA[1], np.where(np.isnan(RA[1]), RA[0], (RA[0] + RA[1]) / 2))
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
        t8 = lambda v: np.where(np.isnan(v), -128, np.clip(np.round(np.nan_to_num(v)), -127, 127)).astype('i1'); w8 = lambda v: np.where(np.isnan(v), 255, np.clip(np.round(np.nan_to_num(v) / 2), 0, 254)).astype('u1'); made = int(time.time())
        def pack(v, more=lambda i, h: b'', last=lambda i: b''):
            raw = bytearray(struct.pack(HEAD, b'OSKI', v, DAYS, len(RS0), min(runs), made, int(base.timestamp()) // 86400, 0))
            for i in np.argsort(ids):
                raw += struct.pack('<IHH', ids[i], int(min(65534, round(so[i]))), 0)
                for h in range(3): raw += code(X[i, h, :, 0]).tobytes() + t8(X[i, h, :, 1]).tobytes() + t8(X[i, h, :, 2]).tobytes() + more(i, h)
                raw += last(i)
            assert len(raw) == 24 + len(RS0) * (8 + (9 if v == 1 else 19) * DAYS); return gzip.compress(bytes(raw), 9, mtime=0)
        # the snow first: from here on it is there, whatever comes after it
        os.makedirs(out, exist_ok=True); gz = pack(1); meta = dict(v=1, run=min(runs), made=made, resorts=len(RS0), bytes=len(gz), sha256=sha(gz))
        if os.path.exists(os.path.join(out, 'day.bin')): os.remove(os.path.join(out, 'day.bin'))         # never one of another run beside it
        put(out, 'snow.bin', gz); put(out, 'snow_meta.json', json.dumps(meta).encode()); print('snow ok', len(gz) // 1024, 'KB,', b.reads, 'reads,', round(time.time() - t0), 's', flush=True)
        miss = {}; X2 = await soft(b, 'wind', WIND_S, lambda b: wind(b, Z['ei'], Z['ez'], H, base, shift), np.full((len(RS0), 3, DAYS, 2), np.nan), miss); CL = await soft(b, 'sky', SKY_S, lambda b: cloud(b, Z['ei'][:, 1], base, shift), None, miss)
        assert np.nanmin(RA) >= 0 and np.nanmax(RA) < 800, 'rain out of range'
        sky = np.full((len(RS0), DAYS), 255, 'u1') if CL is None else np.where(X[:, 1, :, 0] >= 1, 5, np.where(RA[:, 1] >= 1, 4, np.where(np.isnan(CL), 255, np.digitize(np.nan_to_num(CL), (20, 45, 75))))).astype('u1')
        gd = pack(2, lambda i, h: w8(X2[i, h, :, 0]).tobytes() + w8(X2[i, h, :, 1]).tobytes() + code(RA[i, h]).tobytes(), lambda i: sky[i].tobytes())
        put(out, 'day.bin', gd); put(out, 'snow_meta.json', json.dumps({**meta, 'day_bytes': len(gd), 'day_sha256': sha(gd), 'missing': miss}).encode())
        np.savez_compressed(os.path.join(out, 'debug.npz'), X=X, so=so, X2=X2, RA=RA, CL=np.full((len(RS0), DAYS), np.nan) if CL is None else CL); print('ok', len(gz) // 1024, 'KB and', len(gd) // 1024, 'KB,', round(time.time() - t0), 's', 'without ' + ' and '.join(miss) if miss else '')
if __name__ == '__main__': asyncio.run(main(sys.argv[1]))
