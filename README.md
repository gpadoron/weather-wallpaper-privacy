# weather-wallpaper-privacy

Public files for the Outside weather-wallpaper app:

- `index.html`: the app's privacy policy (Hebrew and English).
- `zones.json`: remote city "zones" (landmark scenes) that the app downloads and merges over its built-in zones.
- `flags.json`: remote flags (kill switch for zones, reporting settings).
- `known_cities.json`: ids of the built-in cities that a zone's `parent` must match.
- `zones_pending.json`, `previews/`: zone drafts and their preview images.
- `zones_handled.json`: which demand cells were already handled, stored only as keyed hashes (no locations).
- `zones-tools/`: Python tools that draw, validate, preview and merge zones.

How zones are added: see [ZONES_PROCESS.md](ZONES_PROCESS.md).
