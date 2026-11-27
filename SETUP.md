# Setup — how this profile works

## Files

- `config.json` — all card text (title, role, since year, host, focus, stack,
  languages, contact). Edit → `python3 generate.py` → commit & push.
- `assets/photo.jpg` — the headshot (600×600).
- `tools/make_ascii.swift` — macOS helper: background removal via Apple Vision
  + ASCII portrait. Run after replacing the photo:
  ```
  swift tools/make_ascii.swift assets/photo.jpg assets/ascii.txt
  ```
- `generate.py` — renders `assets/dark_mode.svg` + `assets/light_mode.svg`
  (stdlib Python only).
- `update_stats.py` — pulls live stats via the GitHub GraphQL API (stdlib only)
  and re-runs the generator. Needs `GH_TOKEN`; in Actions the default
  `GITHUB_TOKEN` is used automatically.
- `.github/workflows/update.yml` — daily cron + every push; commits refreshed
  SVGs.

## Local rebuild

```
python3 generate.py
```

## Manual full refresh (local)

```
GH_TOKEN=<your-pat> python3 update_stats.py
```
