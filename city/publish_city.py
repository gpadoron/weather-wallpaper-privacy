"""Cloud side of the city render queue. Runs in a clone of the privacy repository, with the git rights that the cloud already has.
No secret is needed: the server only shows cities that passed all checks, and it learns every decision from the files that are pushed here.
   publish_city.py list <repoDir>                    ready cities, places that wait for a monument list, alerts
   publish_city.py near <lat> <lon> <km> <repoDir>   landmark zones that are already drawn around a place, for its entry in monuments.json
   publish_city.py sheet <slug> out.jpg              the picture to LOOK at before publishing
   publish_city.py publish <slug> <repoDir> [dir]    checks every file, writes city/*.webp + city/index.json (dir: a rendering made here with cq_agent.py --local; the place then leaves the queue)
   publish_city.py reject <slug> <repoDir> "<why>"   writes the decision in city/review.json: the place keeps the drawn city
   publish_city.py redo <slug> <repoDir> "<why>"     same file: render again (a ready city, or a published one)
   publish_city.py retry <slug> <repoDir> "<why>"    a place whose rendering failed goes back to the queue at once (the server must know "retry"; after a map server failure it goes back by itself after 12 hours)
   publish_city.py check <repoDir>                   every picture that index.json names is there and is the right one; how full the folders are
   publish_city.py move <repoDir>                    needs DIRS: copies the pictures to folders of their own and writes "dir" in index.json
   publish_city.py snow <repoDir> [n]                published places without a snow picture, those with snow in the forecast first (city/snow_first.json);
                                                     with n: asks the computers to render the first n of them again ("redo" in review.json)
   publish_city.py clean <repoDir> [do]              shows the picture versions that nothing names any more; "do" removes them, OFF until CLEAN
An area of a big city is a place in monuments.json with "part": {of, r, at, name, country, centre?, fg?}. It is published like a place, but goes to "areas" in
index.json, which app versions without areas never read: they keep the picture of the whole city.
After publish, reject, redo or a change of monuments.json: git add city, commit, push. The server reads it within about 10-20 minutes."""
import hashlib, io, json, math, os, re, subprocess, sys, time, urllib.request

KINDS = ("day", "dark", "litA", "litB", "depth"); MON = ("day", "dark", "lit"); HILLS = ("day", "dark", "depth", "lit", "snow")
ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
# DIRS is on since app version 765 is in the store (29 December 2026): versions before 755 do not know "dir", and none of them with a city layer was ever in the store. CLEAN stays off.
DIRS = True         # new pictures go to a folder of their own, and their entry in index.json says which ("dir")
OWN_HILLS = ("haifa", "nazareth", "safed", "genoa", "oslo", "kyiv")     # the app draws the hills of these cities itself and never takes others
HILLS_ON = False     # pictures with real hills or a lake in front (kit v13): the first ones are looked at by a person. Until this is True they are published only with LOOKED=1 in the environment, and the routine leaves them waiting
CLEAN = False        # "clean ... do" may remove old picture versions
SNOWY = ((31.78, 35.20, 9), (32.965, 35.496, 5), (33.24, 35.765, 9))      # Jerusalem, Safed, the northern Golan: latitude, longitude, km
KEEP_H = 48          # hours that a picture stays after index.json stopped naming it
DIR = re.compile(r"^[a-z0-9_-]{1,32}(/[a-z0-9_-]{1,32}){0,2}$")
PIC = re.compile(r"^[a-z0-9][a-z0-9_-]*_v[0-9]+\.webp$", re.I)


def api(path):
    if os.environ.get("CITYQ_URL"): base, key = os.environ["CITYQ_URL"], os.environ.get("CITYQ_API", "")  # tests only
    else:
        f = json.load(urllib.request.urlopen("https://raw.githubusercontent.com/gpadoron/weather-wallpaper-privacy/main/flags.json", timeout=30))["reports"]; base, key = f["url"].rstrip("/") + "/v1/cityq/", f["key"]
    return urllib.request.urlopen(urllib.request.Request(base + path, headers={"x-outside-key": key, "User-Agent": "OutsideCityPublish/1.0"}), timeout=90).read()


