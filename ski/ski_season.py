"""Past snow at the middle height, from the 9 km archive. One small cache file per archive file (cache/d_<file>.npz: resorts x days, cm), so a daily run reads only the newest ones.
   python ski_season.py part/of      fills the cache since 2017 (once, about an hour)      python ski_season.py clim      writes clim.npz"""
import asyncio, sys, os, numpy as np, pandas as pd
from ski_core import *
RS = resorts(); H = heights(RS)[:, 1]; Z = np.load(os.path.join(HERE, 'cells.npz')); assert Z['keys'].tolist() == [r['k'] for r in RS], 'cells.npz is of another list: run ski_cells.py'
EI = Z['ei'][:, 1]; EZ = Z['ez'][:, 1]; U, INV = np.unique(EI, return_inverse=True); CACHE = os.path.join(HERE, 'cache'); os.makedirs(CACHE, exist_ok=True)
V = ('precipitation', 'temperature_2m', 'dew_point_2m'); CH = 504 * 3600
FILES = [(f'year_{y}', pd.Timestamp(f'{y}-01-01')) for y in range(2017, 2023)]
def chunks(a, b): return [(f'chunk_{k}', pd.Timestamp(k * CH, unit='s')) for k in range(a, b + 1)]
def now_chunk(t): return int(t.timestamp() // CH)

async def fill(files, b, keep=True):
    """days since the start of each file -> cm, only full days before `until` count (the caller cuts)"""
    out = {}
    for f, t in files:
        p = os.path.join(CACHE, f'd_{f}.npz')
        if keep and os.path.exists(p):
            z = np.load(p)
            if z['n'] == len(RS) and z['key'] == RS[0]['k'] + RS[-1]['k']: out[f] = z['d'].astype(float); continue
        async def one(v):
            r = await b.open(f'data/ecmwf_ifs/{v}/{f}.om')
            return np.stack(await asyncio.gather(*[b.read(r, (slice(0, 1), slice(int(u), int(u) + 1), slice(None))) for u in U]))
        P, T, D = await asyncio.gather(*[one(v) for v in V]); dT = (-.0065 * (H - EZ))[:, None]
        T = T[INV] + dT; D = np.minimum(D[INV] + .8 * dT, T); s = np.nan_to_num(P[INV]) * snow_part(wet_td(T, D)) * cm_per_mm(np.nan_to_num(T)); s = np.nan_to_num(s)
        d = s[:, :s.shape[1] // 24 * 24].reshape(len(RS), -1, 24).sum(-1); out[f] = d
        np.savez_compressed(p + '.tmp.npz', d=d.astype('f4'), n=len(RS), key=RS[0]['k'] + RS[-1]['k']); os.replace(p + '.tmp.npz', p); print(f, d.shape, b.reads, flush=True)
    return out

if __name__ == '__main__':
    if sys.argv[1] != 'clim':
        i, n = map(int, sys.argv[1].split('/')); F = FILES + chunks(921, 990)
        async def go():
            async with Bucket(60) as b: await fill(F[i::n], b)
        asyncio.run(go())
    else:
        fr = []
        for f, t in FILES + chunks(921, 990):
            d = np.load(os.path.join(CACHE, f'd_{f}.npz'))['d']; fr.append(pd.DataFrame(d.T, index=pd.date_range(t, periods=d.shape[1])))
        A = pd.concat(fr); A = A[~A.index.duplicated()].sort_index(); assert (A.index[1:] - A.index[:-1]).max() == pd.Timedelta(days=1); print(A.shape, A.index[0], A.index[-1])
        south = np.array([r['la'] < 0 for r in RS]); wk = np.zeros((len(RS), 53)); tot = np.zeros((len(RS), 9))
        for y in range(9):
            for S, a in ((~south, pd.Timestamp(2017 + y, 9, 1)), (south, pd.Timestamp(2017 + y, 3, 1))):
                x = A.loc[a:a + pd.DateOffset(years=1) - pd.Timedelta(days=1)]; assert len(x) >= 365, (y, len(x)); v = x.values.T[S]; tot[S, y] = v.sum(1)
                for w in range(53): wk[S, w] += v[:, w * 7:(w + 1) * 7].sum(1) / 9
        np.savez_compressed(os.path.join(HERE, 'clim.npz'), wk=wk, tot=tot, keys=Z['keys']); print('season mean cm 10/50/90%', np.percentile(tot.mean(1), [10, 50, 90]).round())
