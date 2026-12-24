"""Cloud side of the city render queue. Runs in a clone of the privacy repository, with the git rights that the cloud already has.
No secret is needed: the server only shows cities that passed all checks, and it learns every decision from the files that are pushed here.
   publish_city.py list <repoDir>                    ready cities, places that wait for a monument list, alerts
   publish_city.py near <lat> <lon> <km> <repoDir>   landmark zones that are already drawn around a place, for its entry in monuments.json
   publish_city.py sheet <slug> out.jpg              the picture to LOOK at before publishing
   publish_city.py publish <slug> <repoDir>          checks every file, writes city/*.webp + city/index.json
   publish_city.py reject <slug> <repoDir> "<why>"   writes the decision in city/review.json: the place keeps the drawn city
   publish_city.py redo <slug> <repoDir> "<why>"     same file: render again (a ready city, or a published one)
   publish_city.py check <repoDir>                   every picture that index.json names is there and is the right one; how full the folders are
   publish_city.py move <repoDir>                    OFF until DIRS: copies the pictures to folders of their own and writes "dir" in index.json
   publish_city.py clean <repoDir> [do]              shows the picture versions that nothing names any more; "do" removes them, OFF until CLEAN
After publish, reject, redo or a change of monuments.json: git add city, commit, push. The server reads it within about 10-20 minutes."""
import hashlib, io, json, math, os, re, subprocess, sys, time, urllib.request

KINDS = ("day", "dark", "litA", "litB", "depth"); MON = ("day", "dark", "lit")
ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
# Both stay off until app version 755 is out: 752 to 754 do not know "dir", and a phone keeps its copy of index.json for up to 6 hours.
DIRS = False         # new pictures go to a folder of their own, and their entry in index.json says which ("dir")
CLEAN = False        # "clean ... do" may remove old picture versions
KEEP_H = 48          # hours that a picture stays after index.json stopped naming it
DIR = re.compile(r"^[a-z0-9_-]{1,32}(/[a-z0-9_-]{1,32}){0,2}$")
PIC = re.compile(r"^[a-z0-9][a-z0-9_-]*_v[0-9]+\.webp$", re.I)


def api(path):
    if os.environ.get("CITYQ_URL"): base, key = os.environ["CITYQ_URL"], os.environ.get("CITYQ_API", "")  # tests only
    else:
        f = json.load(urllib.request.urlopen("https://raw.githubusercontent.com/gpadoron/weather-wallpaper-privacy/main/flags.json", timeout=30))["reports"]; base, key = f["url"].rstrip("/") + "/v1/cityq/", f["key"]
    return urllib.request.urlopen(urllib.request.Request(base + path, headers={"x-outside-key": key, "User-Agent": "OutsideCityPublish/1.0"}), timeout=90).read()


def fil(slug, kind): return api("pub/file?slug=%s&kind=%s" % (slug, kind))
def src(meta): return hashlib.sha256(meta).hexdigest()[:16]      # names the exact files; the server computes the same


