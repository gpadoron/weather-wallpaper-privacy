"""Cloud side of the city render queue. Runs in a clone of the privacy repository, with the git rights that the cloud already has.
No secret is needed: the server only shows cities that passed all checks, and it learns every decision from the files that are pushed here.
   publish_city.py list <repoDir>                    ready cities, places that wait for a monument list, alerts
   publish_city.py near <lat> <lon> <km> <repoDir>   landmark zones that are already drawn around a place, for its entry in monuments.json
   publish_city.py sheet <slug> out.jpg              the picture to LOOK at before publishing
   publish_city.py publish <slug> <repoDir>          checks every file, writes city/*.webp + city/index.json
   publish_city.py reject <slug> <repoDir> "<why>"   writes the decision in city/review.json: the place keeps the drawn city
   publish_city.py redo <slug> <repoDir> "<why>"     same file: render again (a ready city, or a published one)
After publish, reject, redo or a change of monuments.json: git add city, commit, push. The server reads it within about 10-20 minutes."""
import hashlib, io, json, math, os, re, sys, urllib.request

KINDS = ("day", "dark", "litA", "litB", "depth"); MON = ("day", "dark", "lit")
ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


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


def publish(slug, repo):
    raw = fil(slug, "meta"); m = json.loads(raw); d = os.path.join(repo, "city"); ip = os.path.join(d, "index.json")
    ix = load(repo, "index.json", {"version": 1, "cities": [], "mons": {}})
    assert m["id"] == slug, "another city"
    assert ID.match(m["id"]) and all(ID.match(k) for k in m["mons"]) and abs(m["lat"]) <= 85 and abs(m["lon"]) <= 180 and 1 <= m["km"] <= 40
    rule = json.load(open(os.path.join(d, "monuments.json"), encoding="utf-8"))["places"].get(m["id"])
    assert rule is not None, "no monument list"
    ar = m.get("area"); num = lambda v, lo, hi: isinstance(v, (int, float)) and lo <= v <= hi
    assert ar is None or (num(ar["km"], .5, 40) and len(ar["not"]) <= 60 and all(len(q) == 3 and num(q[0], -85, 85) and num(q[1], -180, 180) and num(q[2], .1, 40) for q in ar["not"])), "bad area"
    assert m["id"] in m["mons"], "the monuments are missing: not published"
    old = next((c for c in ix["cities"] if c["id"] == m["id"]), None); v = (old["v"] if old else 1) + 1     # v1 = the first files, without monuments
    new = {}
    for k in KINDS: new["%s_%s_v%d.webp" % (m["id"], k, v)] = webp(fil(slug, k), m["files"][k])
    for sid, x in m["mons"].items():
        mv = ix["mons"].get(sid, {"v": 0})["v"] + 1
        for k in MON: new["%s_mon_%s_v%d.webp" % (sid, k, mv)] = webp(fil(slug, "m%d_%s" % (x["n"], k)), x["files"][k])
        ix["mons"][sid] = dict(v=mv, px=x["px"], w=x["w"], h=x["h"], items=x["items"], files=x["files"])
    ix["cities"] = [c for c in ix["cities"] if c["id"] != m["id"]] + [dict(id=m["id"], v=v, src=src(raw), cfg=m["cfg"], lat=m["lat"], lon=m["lon"], km=m["km"], **({"area": ar} if ar else {}), **({"low": True} if m.get("low") else {}), nomon=bool(m["nomon"]), scene=m["scene"], files=m["files"])]
    for n, b in new.items(): open(os.path.join(d, n), "wb").write(b)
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
