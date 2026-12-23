# Outside: remote city "zones" (landmark scenes) - process for the scheduled task

Goal: when real users stand somewhere without a landmark scene, add one without shipping a new app version.
The app (>= 3.8.67) downloads `zones.json` from this repo (raw.githubusercontent.com, every >= 6 h, cached, validated, falls back to
the built-in zones) and merges it over the built-in zones (same `id` = remote wins).
Kill switch: `flags.json` -> `"zones": {"enabled": false}`. "No zone here" reporting from the app is OFF until `"zones": {"report": true}`.

## Files
- `zones.json`          published zones: `{"version":1,"zones":[...]}` (what the app downloads; keep < 2.5 MB)
- `zones_pending.json`  drafts waiting for approval: `{"version":1,"pending":[{id, parent, he, en, lat, lon, sources:[...], note, preview:"previews/<id>.png", status:"draft"}]}`
- `zones_handled.json`  cells already handled, so they are not processed twice. Each cell is stored ONLY as HMAC-SHA256(key, cell) with `outcome` (published|skipped|pending) and `date`: no coordinates, city, reason or zone id. Read and write it only with `zones-tools/handled.py` (key in env `ZONES_STATE_KEY`, given by the scheduled task). If the key is missing, stop the run and report it. Never write the key anywhere.
  (`zones_state.json`, the old plain-text state with cell coordinates, was removed on 17 Dec 2026 for privacy: never recreate it or commit cell coordinates, cities-per-cell or reasons to this public repo.)
- `known_cities.json`   ids of the built-in cities (a zone's `parent` must be one of them)
- `zones-tools/`        `lib.py` (drawing: Cv rect/poly/ell/line/quad/arch/cone/cross, `@site(...)`), `preview.py`, `shot.py`, `export_zones.py`, `merge_zones.py`, `validate.py` (shared zone checks), `handled.py` (handled-cells state), `example_wave3.py`, `example_wave4.py` (finished examples: copy their style)
- `previews/`           PNG previews of drafts/published zones

## Reading the demand (no user data)
`GET https://outside-reports.gpadoron.workers.dev/v1/zonereq` with header `x-outside-key: <reports.key from flags.json>`.
Returns `{cells:[{cell:"lat,lon", city, name, lat, lon, users, hits, first_ts, last_ts}]}`; the public key only returns cells reported by >= 2 different installs.

**Owner view (decided 9 Dec 2026, because the user base is still small):** the scheduled task also sends the owner/tester header (`x-outside-tester`, value as in the project's other scheduled task) and so sees every cell with >= 1 install. This view is never shown to anyone else and the public endpoint keeps its >= 2 threshold. Prefer cells with more users/hits; for a single-install cell say so in the draft message (`users: 1`) and still require the usual two-source landmark verification. Never write the tester value in messages, commits or files.
No identifiers are returned. Do not publish or log anything beyond cell + city name. Never try to identify a person.
Process at most 3 new cells per run; skip cells already handled: save the Worker response to a temp file outside the repo and run `python3 zones-tools/handled.py filter < that-file` (it drops handled cells). After deciding a cell run `python3 zones-tools/handled.py add "<cell>" published|skipped|pending`. Reasons for skipping go only into the run's notification, never into a file.
If the Worker is unreachable or returns no cells: write nothing, end the run quietly.

## For each cell
0. Airports count as landmarks (owner decision, 10 Dec 2026): terminal building, control tower, or other distinctive airport structure, same two-source verification and the same drawing rules.
1. Find the real notable landmark in that ~1 km cell (city name + coordinates: OpenStreetMap/Wikipedia/Wikidata). If nothing notable (residential area): `skipped` with a reason.
2. Verify with >= 2 independent sources: name, coordinates, height, width/footprint, number of storeys/spans, colors, materials, roof shape, unusual features. Estimated values must be labeled estimates in `note`.
3. Draw with `zones-tools/lib.py` (canvas 360 wide, ground y = 440, half-width <= 180, `k` = scale so the structure is ~120-320 px tall). Copy the pattern of `example_wave4.py` (palette constants, `@site(id, parent, he, en, lat, lon, radiusM, k)`).
   Zone id: `z-<city3>-<name>`; radiusM 250-350 for a single structure; up to 3500 for a "distant view" zone of a tall structure that is seen from far away across the city (say so in the note); parent = nearest built-in city id.
4. `python3 export_zones.py my_sites.py new.json --preview /abs/tmp/pv`, then `python3 shot.py /abs/tmp/pv.html /abs/tmp/pv.png 1900`, LOOK at the PNG (Read it). Redraw until it is recognizable and proportions match the sources. Never publish a drawing you did not look at.
5. Copy the PNG to `previews/<id>.png`.

## Approval policy (current: AUTO-PUBLISH, switched by the owner on 9 Dec 2026)
Auto-publish (confirmed again by the owner on 17 Dec 2026): after step 5 run `merge_zones.py zones.json new.json known_cities.json`, mark the cell `published` with `handled.py add`, commit, push, and notify the owner. The approval flow under "Legacy" at the end of this file is NOT active; follow it only if the owner explicitly switches back.


## Sources (owner decision, 23 Dec 2026)
The owner approved blanket use of public web sources (web search, reading public pages such as Wikipedia/OSM/official sites) for landmark verification: do not stop to ask for approval per source. The two-source rule still applies. Note: tool-permission prompts are controlled by the permission settings (e.g. "Automatically approve" on the scheduled task), not by this file.

## Safety rules
- Only zones in the exact JSON shape of `example_wave4.py` output; `export_zones.py` must print `ok`.
- Never edit `flags.json`, never change `reports.url/key`, never add other keys to `zones.json`.
- Validate JSON before push (`python3 -c "import json;json.load(open('zones.json'))"`) and keep `zones.json` < 2.5 MB.
- Commit message style: `zones: add <name> (<city>)`. One commit per run. If push fails: retry once, then stop and report.
- Visual correctness cannot be tested on a device in the cloud; state that in the notification (drawn from sources, previewed only in a browser render).

## Legacy: approval flow (INACTIVE - do not follow while the policy above is AUTO-PUBLISH)
Put the zone (full zone object under `zone`) into `zones_pending.json` with sources and note, mark the cell `pending` with `handled.py add`, commit and push,
and notify the user (PushNotification if available) with city, landmark, and the preview path. Do NOT touch `zones.json`.
When the user approves (in chat; the main session then runs `merge_zones.py zones.json new.json known_cities.json`, removes the item from pending, marks the cell `published` with `handled.py add`, commits and pushes) the zone goes live within ~6 h on every device.
Auto-publish (no approval) only if the user explicitly switches this policy; then merge + push directly after step 5 and still notify.