LOCAL = None


def fil(slug, kind):
    if LOCAL: return open(os.path.join(LOCAL, "meta.json" if kind == "meta" else "sheet.jpg" if kind == "sheet" else kind + ".webp"), "rb").read()
    return api("pub/file?slug=%s&kind=%s" % (slug, kind))
def src(meta): return hashlib.sha256(meta).hexdigest()[:16]      # names the exact files; the server computes the same


RIVER = {"lon", "hamburg", "kiel-de", "heiligenhafen-de", "nyc", "chester-us", "bangkok", "rome", "zurich", "quebec", "chesapeake-us", "pimenta-bueno-br", "toledo-us"}       # on a (tidal) river or a lake, which the map counts as sea coast or not at all: calm water in front of the street, no sea waves (their areas take it over)
PLANTS = {"chester-us": "round", "chesapeake-us": "round", "tokyo": "cherry", "bangkok": "palm", "rome": "upine"}       # the computers go by the latitude alone: no palms on the Delaware, and cherry trees stand in Tokyo (areas take it over)
def areas(ix): return [e for l in ix.get("areas", {}).values() for e in l]


def load(repo, name, empty):
    p = os.path.join(repo, "city", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else empty


def webp(b, want):
    assert b[:4] == b"RIFF" and b[8:12] == b"WEBP" and 200 < len(b) <= 600_000, "not a valid picture file"
    assert hashlib.sha256(b).hexdigest() == want["sha256"] and len(b) == want["bytes"], "file changed on the way"
    return b


def hill(b, want):
    """A picture of the hills: 3600 x 600, the only size that the app draws."""
    webp(b, want); from PIL import Image
    assert Image.open(io.BytesIO(b)).size == (3600, 600), "hills of a wrong size"
    return b


NEVER = ((13.75, 100.5, 60), (-1.29, 36.82, 40), (25.76, -80.19, 60), (37.97, -122.53, 10), (-33.15, -60.51, 40), (12.97, 77.59, 60))      # Bangkok, Nairobi, Miami, San Rafael, Arroyo Seco, Bengaluru: no snow there


def no_snow(la, lo):
    """Israel and its close surroundings, where snow does not lie: no snow picture is published there (Doron, Dec 25), even when a computer made one. Only the places that really get snow have it."""
    if any(math.hypot((la - a) * 111, (lo - b) * 94) <= r for a, b, r in SNOWY): return False
    if any(math.hypot((la - a) * 111, (lo - b) * 111) <= r for a, b, r in NEVER): return True
    return 29.4 <= la <= 33.34 and 34.2 <= lo <= (35.9 if la >= 32.7 else 35.57) and not (la > 33.1 and lo < 35.5) and not (la < 31.2 and (lo - 34.2) * 1.95 < 31.33 - la and lo < 34.95)


def folder(i):
    """p/<first letter>/<place>: one small folder for a place, all its versions together. Landmark zones (z-...) go by the letter after the z-."""
    return "p/%s/%s" % ((i[2:] if i.startswith("z-") and len(i) > 2 else i)[0], i[:32])


def at(e, name):
    """Where a picture is, inside city/. No "dir" = the folder city/ itself, as always."""
    if "dir" not in e: return name
    assert isinstance(e["dir"], str) and DIR.match(e["dir"]), "bad dir: %r" % (e["dir"],)
    return e["dir"] + "/" + name


def pictures(ix):
    """Every picture that an index names: {path inside city/: its size and fingerprint}"""
    out = {}
    for c in ix.get("cities", []) + ix.get("base", []) + areas(ix):
        for k in KINDS: out[at(c, "%s_%s_v%d.webp" % (c["id"], k, c["v"]))] = c["files"][k]
        if "snow" in c: out[at(c, "%s_snow_v%d.webp" % (c["id"], c["v"]))] = c["snow"]        # beside "files", never inside: the app may go without it
        for k, f in c.get("hills", {}).items(): out[at(c, "%s_hills_%s_v%d.webp" % (c["id"], k, c["v"]))] = f       # real mountains behind the place (app 760 on); all five or none
    for i, m in ix.get("mons", {}).items():
        for k in MON: out[at(m, "%s_mon_%s_v%d.webp" % (i, k, m["v"]))] = m["files"][k]
        if "snow" in m: out[at(m, "%s_mon_snow_v%d.webp" % (i, m["v"]))] = m["snow"]
    return out


def check(repo):
    d = os.path.join(repo, "city"); bad = []
    for n, f in pictures(load(repo, "index.json", {})).items():
        p = os.path.join(d, n)
        if not os.path.isfile(p): bad.append(n + " is missing"); continue
        b = open(p, "rb").read()
        if len(b) != f["bytes"] or hashlib.sha256(b).hexdigest() != f["sha256"]: bad.append(n + " is another file")
    return bad


def on_disk(repo):
    """The picture files in city/ and in its picture folders p/... Nothing else is ever looked at: not models/, not the lists."""
    d = os.path.join(repo, "city"); out = [n for n in os.listdir(d) if PIC.match(n)]
    for w, _, fs in os.walk(os.path.join(d, "p")): out += [os.path.relpath(os.path.join(w, n), d).replace(os.sep, "/") for n in fs if PIC.match(n)]
    return out


def move(repo):
    """Copies only. The files at the old addresses stay for phones with an older index.json, until "clean" finds that nothing names them."""
    assert DIRS, "DIRS is off"
    assert not check(repo), "the pictures are not in order: nothing was moved"
    d = os.path.join(repo, "city"); ix = load(repo, "index.json", {}); n = 0
    for i, e in [(c["id"], c) for c in ix["cities"] + ix.get("base", []) + areas(ix)] + list(ix["mons"].items()):
        if "dir" in e: continue
        old = pictures(dict(cities=[e]) if "id" in e else dict(mons={i: e})); e["dir"] = folder(i); os.makedirs(os.path.join(d, e["dir"]), exist_ok=True)
        for f in old: b = open(os.path.join(d, f), "rb").read(); open(os.path.join(d, at(e, f)), "wb").write(b); n += 1
    open(os.path.join(d, "index.json"), "w", encoding="utf-8").write(json.dumps(ix, separators=(",", ":"), ensure_ascii=False))
    assert not check(repo), "a copy went wrong: do not commit"
    print("copied", n, "pictures. Next: git add city, commit, push")


def clean(repo, do):
    d = os.path.join(repo, "city"); git = lambda *q: subprocess.run(["git", "-C", repo, *q], check=True, capture_output=True, text=True).stdout
    bad = check(repo); assert not bad, "the pictures are not in order: nothing was removed: %s" % bad[:3]
    assert git("rev-parse", "--is-shallow-repository").strip() == "false", "this clone has no history (git fetch --unshallow): what phones may still ask for is not known"
    named = set(pictures(load(repo, "index.json", {}))); assert named, "index.json names nothing"
    lines = [q.split() for q in git("log", "--first-parent", "--format=%H %ct", "HEAD", "--", "city/index.json").splitlines()]; now = time.time()
    for sha, ts in lines:           # all indexes of the last KEEP_H hours, and the one that was in force when they began
        named |= set(pictures(json.loads(git("show", sha + ":city/index.json"))))
        if now - int(ts) > KEEP_H * 3600: break
    gone = sorted(n for n in on_disk(repo) if n not in named); mb = sum(os.path.getsize(os.path.join(d, n)) for n in gone) / 1e6
    for n in gone: print(n)
    print("%d old pictures, %.1f MB, that no index of the last %d hours names" % (len(gone), mb, KEEP_H))
    if not do: return
    assert CLEAN, "CLEAN is off"
    for n in gone: os.remove(os.path.join(d, n))
    assert not check(repo); print("removed. Next: git add -A city, commit, push")


def same(repo, name, new):
    """Is the new picture the one that is out already? Two renderings of the same models differ by a little noise only."""
    try: import numpy as np; from PIL import Image
    except ImportError: return False        # then it counts as a new picture, as before
    p = os.path.join(repo, "city", name)
    if not os.path.isfile(p): return False
    a, b = (np.asarray(Image.open(q).convert("RGBA")).astype(int) for q in (p, io.BytesIO(new)))
    if a.shape != b.shape: return False
    a, b = (np.concatenate([q[..., :3] * q[..., 3:] // 255, q[..., 3:]], -1) for q in (a, b)); d = abs(a - b).max(-1); seen = max(1, int((b[..., 3] > 8).sum()))
    return (d > 40).sum() < .002 * seen and (abs(a - b)[..., 3] > 127).sum() < .0005 * seen


def publish(slug, repo):
    raw = fil(slug, "meta"); m = json.loads(raw); d = os.path.join(repo, "city"); ip = os.path.join(d, "index.json")
    ix = load(repo, "index.json", {"version": 1, "cities": [], "mons": {}})
    assert m["id"] == slug, "another city"
    assert ID.match(m["id"]) and all(ID.match(k) for k in m["mons"]) and abs(m["lat"]) <= 85 and abs(m["lon"]) <= 180
    rule = json.load(open(os.path.join(d, "monuments.json"), encoding="utf-8"))["places"].get(m["id"])
    assert rule is not None, "no monument list"
    if m["id"] in RIVER: m["scene"] = dict(m["scene"], fg="river")
    if m["id"] in PLANTS: m["scene"] = dict(m["scene"], flora=PLANTS[m["id"]])
    ar = m.get("area"); num = lambda v, lo, hi: isinstance(v, (int, float)) and lo <= v <= hi; part = rule.get("part")
    if part:        # an area of a big city: only its own monuments, the landmark zones belong to the city
        assert any(c["id"] == part["of"] and c["cfg"] == part["of"] for c in ix["cities"]), "the city itself is not published"
        assert num(part["at"][0], -85, 85) and num(part["at"][1], -180, 180) and num(part["r"], .3, 15) and part.get("fg") in (None, "sea", "land", "river"), "bad area rule"
        m["mons"] = {k: x for k, x in m["mons"].items() if k == m["id"]}; ar = None; assert m["scene"].get("own"), "an area needs a layout"
        whole = next(c for c in ix["cities"] if c["id"] == part["of"])["scene"]; m["scene"] = dict(m["scene"], fg=part.get("fg") or whole["fg"], flora=whole["flora"])
    else: assert 1 <= m["km"] <= 40 and m["id"] not in [e["id"] for e in areas(ix)]
    assert ar is None or (num(ar["km"], .5, 40) and len(ar["not"]) <= 60 and all(len(q) == 3 and num(q[0], -85, 85) and num(q[1], -180, 180) and num(q[2], .1, 40) for q in ar["not"])), "bad area"
    if rule.get("not"):     # separate villages inside the reach that are too small for the towns list of the computers
        assert all(len(q) == 3 and num(q[0], -85, 85) and num(q[1], -180, 180) and num(q[2], .1, 40) for q in rule["not"]), "bad not"
        ar = {"km": (ar or m)["km"], "not": (ar or {"not": []})["not"] + rule["not"]}
    assert m["id"] in m["mons"], "the monuments are missing: not published"
    assert "view" not in m or HILLS_ON or os.environ.get("LOOKED") == "1", "WAITS: a picture with real hills or a lake, the first ones are looked at by a person. Leave it ready and say so in the report"
    old = next((c for c in (areas(ix) if part else ix["cities"]) if c["id"] == m["id"]), None); v = (old["v"] if old else 0 if part else 1) + 1     # v1 = the first files, without monuments
    new = {}; own = lambda i: {"dir": folder(i)} if DIRS else {}; kept = lambda e: {"dir": e["dir"]} if "dir" in e else {}
    def snow(kind, want):       # optional: a picture with snow must never stop a city
        try: return webp(fil(slug, kind), want) if want else None
        except Exception as e: print("no snow picture:", kind, type(e).__name__, e); return None
    # Asked for because of the snow alone: the same buildings in the same places are enough, and the night pictures that are out stay (their windows were tuned after the rendering).
    only_snow = bool(old) and load(repo, "review.json", {"places": {}})["places"].get(slug, {}).get("why") == "snow"
    # When only the snow is new, the pictures that phones already hold stay as they are (same version), and the snow is added to them.
    def entry(e, first, kinds, name, files, nv):
        b = {k: webp(fil(slug, first + k), files[k]) for k in kinds}
        if e and all(same(repo, at(e, name % (k, e["v"])), b[k]) for k in kinds if not only_snow or k in ("day", "depth")): return e["v"], kept(e), e["files"], True
        for k in kinds: new[at(own(m["id"] if not first else name.split("_mon_")[0]), name % (k, nv))] = b[k]
        return nv, own(m["id"] if not first else name.split("_mon_")[0]), files, False
    hl = {}
    if set(m.get("hills") or {}) == set(HILLS) and (part["of"] if part else m["cfg"]) not in OWN_HILLS:      # optional like the snow
        try: hl = {k: hill(fil(slug, "h_" + k), m["hills"][k]) for k in HILLS}
        except Exception as e: print("no hills:", type(e).__name__, e); hl = {}
    if hl and no_snow(*(part["at"] if part else (m["lat"], m["lon"]))):       # where snow does not lie there is none on the hills either: an empty layer of the same size
        from PIL import Image
        q = io.BytesIO(); Image.new("RGBA", (3600, 600), (0, 0, 0, 0)).save(q, "WEBP", lossless=True); hl["snow"] = q.getvalue(); m["hills"] = dict(m["hills"], snow={"sha256": hashlib.sha256(hl["snow"]).hexdigest(), "bytes": len(hl["snow"])})
    def hills_same(e): return set(e.get("hills", {})) == (set(HILLS) if hl else set()) and all(same(repo, at(e, "%s_hills_%s_v%d.webp" % (e["id"], k, e["v"])), hl[k]) for k in ("day", "dark") if hl)
    v, place, files, stays = entry(old if old and (hills_same(old) or hl and "hills" not in old) else None, "", KINDS, m["id"] + "_%s_v%d.webp", m["files"], v)
    if hl and stays and "hills" in old: hd = {"hills": old["hills"]}                 # the same hills are out already
    else:
        hd = {"hills": {k: m["hills"][k] for k in HILLS}} if hl else {}
        for k, b in hl.items(): new[at(place, "%s_hills_%s_v%d.webp" % (m["id"], k, v))] = b
    dry = no_snow(*(part["at"] if part else (m["lat"], m["lon"])))
    if dry and m.get("snow"): print("left out: the snow picture, snow does not lie there")
    s = None if dry else snow("snow", m.get("snow")); sn = {"snow": m["snow"]} if s else {}
    if s: new[at(place, "%s_snow_v%d.webp" % (m["id"], v))] = s
    for sid, x in m["mons"].items():
        if only_snow and sid not in ix["mons"]: print("left out:", sid, "- new monuments, and this rendering was asked for because of the snow alone. Look at them, and publish them with a redo for another reason"); continue
        o = ix["mons"].get(sid); fits = o and [o["px"], o["w"], o["h"], [i["box"] for i in o["items"]], [i["x0"] for i in o["items"]]] == [x["px"], x["w"], x["h"], [i["box"] for i in x["items"]], [i["x0"] for i in x["items"]]]
        mv, mp, mf, _ = entry(o if fits else None, "m%d_" % x["n"], MON, sid + "_mon_%s_v%d.webp", x["files"], (o or {"v": 0})["v"] + 1)
        b = snow("m%d_snow" % x["n"], x.get("snow")) if s else None         # no snow on monuments that stand in front of a city without it
        if b: new[at(mp, "%s_mon_snow_v%d.webp" % (sid, mv))] = b
        ix["mons"][sid] = dict(v=mv, **mp, px=x["px"], w=x["w"], h=x["h"], items=x["items"], files=mf, **({"snow": x["snow"]} if b else {}))
    if part:
        e = dict(id=m["id"], v=v, **place, src=src(raw), cfg=part["of"], lat=part["at"][0], lon=part["at"][1], r=part["r"], **({"centre": True} if part.get("centre") else {}), nomon=False, scene=m["scene"], files=files, **sn)
        l = ix.setdefault("areas", {}).setdefault(part["of"], []); l[:] = [x for x in l if x["id"] != m["id"]] + [e]; assert sum(bool(x.get("centre")) for x in l) <= 1, "two centres"
    else: ix["cities"] = [c for c in ix["cities"] if c["id"] != m["id"]] + [dict(id=m["id"], v=v, **place, src=src(raw), cfg=m["cfg"], lat=m["lat"], lon=m["lon"], km=m["km"], **({"area": ar} if ar else {}), **({"low": True} if m.get("low") else {}), nomon=bool(m["nomon"]), scene=m["scene"], files=files, **sn, **hd)]
    for n, b in new.items(): os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True); open(os.path.join(d, n), "wb").write(b)
    t = json.dumps(ix, separators=(",", ":"), ensure_ascii=False); assert len(t) < 1_500_000
    open(ip, "w", encoding="utf-8").write(t)
    r = load(repo, "review.json", {"version": 1, "places": {}})       # a new picture can come out exactly like the one that was sent back: then the old decision must not send it back again
    if r["places"].get(slug, {}).get("src") == src(raw): r["places"].pop(slug); json.dump(r, open(os.path.join(d, "review.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if LOCAL:       # rendered here and not by the queue: no computer has to draw it a second time (the server must know "done")
        r["places"][slug] = {"do": "done", "at": int(time.time())}; json.dump(r, open(os.path.join(d, "review.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    assert not [q for q in check(repo) if q.split(" ")[0] in new], "written wrong: do not commit"
    print("only the snow is new, version %d stays." % v if stays else "version %d." % v, "written", len(new), "files,", sum(map(len, new.values())) // 1024, "KB. Next: git add city, commit 'city: add %s', push" % m["name"])


def decide(slug, repo, do, why):
    ix = load(repo, "index.json", {"cities": []}); live = {c["id"]: c.get("src") for c in ix["cities"] + areas(ix)}
    ready = [j["slug"] for j in json.loads(api("pub"))["ready"]]
    s = src(fil(slug, "meta")) if slug in ready else live.get(slug) if do == "redo" else None
    assert s, "nothing to decide on"
    r = load(repo, "review.json", {"version": 1, "places": {}}); r["places"][slug] = {"src": s, "do": do, "why": why[:200]}
    json.dump(r, open(os.path.join(repo, "city", "review.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("written, now commit and push")


def retry(slug, repo, why):
    """For a failed rendering. "at" makes it count once: only a failure from before this moment goes back. An older request for the same picture (snow) stays known by its src."""
    r = load(repo, "review.json", {"version": 1, "places": {}}); o = r["places"].get(slug, {})
    r["places"][slug] = {**({"src": o["src"]} if o.get("src") else {}), "do": "retry", "at": int(time.time()), "why": why[:200]}
    json.dump(r, open(os.path.join(repo, "city", "review.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("written, now commit and push")


def snow_list(repo, n):
    """Places without snow. A place goes back to the computers once: when that rendering has no snow either, look why."""
    ix = load(repo, "index.json", {"cities": []}); r = load(repo, "review.json", {"version": 1, "places": {}}); first = load(repo, "snow_first.json", {"order": []})["order"]
    left = [c for c in ix["cities"] + areas(ix) if "snow" not in c and not no_snow(c["lat"], c["lon"])]; pos = {i: k for k, i in enumerate(first)}; left.sort(key=lambda c: (pos.get(c["id"], len(pos)), c["id"]))
    asked = {c["id"]: r["places"][c["id"]].get("src") == c.get("src") for c in left if r["places"].get(c["id"], {}).get("why") == "snow"}
    busy = [c["id"] for c in left if c["id"] not in asked and r["places"].get(c["id"], {}).get("src") == c.get("src")]        # waits for something else: do not overwrite
    todo = [c for c in left if c["id"] not in asked and c["id"] not in busy]
    print("without snow: %d. asked for: %s. rendered again and still without: %s. in review for another reason: %s" % (len(left), *(", ".join(q) or "-" for q in ([i for i in asked if asked[i]], [i for i in asked if not asked[i]], busy)))); print("next:", ", ".join(c["id"] for c in todo) or "-")
    if not n: return
    for c in todo[:n]: r["places"][c["id"]] = {"src": c["src"], "do": "redo", "why": "snow"}
    json.dump(r, open(os.path.join(repo, "city", "review.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("written for:", ", ".join(c["id"] for c in todo[:n]) + ". Now commit and push")


a = sys.argv[1:]
if a[0] == "list":
    x = json.loads(api("pub")); ix = load(a[1], "index.json", {"cities": []}); live = {c["id"]: c.get("src") for c in ix["cities"] + areas(ix)}; rev = load(a[1], "review.json", {"places": {}})["places"]; lists = load(a[1], "monuments.json", {"places": {}})["places"]
    done = lambda j: (lambda s: s in (live.get(j["slug"]), rev.get(j["slug"], {}).get("src")))(src(fil(j["slug"], "meta")))
    x["ready"] = [j for j in x["ready"] if not done(j)]; x["needs_list"] = [j for j in x["needs_list"] if j["slug"] not in lists or lists[j["slug"]].get("rev", 1) <= int(re.match(r"r?(\d*)", j["reason"] or "").group(1) or 0)]     # decided already, the server has not read it yet
    if x.get("failed") and "failed_places" not in x: x["failed_is_one_of"] = sorted(k for k, v in rev.items() if v.get("do") in ("redo", "retry") and v.get("src") and v["src"] == live.get(k))      # an older server gives the number only: published places that were asked for again and did not come back yet
    print(json.dumps(x, ensure_ascii=False, indent=1))
elif a[0] == "near":
    la, lo, km = map(float, a[1:4]); zs = json.load(open(os.path.join(a[4], "zones.json"), encoding="utf-8"))["zones"]
    d = lambda z: math.hypot((z["lat"] - la) * 111, (z["lon"] - lo) * 111 * math.cos(math.radians(la)))
    for z in sorted(zs, key=d):
        if d(z) <= km: print("%5.1f km  %s  %s" % (d(z), z["id"], z.get("en", "")))
elif a[0] == "sheet": open(a[2], "wb").write(fil(a[1], "sheet"))
elif a[0] == "publish": LOCAL = a[3] if len(a) > 3 else None; publish(a[1], a[2])
elif a[0] in ("reject", "redo"): decide(a[1], a[2], a[0], a[3])
elif a[0] == "retry": retry(a[1], a[2], a[3])
elif a[0] == "check":
    bad = check(a[1]); pics = on_disk(a[1]); top = len(os.listdir(os.path.join(a[1], "city"))); size = sum(os.path.getsize(os.path.join(w, f)) for w, _, fs in os.walk(os.path.join(a[1], "city")) for f in fs)
    print("\n".join(bad) or "all pictures that index.json names are there and right"); print("%d pictures on disk, %d named; %d entries in city/ (GitHub advises at most 3000), %.1f MB in all" % (len(pics), len(pictures(load(a[1], "index.json", {}))), top, size / 1e6)); sys.exit(1 if bad else 0)
elif a[0] == "snow": snow_list(a[1], int(a[2]) if len(a) > 2 else 0)
elif a[0] == "move": move(a[1])
elif a[0] == "clean": clean(a[1], a[2:] == ["do"])
