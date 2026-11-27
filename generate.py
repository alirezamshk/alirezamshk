#!/usr/bin/env python3
"""Config-driven profile card generator. Stdlib only — no third-party packages.

Reads config.json (+ stats.json when present, written by update_stats.py)
and emits one SVG card per theme into assets/.
"""
import base64
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def esc(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def load(name, default):
    path = os.path.join(ROOT, name)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def approx_w(text: str, size: int) -> int:
    """Rough text width estimate for sans-serif (good enough for pills)."""
    return int(len(str(text)) * size * 0.58)


def pill(x, y, label, fill, fg, size=13):
    w = approx_w(label, size) + 26
    return (
        f'<g><rect x="{x}" y="{y}" rx="{(size+10)//2}" ry="{(size+10)//2}" '
        f'width="{w}" height="{size+10}" fill="{fill}"/>'
        f'<text x="{x + w/2}" y="{y + size/2 + 4}" text-anchor="middle" '
        f'font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="{size}" '
        f'fill="{fg}">{esc(label)}</text></g>',
        w,
    )


def portrait_el(cfg, x, y, r):
    """Embed the portrait as base64 with a circular clip, if present."""
    src = cfg.get("portrait")
    if not src:
        return ""
    path = os.path.join(ROOT, src)
    if not os.path.exists(path):
        return ""
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    mime = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp"}.get(ext)
    if not mime:
        return ""
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return (
        f'<defs><clipPath id="p"><circle cx="{x}" cy="{y}" r="{r}"/></clipPath></defs>'
        f'<image x="{x-r}" y="{y-r}" width="{2*r}" height="{2*r}" '
        f'preserveAspectRatio="xMidYMid slice" clip-path="url(#p)" '
        f'href="data:image/{mime};base64,{b64}"/>'
    )


def build(cfg, theme_key, stats):
    t = cfg["themes"][theme_key]
    W, H, P = 860, 320, 36
    px = P + 44  # portrait center x (if portrait missing, name shifts left)

    has_portrait = bool(cfg.get("portrait")) and os.path.exists(
        os.path.join(ROOT, cfg["portrait"])
    )
    text_x = px + 84 if has_portrait else P
    text_w = W - text_x - P

    rows = [
        ("Repositories", stats.get("repos")),
        ("Stars", stats.get("stars")),
        ("Followers", stats.get("followers")),
        ("Contribs (1y)", stats.get("contributions")),
    ]
    stats_html = ""
    sx = text_x
    for label, val in rows:
        num = "—" if val is None else str(val)
        label_s, num_s = 11, 16
        chunk_w = max(approx_w(num, num_s), approx_w(label, label_s)) + 22
        stats_html += (
            f'<text x="{sx}" y="{H-40}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
            f'font-size="{num_s}" font-weight="700" fill="{t["text"]}">{esc(num)}</text>'
            f'<text x="{sx}" y="{H-22}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
            f'font-size="{label_s}" fill="{t["muted"]}">{esc(label)}</text>'
        )
        sx += chunk_w

    pills = []
    cxx = text_x
    for s in cfg["stack"]:
        el, w = pill(cxx, 188, s, t["pill"], t["text"])
        pills.append(el)
        cxx += w + 10

    langs = []
    lx = text_x
    for lang in cfg["languages"]:
        color = cfg["langColors"].get(lang, t["accent"])
        w = approx_w(lang, 13)
        langs.append(
            f'<circle cx="{lx+6}" cy="{222}" r="6" fill="{color}"/>'
            f'<text x="{lx+18}" y="{226}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
            f'font-size="13" fill="{t["muted"]}">{esc(lang)}</text>'
        )
        lx += w + 32

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Profile card for {esc(cfg["name"])}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{t["bg1"]}"/>
      <stop offset="1" stop-color="{t["bg2"]}"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="url(#bg)" stroke="{t["border"]}" stroke-width="2"/>
  {portrait_el(cfg, px, 128, 64) if has_portrait else ""}
  <text x="{text_x}" y="86" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="34" font-weight="800" fill="{t["text"]}">{esc(cfg["name"])}</text>
  <text x="{text_x}" y="118" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="18" font-weight="600" fill="{t["accent"]}">{esc(cfg["role"])}</text>
  <text x="{text_x}" y="146" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="14" fill="{t["muted"]}">{esc(cfg["host"])} · Since {esc(cfg["since"])}</text>
  <text x="{text_x}" y="172" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="14" fill="{t["muted"]}">{esc(cfg["focus"])}</text>
  {''.join(pills)}
  {''.join(langs)}
  <line x1="{text_x}" y1="{H-62}" x2="{W-P}" y2="{H-62}" stroke="{t["border"]}" stroke-width="1"/>
  {stats_html}
</svg>
'''


def main():
    cfg = load("config.json", {})
    stats = load("stats.json", {})
    for key in cfg.get("themes", {}):
        svg = build(cfg, key, stats)
        out = os.path.join(ROOT, cfg["themes"][key]["out"])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"wrote {out} ({len(svg)} bytes)")
    missing = cfg.get("portrait") and not os.path.exists(
        os.path.join(ROOT, cfg["portrait"])
    )
    if missing:
        print("note: portrait file not found — card rendered without photo", file=sys.stderr)


if __name__ == "__main__":
    main()