def load(repo, name, empty):
    p = os.path.join(repo, "city", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else empty


def webp(b, want):
    assert b[:4] == b"RIFF" and b[8:12] == b"WEBP" and 200 < len(b) <= 600_000, "not a valid picture file"
    assert hashlib.sha256(b).hexdigest() == want["sha256"] and len(b) == want["bytes"], "file changed on the way"
    return b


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
    for c in ix.get("cities", []) + ix.get("base", []):
        for k in KINDS: out[at(c, "%s_%s_v%d.webp" % (c["id"], k, c["v"]))] = c["files"][k]
    for i, m in ix.get("mons", {}).items():
        for k in MON: out[at(m, "%s_mon_%s_v%d.webp" % (i, k, m["v"]))] = m["files"][k]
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
    for i, e in [(c["id"], c) for c in ix["cities"] + ix.get("base", [])] + list(ix["mons"].items()):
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


def publish(slug, repo):
    raw = fil(slug, "meta"); m = json.loads(raw); d = os.path.join(repo, "city"); ip = os.path.join(d, "index.json")
    ix = load(repo, "index.json", {"version": 1, "cities": [], "mons": {}})
    assert m["id"] == slug, "another city"
    assert ID.match(m["id"]) and all(ID.match(k) for k in m["mons"]) and abs(m["lat"]) <= 85 and abs(m["lon"]) <= 180 and 1 <= m["km"] <= 40
    rule = json.load(open(os.path.join(d, "monuments.json"), encoding="utf-8"))["places"].get(m["id"])
    assert rule is not None, "no monument list"
    ar = m.get("area"); num = lambda v, lo, hi: isinstance(v, (int, float)) and lo <= v <= hi
    assert ar is None or (num(ar["km"], .5, 40) and len(ar["not"]) <= 60 and all(len(q) == 3 and num(q[0], -85, 85) and num(q[1], -180, 180) and num(q[2], .1, 40) for q in ar["not"])), "bad area"
    if rule.get("not"):     # separate villages inside the reach that are too small for the towns list of the computers
        assert all(len(q) == 3 and num(q[0], -85, 85) and num(q[1], -180, 180) and num(q[2], .1, 40) for q in rule["not"]), "bad not"
        ar = {"km": (ar or m)["km"], "not": (ar or {"not": []})["not"] + rule["not"]}
    assert m["id"] in m["mons"], "the monuments are missing: not published"
    old = next((c for c in ix["cities"] if c["id"] == m["id"]), None); v = (old["v"] if old else 1) + 1     # v1 = the first files, without monuments
    new = {}; own = lambda i: {"dir": folder(i)} if DIRS else {}
    for k in KINDS: new[at(own(m["id"]), "%s_%s_v%d.webp" % (m["id"], k, v))] = webp(fil(slug, k), m["files"][k])
    for sid, x in m["mons"].items():
        mv = ix["mons"].get(sid, {"v": 0})["v"] + 1
        for k in MON: new[at(own(sid), "%s_mon_%s_v%d.webp" % (sid, k, mv))] = webp(fil(slug, "m%d_%s" % (x["n"], k)), x["files"][k])
        ix["mons"][sid] = dict(v=mv, **own(sid), px=x["px"], w=x["w"], h=x["h"], items=x["items"], files=x["files"])
    ix["cities"] = [c for c in ix["cities"] if c["id"] != m["id"]] + [dict(id=m["id"], v=v, **own(m["id"]), src=src(raw), cfg=m["cfg"], lat=m["lat"], lon=m["lon"], km=m["km"], **({"area": ar} if ar else {}), **({"low": True} if m.get("low") else {}), nomon=bool(m["nomon"]), scene=m["scene"], files=m["files"])]
    for n, b in new.items(): os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True); open(os.path.join(d, n), "wb").write(b)
    t = json.dumps(ix, separators=(",", ":"), ensure_ascii=False); assert len(t) < 1_500_000
    open(ip, "w", encoding="utf-8").write(t)
    r = load(repo, "review.json", {"version": 1, "places": {}})       # a new picture can come out exactly like the one that was sent back: then the old decision must not send it back again
    if r["places"].get(slug, {}).get("src") == src(raw): r["places"].pop(slug); json.dump(r, open(os.path.join(d, "review.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("written", len(new), "files,", sum(map(len, new.values())) // 1024, "KB. Next: git add city, commit 'city: add %s', push" % m["name"])


def decide(slug, repo, do, why):
    live = {c["id"]: c.get("src") for c in load(repo, "index.json", {"cities": []})["cities"]}
    ready = [j["slug"] for j in json.loads(api("pub"))["ready"]]
    s = src(fil(slug, "meta")) if slug in ready else live.get(slug) if do == "redo" else None
    assert s, "nothing to decide on"
    r = load(repo, "review.json", {"version": 1, "places": {}}); r["places"][slug] = {"src": s, "do": do, "why": why[:200]}
    json.dump(r, open(os.path.join(repo, "city", "review.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("written, now commit and push")


a = sys.argv[1:]
if a[0] == "list":
    x = json.loads(api("pub")); live = {c["id"]: c.get("src") for c in load(a[1], "index.json", {"cities": []})["cities"]}; rev = load(a[1], "review.json", {"places": {}})["places"]; lists = load(a[1], "monuments.json", {"places": {}})["places"]
    done = lambda j: (lambda s: s in (live.get(j["slug"]), rev.get(j["slug"], {}).get("src")))(src(fil(j["slug"], "meta")))
    x["ready"] = [j for j in x["ready"] if not done(j)]; x["needs_list"] = [j for j in x["needs_list"] if j["slug"] not in lists or lists[j["slug"]].get("rev", 1) <= int(re.match(r"r?(\d*)", j["reason"] or "").group(1) or 0)]     # decided already, the server has not read it yet
    print(json.dumps(x, ensure_ascii=False, indent=1))
elif a[0] == "near":
    la, lo, km = map(float, a[1:4]); zs = json.load(open(os.path.join(a[4], "zones.json"), encoding="utf-8"))["zones"]
    d = lambda z: math.hypot((z["lat"] - la) * 111, (z["lon"] - lo) * 111 * math.cos(math.radians(la)))
    for z in sorted(zs, key=d):
        if d(z) <= km: print("%5.1f km  %s  %s" % (d(z), z["id"], z.get("en", "")))
elif a[0] == "sheet": open(a[2], "wb").write(fil(a[1], "sheet"))
elif a[0] == "publish": publish(a[1], a[2])
elif a[0] in ("reject", "redo"): decide(a[1], a[2], a[0], a[3])
elif a[0] == "check":
    bad = check(a[1]); pics = on_disk(a[1]); top = len(os.listdir(os.path.join(a[1], "city"))); size = sum(os.path.getsize(os.path.join(w, f)) for w, _, fs in os.walk(os.path.join(a[1], "city")) for f in fs)
    print("\n".join(bad) or "all pictures that index.json names are there and right"); print("%d pictures on disk, %d named; %d entries in city/ (GitHub advises at most 3000), %.1f MB in all" % (len(pics), len(pictures(load(a[1], "index.json", {}))), top, size / 1e6)); sys.exit(1 if bad else 0)
elif a[0] == "move": move(a[1])
elif a[0] == "clean": clean(a[1], a[2:] == ["do"])
