#!/usr/bin/env python3
"""Config-driven neofetch-style profile card generator. Stdlib only.

Reads config.json (+ stats.json when present, written by update_stats.py)
and assets/ascii.txt, then emits one terminal-style SVG per theme.
Re-run tools/make_ascii.swift after changing the photo.
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))

RAMP = " .:-=+*#%@"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
ART_FS, ART_CW, ART_LH = 7, 4.2, 7.2      # portrait metrics
FS, CW, LH = 10, 6.0, 22                  # info column metrics
W = 860
PAD = 24
BULLET = "· "
RULE = "─"
DOT = "·"


def esc(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def load(name, default):
    path = os.path.join(ROOT, name)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def invert_row(row: str) -> str:
    """Mirror the density ramp so dark-mode shading reads correctly on light bg.
    ' ' means "no subject" and is kept as-is."""
    return "".join(
        RAMP[len(RAMP) - idx] if 0 < idx < len(RAMP) else ch
        for ch in row
        for idx in [RAMP.index(ch) if ch in RAMP else -1]
    )


def art_text(row: str, dense_color: str, dim_color: str) -> str:
    """Portrait row → tspans, coloring dense characters brighter."""
    runs, out = [], []
    cur, dense = "", None
    for ch in row:
        d = ch in RAMP[6:]
        if dense is None or d == dense:
            cur += ch
            dense = d
        else:
            out.append((cur, dense)); cur, dense = ch, d
    out.append((cur, dense))
    return "".join(
        f'<tspan fill="{dense_color if d else dim_color}">{esc(t)}</tspan>' for t, d in out
    )


def kv_tspans(key, value, L, t, bullet=True):
    """'· Key: ..... value' with the value right-aligned to the column edge."""
    prefix = BULLET if bullet else ""
    kp = f"{key}:"
    val = str(value)
    dots = max(3, L - len(prefix) - len(kp) - len(val))
    return (
        f'<tspan fill="{t["muted"]}">{esc(prefix)}</tspan>'
        f'<tspan fill="{t["accent"]}" font-weight="700">{esc(kp)}</tspan>'
        f'<tspan fill="{t["muted"]}">{esc(DOT * dots)}</tspan>'
        f'<tspan fill="{t["text"]}">{esc(val)}</tspan>'
    )


def stat_pair_tspans(k1, v1, k2, v2, L, t, mid):
    """'· Repos: ..... 7 | Stars: ..... 0' — two pairs per line."""
    def seg(key, val, start, end):
        val = str(val)
        dots = max(3, end - start - len(f"{key}:") - len(val))
        return [
            (f"{key}:", "accent"),
            (DOT * dots, "muted"),
            (val, "text"),
        ]
    parts = [(BULLET, "muted")] + seg(k1, v1, 2, mid)
    parts += [("  " + RULE + "  ", "muted")] + seg(k2, v2, mid + 5, L)
    return "".join(
        f'<tspan fill="{t[c]}" {"font-weight=\"700\" " if c == "accent" else ""}>{esc(p)}</tspan>'
        for p, c in parts
    )


def section_tspans(title, L, t):
    line = "─" * max(3, L - len(title) - 3)
    return (
        f'<tspan fill="{t["section"]}">{esc("— " + title + " ")}</tspan>'
        f'<tspan fill="{t["border"]}">{esc(line)}</tspan>'
    )


def header_tspans(title, L, t):
    line = "─" * max(3, L - len(title) - 1)
    return (
        f'<tspan fill="{t["accent"]}" font-weight="700">{esc(title)}</tspan>'
        f'<tspan fill="{t["border"]}">{esc(" " + line)}</tspan>'
    )


def info_lines(cfg, stats, L):
    """(kind, payload) rows; kind: header|kv|pair|section|blank"""
    year = datetime.date.today().year
    uptime = f"{year - int(cfg['since'])} years (since {cfg['since']})"
    rows = [("header", cfg["title"])]

    fields = [
        ("Role", cfg["role"]),
        ("Uptime", uptime),
        ("Host", cfg["host"]),
    ]
    if cfg.get("base"):
        fields.append(("Base", cfg["base"]))
    fields += [
        ("Stack", ", ".join(cfg["stack"])),
        ("Languages", ", ".join(cfg["languages"])),
        ("Focus", cfg["focus"]),
    ]
    rows += [("kv", (k, v)) for k, v in fields]

    rows.append(("blank", None))
    rows.append(("section", "Contact"))
    for k, v in cfg.get("contact", {}).items():
        if v:
            rows.append(("kv", (k, v)))

    rows.append(("blank", None))
    rows.append(("section", "GitHub Stats"))
    mid = int(L * 0.52)
    rows.append(("pair", ("Repos", stats.get("repos", "—"), "Stars", stats.get("stars", "—"))))
    rows.append(("pair", ("Commits (1y)", stats.get("contributions", "—"), "Followers", stats.get("followers", "—"))))
    return rows


def build(cfg, theme_key, stats, art):
    t = cfg["themes"][theme_key]
    cols = len(art[0])
    art_w = cols * ART_CW
    art_x, art_y0 = PAD, 34

    right_x = PAD + art_w + 30
    right_end = W - PAD
    L = int((right_end - right_x) / CW)

    info = info_lines(cfg, stats, L)
    right_bottom = 48 + len(info) * LH
    art_bottom = art_y0 + len(art) * ART_LH
    H = int(max(art_bottom, right_bottom) + 26)

    # header: title bar dots
    title_bar = (
        f'<circle cx="20" cy="16" r="4" fill="#ff5f57"/>'
        f'<circle cx="34" cy="16" r="4" fill="#febc2e"/>'
        f'<circle cx="48" cy="16" r="4" fill="#28c840"/>'
    )

    # portrait (light theme uses the mirrored ramp, not a negative)
    portrait = []
    for i, row in enumerate(art):
        if theme_key == "light":
            row = invert_row(row)
        y = art_y0 + (i + 1) * ART_LH - 1.5
        portrait.append(
            f'<text x="{art_x}" y="{y:.1f}" xml:space="preserve" font-family="{FONT}" '
            f'font-size="{ART_FS}">{art_text(row, t["section"], t["muted"])}</text>'
        )

    # info column
    info_svg = []
    for i, (kind, payload) in enumerate(info):
        y = 48 + i * LH
        if kind == "blank":
            continue
        if kind == "header":
            body = header_tspans(payload, L, t)
        elif kind == "section":
            body = section_tspans(payload, L, t)
        elif kind == "kv":
            body = kv_tspans(payload[0], payload[1], L, t)
        else:
            body = stat_pair_tspans(payload[0], payload[1], payload[2], payload[3], L, t, mid := int(L * 0.52))
        info_svg.append(
            f'<text x="{right_x}" y="{y}" xml:space="preserve" font-family="{FONT}" '
            f'font-size="{FS}">{body}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Neofetch-style terminal card for {esc(cfg["handle"])} — {esc(cfg["role"])}">
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="2"/>
  {title_bar}
  {''.join(portrait)}
  {''.join(info_svg)}
</svg>
'''


def main():
    cfg = load("config.json", {})
    stats = load("stats.json", {})
    art_path = os.path.join(ROOT, cfg.get("ascii", "assets/ascii.txt"))
    if not os.path.exists(art_path):
        print("error: ASCII portrait missing — run tools/make_ascii.swift first", file=sys.stderr)
        sys.exit(1)
    with open(art_path, encoding="utf-8") as f:
        art = f.read().rstrip("\n").split("\n")

    for key in cfg.get("themes", {}):
        svg = build(cfg, key, stats, art)
        out = os.path.join(ROOT, cfg["themes"][key]["out"])
        with open(out, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"wrote {out} ({len(svg)} bytes)")
    if not cfg.get("base"):
        print("note: 'base' is empty — Base line omitted", file=sys.stderr)


if __name__ == "__main__":
    main()
