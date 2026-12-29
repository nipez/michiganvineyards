#!/usr/bin/env python3
"""Inject static winery profile links into directory.html.

The directory grid is normally filled by client-side JS from
scripts/wineries-data.js. Crawlers that see the empty #wineryGrid miss
every /wineries/<slug> URL. This script pre-renders the same cards into
the served HTML (featured first, then A→Z). Existing JS still replaces
the grid when filters/map/search run.

Idempotent. Run from repo root:
  python3 scripts/inject-directory-static-cards.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "wineries_data.json").read_text())
DIRECTORY = ROOT / "directory.html"
PAGES = {p.stem for p in (ROOT / "wineries").glob("*.html")}

REGION_COLORS = {
    "Old Mission": "var(--old-mission)",
    "Leelanau": "var(--leelanau)",
    "Lake Michigan Shore": "var(--lake-shore)",
    "Fennville": "var(--fennville)",
    "Tip of the Mitt": "var(--tip-mitt)",
    "Southeast Michigan": "var(--southeast)",
    "Upper Peninsula": "var(--up)",
    "Central Michigan": "var(--central)",
    "Northeast Michigan": "var(--central)",
    "West Michigan": "#4A6A5A",
    "Thumb & Sunrise Coast": "#6A5A4A",
}

REGION_KEYS = {
    "Old Mission": "old-mission",
    "Leelanau": "leelanau",
    "Lake Michigan Shore": "lake-michigan-shore",
    "Fennville": "fennville",
    "Tip of the Mitt": "tip-of-the-mitt",
    "Southeast Michigan": "southeast-michigan",
    "Upper Peninsula": "upper-peninsula",
    "Central Michigan": "central-michigan",
    "Northeast Michigan": "northeast-michigan",
    "West Michigan": "west-michigan",
    "Thumb & Sunrise Coast": "thumb-sunrise-coast",
}

REGION_PHOTOS = {
    "central-michigan": [
        "/images/regions/central-michigan-1.webp",
        "/images/regions/central-michigan-2.webp",
        "/images/regions/central-michigan-3.webp",
    ],
    "fennville": [
        "/images/regions/fennville-1.webp",
        "/images/regions/fennville-2.webp",
        "/images/regions/fennville-3.webp",
    ],
    "lake-michigan-shore": [
        "/images/regions/lake-michigan-shore-1.webp",
        "/images/regions/lake-michigan-shore-2.webp",
        "/images/regions/lake-michigan-shore-3.webp",
        "/images/regions/lake-michigan-shore-4.webp",
    ],
    "leelanau": [
        "/images/regions/leelanau-1.webp",
        "/images/regions/leelanau-2.webp",
        "/images/regions/leelanau-3.webp",
        "/images/regions/leelanau-4.webp",
    ],
    "northeast-michigan": [
        "/images/regions/northeast-michigan-1.webp",
        "/images/regions/northeast-michigan-2.webp",
        "/images/regions/northeast-michigan-3.webp",
    ],
    "old-mission": [
        "/images/regions/old-mission-1.webp",
        "/images/regions/old-mission-2.webp",
        "/images/regions/old-mission-3.webp",
        "/images/regions/old-mission-4.webp",
    ],
    "southeast-michigan": [
        "/images/regions/southeast-michigan-1.webp",
        "/images/regions/southeast-michigan-2.webp",
        "/images/regions/southeast-michigan-3.webp",
    ],
    "thumb-sunrise-coast": [
        "/images/regions/thumb-sunrise-coast-1.webp",
        "/images/regions/thumb-sunrise-coast-2.webp",
        "/images/regions/thumb-sunrise-coast-3.webp",
    ],
    "tip-of-the-mitt": [
        "/images/regions/tip-of-the-mitt-1.webp",
        "/images/regions/tip-of-the-mitt-2.webp",
        "/images/regions/tip-of-the-mitt-3.webp",
    ],
    "upper-peninsula": [
        "/images/regions/upper-peninsula-1.webp",
        "/images/regions/upper-peninsula-2.webp",
        "/images/regions/upper-peninsula-3.webp",
        "/images/regions/upper-peninsula-4.webp",
    ],
    "west-michigan": [
        "/images/regions/west-michigan-1.webp",
        "/images/regions/west-michigan-2.webp",
        "/images/regions/west-michigan-3.webp",
    ],
}

PALETTES = [
    "linear-gradient(135deg,#3A5A3E 0%,#2A4A2E 40%,#4A5A3E 100%)",
    "linear-gradient(135deg,#4A3A2E 0%,#6A5A4E 50%,#5A4A3E 100%)",
    "linear-gradient(135deg,#2A3A4A 0%,#3A4A5A 50%,#2A3A4A 100%)",
    "linear-gradient(135deg,#5A3A4A 0%,#4A2A3A 50%,#3A1A2A 100%)",
    "linear-gradient(135deg,#3A4A2A 0%,#5A6A4A 50%,#4A5A3A 100%)",
    "linear-gradient(135deg,#4A4A3A 0%,#6A6A5A 50%,#5A5A4A 100%)",
]

GRID_RE = re.compile(
    r'(<div class="winery-grid" id="wineryGrid">)(.*?)(</div>\s*<div class="directory-map")',
    re.S,
)

LOC_SVG = (
    '<svg width="11" height="11" fill="none" stroke="currentColor" stroke-width="1.5">'
    '<path d="M5.5 10S1 6.5 1 4a4.5 4.5 0 019 0c0 2.5-4.5 6-4.5 6z"/>'
    '<circle cx="5.5" cy="4" r="1.5"/></svg>'
)
CLOCK_SVG = (
    '<svg width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5">'
    '<circle cx="6" cy="6" r="5"/><path d="M6 3.5v2.5l2 1.5"/></svg>'
)
ARROW_SVG = (
    '<svg width="11" height="11" fill="none" stroke="currentColor" stroke-width="2">'
    '<path d="M3 5.5h6M6 2.5l3 3-3 3"/></svg>'
)


def rc_class(region: str) -> str:
    return "rc-" + re.sub(
        r"(^-|-)$",
        "",
        re.sub(r"[^a-z0-9]+", "-", region.lower().replace("&", "")),
    )


def region_key(region: str) -> str:
    return REGION_KEYS.get(region) or rc_class(region)


def card_html(w: dict, region_index: int, lead: bool) -> str:
    slug = w["slug"]
    name = html.escape(w["name"])
    wtype = html.escape(w.get("type") or "")
    city = html.escape(w.get("city") or "")
    hours = html.escape(w.get("hours") or "")
    badge = html.escape(w.get("badge") or "")
    known = [html.escape(k) for k in (w.get("known") or [])[:4]]
    known_html = ", ".join(known)
    region = w.get("region") or ""
    rc = REGION_COLORS.get(region, "var(--forest)")
    rkey = region_key(region)
    photos = REGION_PHOTOS.get(rkey) or []
    photo = photos[region_index % len(photos)] if photos else None
    bg = PALETTES[hash(slug) % len(PALETTES)]
    img = (
        f'<img src="{html.escape(photo)}" alt="{html.escape(region)} wine country" '
        f'loading="lazy" decoding="async" width="800" height="500"/>'
        if photo
        else ""
    )
    badge_html = f'<span class="winery-badge">{badge}</span>' if badge else ""
    lead_cls = " lead" if lead else ""
    return (
        f'<a class="winery-card{lead_cls}" href="/wineries/{html.escape(slug)}">'
        f'<div class="winery-img">'
        f'<div class="winery-img-inner" style="background:{bg};">{img}</div>'
        f'<div class="winery-img-overlay" aria-hidden="true"></div>'
        f"{badge_html}"
        f'<span class="winery-region-tag {rc_class(region)}" style="color:{rc};">'
        f"{html.escape(region)}</span>"
        f"</div>"
        f'<div class="winery-info">'
        f'<h3 class="winery-name">{name}</h3>'
        f'<div class="winery-type">{wtype}</div>'
        f'<div class="winery-city">{LOC_SVG}{city}</div>'
        f'<div class="winery-known">Known for: <strong>{known_html}</strong></div>'
        f'<div class="winery-hours">{CLOCK_SVG}{hours}</div>'
        f'<span class="winery-link">View Details {ARROW_SVG}</span>'
        f"</div></a>\n"
    )


def main() -> None:
    missing = sorted({w["slug"] for w in DATA} - PAGES)
    extra = sorted(PAGES - {w["slug"] for w in DATA})
    if missing:
        print("WARNING: data entries with no profile page:")
        for s in missing:
            print(f"  - {s}")
    if extra:
        print("WARNING: profile pages with no directory data:")
        for s in extra:
            print(f"  - {s}")

    ordered = sorted(
        DATA,
        key=lambda w: (0 if w.get("featured") else 1, w["name"].lower()),
    )
    region_idx: dict[str, int] = {}
    cards: list[str] = []
    for i, w in enumerate(ordered):
        rkey = region_key(w.get("region") or "")
        rindex = region_idx.get(rkey, 0)
        region_idx[rkey] = rindex + 1
        cards.append(card_html(w, rindex, lead=(i == 0)))

    inner = (
        "\n<!-- Static winery profile links for crawlers; JS enhances/filters on load. -->\n"
        + "".join(cards)
    )

    html_text = DIRECTORY.read_text()
    match = GRID_RE.search(html_text)
    if not match:
        raise SystemExit("Could not find #wineryGrid in directory.html")
    updated = GRID_RE.sub(match.group(1) + inner + match.group(3), html_text, count=1)
    DIRECTORY.write_text(updated)
    linked = len(ordered)
    print(f"Injected {linked} static winery cards into directory.html")
    if missing:
        print(f"{len(missing)} data rows still lack a profile page (listed above).")
    else:
        print("Every directory winery has a matching /wineries/<slug> profile page.")


if __name__ == "__main__":
    main()
