"""Shared by the three jobs: the snow formula, the grid and the readers. Data: Open-Meteo open data on AWS S3 (CC BY 4.0), anonymous, no API calls."""
import asyncio, json, numpy as np, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
if sys.platform == 'win32': asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

def resorts(): return json.load(open(os.path.join(HERE, 'list.json'), encoding='utf-8'))
def heights(RS): return np.array([[r['b'], round((r['b'] + r['t']) / 2), r['t']] for r in RS], float)
def cm_per_mm(T): return np.interp(T, [-15, -10, -6.5, -4, -2, 0, 2], [1.05, 1.0, .82, .78, .78, .6, .42])   # fitted to US mountain stations, Oct-Dec 2026
def snow_part(W): return np.clip((1.5 - W) / 2, 0, 1)          # wet bulb: all snow at -0.5, all rain at 1.5
def wet_td(T, Td): return T - (T - np.minimum(Td, T)) / 3
def wet_rh(T, rh):
    rh = np.clip(rh, 5, 100)
    return T * np.arctan(.151977 * (rh + 8.313659) ** .5) + np.arctan(T + rh) - np.arctan(rh - 1.676331) + .00391838 * rh ** 1.5 * np.arctan(.023101 * rh) - 4.686035

class Bucket:
    """Many small reads of .om files side by side, each tried 5 times."""
    def __init__(self, n=90): self.n = n; self.reads = 0
    async def __aenter__(self):
        import fsspec
        self.fs = fsspec.filesystem('s3', anon=True, asynchronous=True, config_kwargs={'max_pool_connections': self.n + 10})
        self.ses = await self.fs.set_session(); self.sem = asyncio.Semaphore(self.n); return self
    async def __aexit__(self, *a): await self.ses.close()
    async def open(self, path):
        from omfiles import OmFileReaderAsync
        for k in range(5):
            try: return await OmFileReaderAsync.from_fsspec(self.fs, 'openmeteo/' + path)
            except FileNotFoundError: raise
            except Exception:
                if k == 4: raise
                await asyncio.sleep(1 + 2 * k)
    async def read(self, r, sl):
        for k in range(5):
            try:
                async with self.sem:
                    self.reads += 1
                    return (await r.read_array(sl)).ravel()
            except Exception:
                if k == 4: raise
                await asyncio.sleep(1 + 2 * k)
