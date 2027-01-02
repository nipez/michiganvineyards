#!/usr/bin/env python3
"""Generate /wineries-near town landing pages from wineries_data.json.

Idempotent. Run from repo root:
  python3 scripts/generate-town-pages.py

Also:
  - writes wineries-near/index.html
  - patches wineries/*.html with "More wineries near {Town}" when a page exists
  - inserts new URLs into sitemap.xml
"""
from __future__ import annotations

import html
import json
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "wineries-near"
DATA = json.loads((ROOT / "wineries_data.json").read_text())
COORDS = json.loads((ROOT / "city_coords.json").read_text())
TODAY = date.today().isoformat()

DEFAULT_RADIUS_MI = 20.0
# Chicago is ~54+ miles from the nearest Michigan tasting rooms.
SPECIAL_RADIUS = {
    "Chicago": 80.0,
}

# Skip non-town place names that appear in city_coords / winery cities.
SKIP_TOWNS = {
    "Sanilac County",
}

# Towns outside Michigan. Chicago is the only current out-of-state guide.
OUT_OF_STATE_TOWNS = {
    "Chicago",
}

# Always include these search towns when coords + nearby wineries exist.
PRIORITY_TOWNS = [
    "St. Joseph",
    "Benton Harbor",
    "Coloma",
    "South Haven",
    "New Buffalo",
    "Paw Paw",
    "Kalamazoo",
    "Saugatuck",
    "Fennville",
    "Traverse City",
    "Suttons Bay",
    "Ludington",
    "Chicago",
    "Baroda",
    "Petoskey",
    "Lake Leelanau",
    "Grand Rapids",
    "Holland",
    "Douglas",
]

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

REGION_COLORS = {
    "Old Mission": "#8B5E3C",
    "Leelanau": "#3A6B4A",
    "Lake Michigan Shore": "#3A5A7A",
    "Fennville": "#6A4A7A",
    "Tip of the Mitt": "#5A7A5A",
    "Southeast Michigan": "#7A5A3A",
    "Upper Peninsula": "#4A6A6A",
    "Central Michigan": "#5A5A3A",
    "Northeast Michigan": "#5A5A3A",
    "West Michigan": "#4A6A5A",
    "Thumb & Sunrise Coast": "#6A5A4A",
}

REGION_LINKS = {
    "Old Mission": [
        ("Old Mission Peninsula Wine Trail", "/wine-trails/old-mission"),
        ("Old Mission region guide", "/regions#old-mission"),
    ],
    "Leelanau": [
        ("Leelanau Peninsula Wine Trail", "/wine-trails/leelanau"),
        ("Leelanau region guide", "/regions#leelanau"),
    ],
    "Lake Michigan Shore": [
        ("Lake Michigan Shore Wine Trail", "/wine-trails/lake-michigan-shore"),
        ("Lake Michigan Shore region", "/regions#lake-michigan-shore"),
        ("Southwest Michigan wineries guide", "/the-vine/southwest-michigan-wineries"),
    ],
    "Fennville": [
        ("Fennville wine country guide", "/fennville"),
        ("Lake Michigan Shore Wine Trail", "/wine-trails/lake-michigan-shore"),
    ],
    "Tip of the Mitt": [
        ("Petoskey wine region", "/wine-trails/petoskey"),
        ("Tip of the Mitt region", "/regions#tip-of-the-mitt"),
    ],
    "Southeast Michigan": [
        ("River Raisin Wine Trail", "/wine-trails/river-raisin"),
        ("Southeast Michigan region", "/regions#southeast-michigan"),
    ],
    "Upper Peninsula": [
        ("U.P. Wine Trail", "/wine-trails/upper-peninsula"),
        ("Upper Peninsula region", "/regions#upper-peninsula"),
    ],
    "West Michigan": [
        ("West Michigan region", "/regions#west-michigan"),
        ("All wine trails", "/wine-trails"),
    ],
    "Central Michigan": [
        ("Central Michigan region", "/regions#central-michigan"),
    ],
    "Northeast Michigan": [
        ("Northeast Michigan region", "/regions#northeast-michigan"),
    ],
    "Thumb & Sunrise Coast": [
        ("Thumb & Sunrise Coast region", "/regions#thumb-sunrise-coast"),
    ],
}

TOWN_NEAR_LINK_RE = re.compile(
    r'\n?<p class="town-near-link"[^>]*>.*?</p>\n?',
    re.S,
)


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def slugify(name: str) -> str:
    s = name.lower().replace("&", " and ").replace("'", "").replace("'", "")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def region_key(region: str) -> str:
    if region in REGION_KEYS:
        return REGION_KEYS[region]
    return (
        str(region or "")
        .lower()
        .replace("&", "")
        .replace(" ", "-")
        .replace("--", "-")
        .strip("-")
    )


def hash_slug(slug: str) -> int:
    h = 0
    for ch in slug:
        h = ((h << 5) - h) + ord(ch)
        h &= 0xFFFFFFFF
        if h >= 0x80000000:
            h -= 0x100000000
    return abs(h)


def card_photo(winery: dict, region_index: int) -> str | None:
    if winery.get("photo"):
        return winery["photo"]
    key = region_key(winery.get("region") or "")
    photos = REGION_PHOTOS.get(key) or []
    if not photos:
        return None
    return photos[region_index % len(photos)]


def rc_class(region: str) -> str:
    return "rc-" + region_key(region)


def miles_label(d: float) -> str:
    if d < 0.5:
        return "In town"
    if d < 10:
        return f"{d:.1f} mi"
    return f"{d:.0f} mi"


def pick_towns() -> list[dict]:
    """Return town dicts with coords, radius, and nearby winery list."""
    candidates: set[str] = set()
    for w in DATA:
        city = w.get("city")
        if city:
            candidates.add(city)
    for t in PRIORITY_TOWNS:
        candidates.add(t)
    for t in list(COORDS.keys()):
        # Only auto-include city_coords towns that are winery cities or priority.
        pass

    towns: list[dict] = []
    for name in sorted(candidates):
        if name in SKIP_TOWNS:
            continue
        if name not in COORDS:
            print(f"skip (no coords): {name}")
            continue
        lat = COORDS[name]["lat"]
        lng = COORDS[name]["lng"]
        radius = SPECIAL_RADIUS.get(name, DEFAULT_RADIUS_MI)
        nearby = []
        for w in DATA:
            if w.get("lat") is None or w.get("lng") is None:
                continue
            d = haversine(lat, lng, w["lat"], w["lng"])
            if d <= radius:
                nearby.append({**w, "_distance": d})
        nearby.sort(key=lambda x: x["_distance"])
        in_town = sum(1 for w in nearby if w.get("city") == name)
        if len(nearby) < 3 and name not in PRIORITY_TOWNS:
            continue
        if len(nearby) < 3:
            print(f"skip priority (only {len(nearby)} nearby): {name}")
            continue
        towns.append(
            {
                "name": name,
                "slug": slugify(name),
                "lat": lat,
                "lng": lng,
                "radius": radius,
                "nearby": nearby,
                "in_town": in_town,
                "is_priority": name in PRIORITY_TOWNS,
            }
        )
    towns.sort(key=lambda t: t["name"].lower())
    return towns


def dominant_region(nearby: list[dict]) -> str:
    counts = Counter(w.get("region") or "Michigan" for w in nearby)
    return counts.most_common(1)[0][0]


def intro_copy(town: dict) -> tuple[str, str]:
    """Return (hero_desc, body_paragraph)."""
    name = town["name"]
    nearby = town["nearby"]
    n = len(nearby)
    dmin = nearby[0]["_distance"]
    dmax = nearby[-1]["_distance"]
    region = dominant_region(nearby)
    radius = town["radius"]
    in_town = town["in_town"]

    if name == "Chicago":
        hero = (
            f"{n} Michigan tasting rooms within about {int(radius)} miles of Chicago — "
            f"mostly along the Lake Michigan Shore, from roughly {miles_label(dmin)} away."
        )
        body = (
            f"Looking for Michigan wineries near Chicago? The closest rooms sit in southwest "
            f"Michigan wine country, about {miles_label(dmin)} from downtown. Below are {n} "
            f"tasting rooms within {int(radius)} miles, sorted by distance — a natural day trip "
            f"or weekend along the Lake Michigan Shore Wine Trail."
        )
        return hero, body


    if name == "Fennville":
        hero = (
            f"{n} tasting rooms within {int(radius)} miles of Fennville"
            + (f", including {in_town} in town" if in_town else "")
            + f". Distances range from {miles_label(dmin)} to {miles_label(dmax)}."
        )
        body = (
            f"Fennville sits in a nested AVA inside Lake Michigan Shore wine country. "
            f"This page lists {n} nearby tasting rooms sorted by distance. For the fuller "
            f"Fennville story — grapes, lodging ideas, and the AVA — see our "
            f'<a href="/fennville">Fennville wine country guide</a>.'
        )
        return hero, body

    where = f"in the {region} region" if region else "across Michigan wine country"
    in_bit = f", including {in_town} right in {name}" if in_town else ""
    hero = (
        f"{n} tasting rooms within {int(radius)} miles of {name}{in_bit}. "
        f"Distances range from {miles_label(dmin)} to {miles_label(dmax)}."
    )
    body = (
        f"Plan a tasting day around {name}, Michigan. We found {n} wineries and tasting rooms "
        f"within about {int(radius)} miles{in_bit}, mostly {where}. "
        f"They are sorted by distance below — confirm hours on each winery page before you go."
    )
    return hero, body


def meta_bits(town: dict) -> tuple[str, str]:
    name = town["name"]
    n = len(town["nearby"])
    radius = int(town["radius"])
    if name == "Chicago":
        title = (
            f"Michigan Wineries Near Chicago: {n} Tasting Rooms Within {radius} Miles "
            f"| MichiganVineyards.com"
        )
        desc = (
            f"Michigan wineries near Chicago — {n} tasting rooms within about {radius} miles, "
            f"sorted by distance along the Lake Michigan Shore. Hours, wines, and maps."
        )
        return title, desc
    title = (
        f"Wineries near {name}, MI: {n} Tasting Rooms Within {radius} Miles "
        f"| MichiganVineyards.com"
    )
    desc = (
        f"Wineries near {name}, Michigan — {n} tasting rooms within about {radius} miles, "
        f"sorted by distance. Hours, what they are known for, and links to each winery page."
    )
    return title, desc


def winery_card_html(w: dict, region_index: int) -> str:
    dist = w["_distance"]
    dist_html = (
        f'<span class="winery-distance">{esc(miles_label(dist))}</span>'
        if dist >= 0.05
        else '<span class="winery-distance">In town</span>'
    )
    photo = card_photo(w, region_index)
    if photo:
        img_inner = (
            f'<div class="winery-img-inner">'
            f'<img src="{esc(photo)}" alt="" loading="lazy" decoding="async"/>'
            f'<div class="winery-img-overlay"></div></div>'
        )
    else:
        img_inner = (
            '<div class="winery-img-inner" style="background:linear-gradient(135deg,#3A5A3E,#2A4A2E);">'
            '<div class="winery-img-overlay"></div></div>'
        )
    badge = (
        f'<span class="winery-badge">{esc(w["badge"])}</span>' if w.get("badge") else ""
    )
    rc = REGION_COLORS.get(w.get("region") or "", "#1B3A2D")
    known = w.get("known") or []
    if isinstance(known, list):
        known_s = ", ".join(known[:4])
    else:
        known_s = str(known)
    hours = w.get("hours") or "Check winery page"
    return f"""<a class="winery-card" href="/wineries/{esc(w['slug'])}">
  <div class="winery-img">{img_inner}{badge}<span class="winery-region-tag {esc(rc_class(w.get('region') or ''))}" style="color:{esc(rc)};">{esc(w.get('region') or '')}</span></div>
  <div class="winery-info">
    <h3 class="winery-name">{esc(w['name'])}</h3>
    <div class="winery-type">{esc(w.get('type') or 'Winery')}</div>
    <div class="winery-city"><svg width="11" height="11" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M5.5 10S1 6.5 1 4a4.5 4.5 0 019 0c0 2.5-4.5 6-4.5 6z"/><circle cx="5.5" cy="4" r="1.5"/></svg>{esc(w.get('city') or '')}{dist_html}</div>
    <div class="winery-known">Known for: <strong>{esc(known_s)}</strong></div>
    <div class="winery-hours"><svg width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="6" cy="6" r="5"/><path d="M6 3.5v2.5l2 1.5"/></svg>{esc(hours)}</div>
    <span class="winery-link">View Details <svg width="11" height="11" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 5.5h7M6 2l3.5 3.5L6 9"/></svg></span>
  </div>
</a>"""


def nearby_town_links(town: dict, all_towns: list[dict], limit: int = 5) -> str:
    others = []
    for t in all_towns:
        if t["slug"] == town["slug"]:
            continue
        d = haversine(town["lat"], town["lng"], t["lat"], t["lng"])
        others.append((d, t))
    others.sort(key=lambda x: x[0])
    picks = [t for _, t in others[:limit]]
    if not picks:
        return ""
    links = "\n".join(
        f'      <a href="/wineries-near/{esc(t["slug"])}">Wineries near {esc(t["name"])} '
        f'<span>({len(t["nearby"])})</span></a>'
        for t in picks
    )
    return f"""<section class="section nearby-towns reveal">
  <div class="section-header">
    <div class="section-tag">Nearby towns</div>
    <h2 class="section-title">More town guides nearby</h2>
    <p class="section-subtitle">Hop to another Michigan town with tasting rooms close by.</p>
  </div>
  <div class="town-chip-grid">
{links}
  </div>
</section>"""


def region_link_row(region: str, town_name: str) -> str:
    links = list(REGION_LINKS.get(region) or [("All wine regions", "/regions")])
    if town_name == "Fennville" and not any(h == "/fennville" for _, h in links):
        links.insert(0, ("Fennville wine country guide", "/fennville"))
    # Deduplicate while preserving order
    seen = set()
    uniq = []
    for label, href in links:
        if href in seen:
            continue
        seen.add(href)
        uniq.append((label, href))
    items = "\n".join(
        f'      <a class="btn-secondary" href="{esc(href)}" style="color:var(--forest);border-color:rgba(27,58,45,0.25);">{esc(label)}</a>'
        for label, href in uniq
    )
    return items


SHARED_CSS = """
*,*::before,*::after{margin:0;padding:0;box-sizing:border-box;}
:root{
  --forest:#1B3A2D;--forest-deep:#0F2419;--forest-light:#2A5040;
  --burgundy:#6B2D3E;--gold:#C9A96E;--gold-light:#D4BC8B;--gold-warm:#B8943F;
  --cream:#F5F0E8;--cream-dark:#EDE6D8;
  --sage:#8FA68F;--sage-light:#B8CCB0;
  --charcoal:#2C2420;--text:#3A3330;--text-light:#7A7068;--white:#FEFCF9;
  --old-mission:#8B5E3C;--leelanau:#3A6B4A;--lake-shore:#3A5A7A;--fennville:#6A4A7A;--tip-mitt:#5A7A5A;--southeast:#7A5A3A;--up:#4A6A6A;--central:#5A5A3A;
}
html{scroll-behavior:smooth;font-size:17px;}
body{font-family:'Inter',sans-serif;color:var(--text);background:var(--white);overflow-x:hidden;}
svg{flex-shrink:0;}
[id]{scroll-margin-top:96px;}

.top-bar{background:var(--forest-deep);color:var(--sage-light);font-size:0.72rem;letter-spacing:0.1em;text-transform:uppercase;padding:9px 0;text-align:center;}
.top-bar a{color:var(--gold-light);text-decoration:none;}.top-bar a:hover{text-decoration:underline;}

nav{position:sticky;top:0;z-index:100;background:rgba(254,252,249,0.96);backdrop-filter:blur(12px);border-bottom:1px solid rgba(27,58,45,0.06);transition:box-shadow 0.3s;}
nav.scrolled{box-shadow:0 2px 30px rgba(27,58,45,0.08);}
.nav-inner{max-width:1340px;margin:0 auto;padding:0 40px;display:flex;align-items:center;justify-content:space-between;height:72px;}
.logo{display:flex;align-items:center;gap:12px;text-decoration:none;}
.logo-icon{width:36px;height:36px;background:var(--forest);border-radius:50%;display:flex;align-items:center;justify-content:center;}
.logo-icon::after{content:'';width:10px;height:10px;border:2px solid var(--gold);border-radius:50% 0 50% 50%;transform:rotate(-45deg);display:block;}
.logo-text{display:flex;flex-direction:column;line-height:1;}
.logo-main{font-family:'Inter',sans-serif;font-size:1.35rem;font-weight:600;color:var(--forest);letter-spacing:-0.01em;}
.logo-sub{font-family:'Inter',sans-serif;font-size:0.56rem;letter-spacing:0.28em;text-transform:uppercase;color:var(--gold-warm);margin-top:2px;}
.nav-links{display:flex;gap:22px;list-style:none;align-items:center;}
.nav-links a{text-decoration:none;font-size:0.78rem;font-weight:500;letter-spacing:0.04em;text-transform:uppercase;color:var(--text);position:relative;padding:4px 0;transition:color 0.3s;}
.nav-links a::after{content:'';position:absolute;bottom:-2px;left:0;width:0;height:1.5px;background:var(--gold);transition:width 0.3s;}
.nav-links a:hover{color:var(--forest);}.nav-links a:hover::after{width:100%;}
.nav-links a.active{color:var(--forest);}.nav-links a.active::after{width:100%;}
.nav-cta{background:var(--forest)!important;color:var(--cream)!important;padding:10px 22px!important;border-radius:4px;font-size:0.74rem!important;letter-spacing:0.06em!important;transition:background 0.3s!important;}
.nav-cta:hover{background:var(--forest-light)!important;}.nav-cta::after{display:none!important;}
.nav-toggle{display:none;background:none;border:none;cursor:pointer;padding:8px;}

.page-hero{position:relative;min-height:46vh;display:flex;align-items:flex-end;overflow:hidden;}
.page-hero-bg{position:absolute;inset:0;background-size:cover;background-position:center;background-color:#1B3A2D;transform:scale(1.02);animation:heroDrift 18s ease-in-out infinite alternate;}
.page-hero-bg::before{content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(15,36,25,0.35) 0%,rgba(15,36,25,0.55) 38%,rgba(15,36,25,0.92) 100%);}
.page-hero-content{position:relative;z-index:2;max-width:1340px;width:100%;margin:0 auto;padding:90px 40px 56px;}
.page-hero-brand{font-family:'Inter',sans-serif;font-size:0.68rem;letter-spacing:0.28em;text-transform:uppercase;color:var(--gold-light);margin-bottom:14px;opacity:0;animation:fadeUp .7s .1s forwards;}
.page-hero-tag{display:inline-flex;align-items:center;gap:12px;font-size:0.66rem;letter-spacing:0.28em;text-transform:uppercase;color:var(--gold);margin-bottom:16px;opacity:0;animation:fadeUp .7s .2s forwards;}
.page-hero-tag::before,.page-hero-tag::after{content:'';width:28px;height:1px;background:var(--gold);opacity:.5;}
.page-hero h1{font-family:'Inter',sans-serif;font-size:clamp(2.1rem,4.5vw,3.2rem);font-weight:800;line-height:1.12;color:var(--cream);max-width:820px;opacity:0;animation:fadeUp .7s .35s forwards;}
.page-hero h1 em{font-style:normal;font-weight:700;color:var(--gold-light);}
.page-hero-desc{font-family:'Inter',sans-serif;font-size:clamp(1rem,1.6vw,1.2rem);line-height:1.65;color:rgba(245,240,232,0.72);margin-top:16px;max-width:620px;opacity:0;animation:fadeUp .7s .5s forwards;}
.hero-cta{display:flex;flex-wrap:wrap;gap:12px;margin-top:28px;opacity:0;animation:fadeUp .7s .65s forwards;}
.btn-primary,.btn-secondary{display:inline-flex;align-items:center;gap:8px;padding:13px 24px;border-radius:4px;font-family:'Inter',sans-serif;font-size:0.78rem;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;text-decoration:none;transition:all .25s;}
.btn-primary{background:var(--gold);color:var(--forest-deep);}
.btn-primary:hover{background:var(--gold-light);transform:translateY(-1px);}
.btn-secondary{background:transparent;color:var(--cream);border:1px solid rgba(245,240,232,0.35);}
.btn-secondary:hover{border-color:var(--gold);color:var(--gold-light);}

.breadcrumbs{max-width:1340px;margin:0 auto;padding:14px 40px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:0.76rem;color:var(--text-light);}
.breadcrumbs a{color:var(--text-light);text-decoration:none;transition:color .3s;}.breadcrumbs a:hover{color:var(--forest);}
.breadcrumbs .sep{opacity:.4;}.breadcrumbs .current{color:var(--forest);font-weight:500;}

.section{max-width:1340px;margin:0 auto;padding:56px 40px;}
.section-tag{font-size:.66rem;font-weight:600;letter-spacing:.18em;text-transform:uppercase;color:var(--gold-warm);margin-bottom:10px;}
.section-title{font-family:'Inter',sans-serif;font-size:clamp(1.55rem,2.6vw,2.15rem);font-weight:700;color:var(--forest);line-height:1.2;margin-bottom:10px;}
.section-subtitle{font-family:'Inter',sans-serif;font-size:1.05rem;color:var(--text-light);line-height:1.65;max-width:680px;}
.section-header{margin-bottom:32px;}
.intro-copy p{font-size:0.98rem;line-height:1.8;color:var(--text);margin-bottom:16px;max-width:760px;}
.intro-copy p:last-child{margin-bottom:0;}
.intro-copy a{color:var(--forest);font-weight:600;text-decoration:none;border-bottom:1px solid rgba(27,58,45,0.2);}
.intro-copy a:hover{border-bottom-color:var(--gold);}

.winery-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;}
.winery-card{background:var(--white);border-radius:8px;overflow:hidden;transition:transform .3s,box-shadow .3s;border:1px solid rgba(27,58,45,0.06);text-decoration:none;color:inherit;display:flex;flex-direction:column;}
.winery-card:hover{transform:translateY(-3px);box-shadow:0 10px 36px rgba(27,58,45,0.1);}
.winery-img{height:170px;position:relative;overflow:hidden;flex-shrink:0;}
.winery-img-inner{width:100%;height:100%;background-size:cover;background-position:center;transition:transform .5s;position:relative;}
.winery-img-inner img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .5s;}
.winery-card:hover .winery-img-inner,.winery-card:hover .winery-img-inner img{transform:scale(1.04);}
.winery-img-overlay{position:absolute;inset:0;z-index:1;pointer-events:none;background:linear-gradient(180deg,rgba(15,36,25,0.28) 0%,rgba(15,36,25,0.08) 42%,rgba(15,36,25,0.45) 100%);}
.winery-badge{position:absolute;top:12px;left:12px;background:var(--forest);color:var(--gold-light);font-size:.58rem;letter-spacing:.1em;text-transform:uppercase;padding:3px 9px;border-radius:3px;z-index:2;font-weight:600;}
.winery-region-tag{position:absolute;top:12px;right:12px;background:rgba(255,255,255,0.92);font-size:.58rem;letter-spacing:.06em;text-transform:uppercase;padding:3px 9px;border-radius:3px;z-index:2;backdrop-filter:blur(6px);font-weight:600;}
.winery-info{padding:20px;display:flex;flex-direction:column;flex:1;}
.winery-name{font-family:'Inter',sans-serif;font-size:1.05rem;font-weight:600;color:var(--forest);margin-bottom:3px;line-height:1.3;}
.winery-type{font-size:.7rem;color:var(--text-light);letter-spacing:.02em;margin-bottom:6px;}
.winery-city{font-size:.7rem;color:var(--text-light);margin-bottom:8px;display:flex;align-items:center;gap:4px;flex-wrap:wrap;}
.winery-distance{font-size:.7rem;font-weight:500;color:var(--gold-warm);margin-left:4px;}
.winery-known{font-size:.8rem;color:var(--text);margin-bottom:8px;line-height:1.5;}
.winery-known strong{font-weight:600;color:var(--forest);}
.winery-hours{display:flex;align-items:center;gap:5px;font-size:.74rem;color:var(--text-light);padding-top:10px;margin-top:auto;border-top:1px solid rgba(27,58,45,0.06);}
.winery-link{display:inline-flex;align-items:center;gap:5px;margin-top:10px;font-size:.72rem;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--forest);transition:gap .3s;}
.winery-card:hover .winery-link{gap:9px;}

.map-panel{display:grid;grid-template-columns:1.2fr 0.8fr;gap:28px;align-items:stretch;}
.map-embed{border-radius:8px;overflow:hidden;border:1px solid rgba(27,58,45,0.08);min-height:280px;background:var(--cream);}
.map-embed iframe{width:100%;height:100%;min-height:280px;border:0;display:block;}
.map-side{background:linear-gradient(160deg,rgba(27,58,45,0.05) 0%,rgba(201,169,110,0.08) 100%);border:1px solid rgba(27,58,45,0.08);padding:28px;display:flex;flex-direction:column;gap:14px;}
.map-side h3{font-family:'Inter',sans-serif;font-size:1.15rem;color:var(--forest);font-weight:700;}
.map-side p{font-size:.92rem;line-height:1.65;color:var(--text);}
.map-side a{color:var(--forest);font-weight:600;text-decoration:none;border-bottom:1px solid rgba(27,58,45,0.2);}
.map-side a:hover{border-bottom-color:var(--gold);}
.more-link-row{margin-top:8px;display:flex;flex-wrap:wrap;gap:12px;}

.town-chip-grid{display:flex;flex-wrap:wrap;gap:10px;}
.town-chip-grid a{padding:10px 16px;border:1px solid rgba(27,58,45,0.1);text-decoration:none;color:var(--forest);font-size:0.84rem;font-weight:500;transition:all .2s;border-radius:4px;}
.town-chip-grid a span{color:var(--text-light);font-weight:400;}
.town-chip-grid a:hover{border-color:var(--gold);background:rgba(27,58,45,0.03);}

.cta-band{padding:70px 40px;background:linear-gradient(135deg,rgba(27,58,45,0.08) 0%,rgba(201,169,110,0.1) 100%);}
.cta-inner{max-width:900px;margin:0 auto;text-align:center;}
.cta-inner h2{font-family:'Inter',sans-serif;font-size:clamp(1.7rem,3vw,2.3rem);font-weight:700;color:var(--forest);margin-bottom:12px;}
.cta-inner p{font-family:'Inter',sans-serif;font-size:1.05rem;color:var(--text-light);line-height:1.65;margin-bottom:28px;}
.cta-actions{display:flex;flex-wrap:wrap;gap:12px;justify-content:center;}
.cta-actions .btn-primary{background:var(--forest);color:var(--cream);}
.cta-actions .btn-primary:hover{background:var(--forest-light);}
.cta-actions .btn-secondary{color:var(--forest);border-color:rgba(27,58,45,0.25);}
.cta-actions .btn-secondary:hover{border-color:var(--forest);color:var(--forest);}

.index-hero{background:var(--forest);padding:72px 40px 56px;position:relative;overflow:hidden;}
.index-hero::before{content:'';position:absolute;inset:0;background:radial-gradient(ellipse 70% 50% at 80% 20%,rgba(201,169,110,0.12) 0%,transparent 55%),radial-gradient(ellipse 50% 40% at 10% 90%,rgba(107,45,62,0.18) 0%,transparent 50%);}
.index-hero-inner{max-width:900px;margin:0 auto;position:relative;z-index:1;}
.index-hero h1{font-family:'Inter',sans-serif;font-size:clamp(2.1rem,4.5vw,3.2rem);font-weight:800;color:var(--cream);line-height:1.12;}
.index-hero p{font-family:'Inter',sans-serif;font-size:1.1rem;color:rgba(245,240,232,0.65);margin-top:14px;line-height:1.65;max-width:640px;}

.town-index-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px;}
.town-index-card{display:flex;flex-direction:column;gap:4px;padding:18px 18px 16px;text-decoration:none;color:inherit;border:1px solid rgba(27,58,45,0.08);border-radius:6px;transition:all .2s;background:var(--white);}
.town-index-card:hover{border-color:var(--gold);transform:translateY(-2px);box-shadow:0 8px 24px rgba(27,58,45,0.08);}
.town-index-card .tn{font-family:'Inter',sans-serif;font-size:1.05rem;font-weight:600;color:var(--forest);}
.town-index-card .tc{font-size:.78rem;color:var(--text-light);}
.hub-jumps{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px;}
.hub-jumps a{display:inline-flex;align-items:center;padding:8px 14px;border-radius:4px;border:1px solid rgba(27,58,45,0.14);color:var(--forest);font-size:0.8rem;font-weight:600;text-decoration:none;background:var(--white);}
.hub-jumps a:hover{border-color:var(--gold);background:rgba(27,58,45,0.03);}
.town-group{margin-bottom:48px;}
.town-group:last-child{margin-bottom:0;}
.town-group .section-header{margin-bottom:22px;}

footer{background:var(--charcoal);padding:70px 40px 36px;color:rgba(245,240,232,0.6);}
.footer-inner{max-width:1340px;margin:0 auto;}
.footer-grid{display:grid;grid-template-columns:1.5fr 1fr 1fr 1fr;gap:50px;margin-bottom:50px;}
.footer-brand p{font-size:.86rem;line-height:1.7;margin-top:14px;color:rgba(245,240,232,0.4);}
.footer-col h4{font-size:.7rem;letter-spacing:.2em;text-transform:uppercase;color:var(--gold);margin-bottom:18px;}
.footer-col ul{list-style:none;}.footer-col li{margin-bottom:9px;}
.footer-col a{font-size:.86rem;color:rgba(245,240,232,0.4);text-decoration:none;transition:color .3s;}.footer-col a:hover{color:var(--gold-light);}
.footer-bottom{border-top:1px solid rgba(245,240,232,0.07);padding-top:28px;display:flex;justify-content:space-between;align-items:center;font-size:.76rem;}
.footer-bottom a{color:rgba(245,240,232,0.35);text-decoration:none;transition:color .3s;}.footer-bottom a:hover{color:var(--gold-light);}

@keyframes fadeUp{from{opacity:0;transform:translateY(18px);}to{opacity:1;transform:translateY(0);}}
@keyframes heroDrift{from{transform:scale(1.02) translateY(0);}to{transform:scale(1.06) translateY(-1.5%);}}
.reveal{opacity:0;transform:translateY(22px);transition:opacity .65s ease,transform .65s ease;}
.reveal.in{opacity:1;transform:translateY(0);}

@media(max-width:1024px){
  .winery-grid{grid-template-columns:repeat(2,1fr);}
  .map-panel{grid-template-columns:1fr;}
  .footer-grid{grid-template-columns:1fr 1fr;gap:36px;}
}
@media(max-width:768px){
  .nav-links{display:none;position:absolute;top:72px;left:0;right:0;background:var(--white);flex-direction:column;padding:20px 40px;gap:14px;border-bottom:1px solid rgba(27,58,45,0.08);box-shadow:0 8px 30px rgba(27,58,45,0.08);}
  .nav-links.show{display:flex;}.nav-toggle{display:block;}
  .page-hero{min-height:60vh;}
  .page-hero-content,.index-hero{padding-left:20px;padding-right:20px;}
  .section{padding-left:20px;padding-right:20px;}
  .breadcrumbs{padding:10px 20px;}
  .winery-grid{grid-template-columns:1fr;}
  .cta-band{padding:50px 20px;}
  .footer-grid{grid-template-columns:1fr;gap:28px;}
  .footer-bottom{flex-direction:column;gap:10px;text-align:center;}
}
@media(prefers-reduced-motion:reduce){
  .page-hero-bg{animation:none;}
  .page-hero-brand,.page-hero-tag,.page-hero h1,.page-hero-desc,.hero-cta{opacity:1;animation:none;}
  .reveal{opacity:1;transform:none;transition:none;}
}
"""

FOOTER = """<footer><div class="footer-inner">
<div class="footer-grid">
<div class="footer-brand"><div style="display:flex;flex-direction:column;"><span style="font-family:'Inter',sans-serif;font-weight:600;font-size:1.3rem;color:var(--cream);">Michigan Vineyards</span><span style="font-size:.56rem;letter-spacing:.28em;text-transform:uppercase;color:var(--gold);margin-top:2px;">Wine Country Guide</span></div><p>Your complete guide to Michigan wine country. 192 wineries across 11 regions, plan vineyard tours, and explore the Great Lakes State.</p></div>
<div class="footer-col"><h4>Regions</h4><ul><li><a href="/regions#old-mission">Old Mission Peninsula</a></li><li><a href="/regions#leelanau">Leelanau Peninsula</a></li><li><a href="/regions#lake-michigan-shore">Lake Michigan Shore</a></li><li><a href="/regions#fennville">Fennville</a></li><li><a href="/regions#tip-of-the-mitt">Tip of the Mitt</a></li></ul></div>
<div class="footer-col"><h4>Explore</h4><ul><li><a href="/directory">All Wineries</a></li><li><a href="/wineries-near">Wineries by Town</a></li><li><a href="/michigan-wineries-map">Michigan Wineries Map</a></li><li><a href="/wine-trails">Wine Trails</a></li><li><a href="/the-vine">The Vine</a></li><li><a href="/plan-your-visit">Plan Your Visit</a></li></ul></div>
<div class="footer-col"><h4>Resources</h4><ul><li><a href="/about">About</a></li><li><a href="/advertise">Advertise</a></li><li><a href="/contact">Contact</a></li><li><a href="/sitemap">Sitemap</a></li></ul></div>
</div>
<div class="footer-bottom"><span>© 2026 MichiganVineyards.com · All Rights Reserved</span><div style="display:flex;gap:20px;"><a href="/sitemap">Sitemap</a><a href="https://traversecitywinetour.com">Traverse City Wine Tours</a></div></div>
</div></footer>"""

def nav_html(active: str = "near") -> str:
    def item(href: str, label: str, key: str) -> str:
        cls = ' class="active"' if active == key else ""
        return f'<li><a href="{href}"{cls}>{label}</a></li>'

    return f"""<nav id="mainNav"><div class="nav-inner">
<a class="logo" href="/"><div class="logo-icon"></div><div class="logo-text"><span class="logo-main">Michigan Vineyards</span><span class="logo-sub">Wine Country Guide</span></div></a>
<ul class="nav-links">{item("/regions", "Regions", "regions")}{item("/directory", "Wineries", "wineries")}{item("/wineries-near", "Near Cities", "near")}{item("/wine-trails", "Wine Trails", "trails")}{item("/the-vine", "The Vine", "vine")}{item("/events", "Events", "events")}<li><a class="nav-cta" href="/plan-your-visit">Plan Your Visit</a></li></ul>
<button class="nav-toggle" onclick="document.querySelector('.nav-links').classList.toggle('show')" aria-label="Menu"><svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 12h18M3 6h18M3 18h18"/></svg></button>
</div></nav>"""


def render_town_page(town: dict, all_towns: list[dict]) -> str:
    name = town["name"]
    slug = town["slug"]
    nearby = town["nearby"]
    n = len(nearby)
    radius = int(town["radius"])
    region = dominant_region(nearby)
    hero_desc, body = intro_copy(town)
    title, meta = meta_bits(town)
    url = f"https://michiganvineyards.com/wineries-near/{slug}"
    hero_key = region_key(region)
    hero_photos = REGION_PHOTOS.get(hero_key) or ["/images/regions/lake-michigan-shore-1.webp"]
    hero_img = hero_photos[0]
    og_img = f"https://michiganvineyards.com{hero_img}"

    region_counts: dict[str, int] = {}
    cards = []
    for w in nearby:
        r = w.get("region") or ""
        idx = region_counts.get(r, 0)
        region_counts[r] = idx + 1
        cards.append(winery_card_html(w, idx))
    cards_html = "\n".join(cards)

    # Map: OpenStreetMap embed + directory/map links
    pad = 0.35 if town["radius"] <= 25 else 0.9
    west = town["lng"] - pad
    east = town["lng"] + pad
    south = town["lat"] - pad * 0.7
    north = town["lat"] + pad * 0.7
    osm = (
        f"https://www.openstreetmap.org/export/embed.html?"
        f"bbox={west}%2C{south}%2C{east}%2C{north}&layer=mapnik"
        f"&marker={town['lat']}%2C{town['lng']}"
    )
    map_page = "/michigan-wineries-map"
    dir_map = f"/directory?view=map&city={quote(name)}" if town["in_town"] else f"/directory?view=map&region={quote(region)}"
    if name == "Chicago":
        dir_map = "/directory?view=map&region=Lake%20Michigan%20Shore"

    h1 = f'Wineries near <em>{esc(name)}</em>, Michigan'
    if name == "Chicago":
        h1 = "Michigan Wineries near <em>Chicago</em>"

    region_btns = region_link_row(region, name)
    nearby_towns = nearby_town_links(town, all_towns)

    list_label = "In town & nearby" if town["in_town"] else "Nearby tasting rooms"
    if name == "Chicago":
        list_label = "Closest Michigan tasting rooms"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-JGRE0QBWPF"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'G-JGRE0QBWPF');
</script>
<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="icon" type="image/svg+xml" href="/favicon.svg"/>
<link rel="stylesheet" href="/fonts/inter.css"/>
<title>{esc(title)}</title>
<meta content="{esc(meta)}" name="description"/>
<link rel="canonical" href="{esc(url)}"/>
<style>
{SHARED_CSS}
</style>
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="MichiganVineyards.com"/>
<meta property="og:title" content="{esc(title)}"/>
<meta property="og:description" content="{esc(meta)}"/>
<meta property="og:url" content="{esc(url)}"/>
<meta property="og:image" content="{esc(og_img)}"/>
<meta property="og:image:width" content="1200"/>
<meta property="og:image:height" content="630"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{esc(title)}"/>
<meta name="twitter:description" content="{esc(meta)}"/>
<meta name="twitter:image" content="{esc(og_img)}"/>
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "WebPage",
  "name": "Wineries near {esc(name)}, Michigan",
  "description": {json.dumps(meta)},
  "url": "{esc(url)}",
  "isPartOf": {{"@id": "https://michiganvineyards.com/#website"}},
  "about": {{
    "@type": "Place",
    "name": "{esc(name)}, Michigan",
    "geo": {{
      "@type": "GeoCoordinates",
      "latitude": {town['lat']},
      "longitude": {town['lng']}
    }}
  }},
  "breadcrumb": {{
    "@type": "BreadcrumbList",
    "itemListElement": [
      {{"@type": "ListItem", "position": 1, "name": "Home", "item": "https://michiganvineyards.com"}},
      {{"@type": "ListItem", "position": 2, "name": "Wineries Near Towns", "item": "https://michiganvineyards.com/wineries-near"}},
      {{"@type": "ListItem", "position": 3, "name": "Wineries near {esc(name)}"}}
    ]
  }}
}}
</script>
</head>
<body>
<div class="top-bar">7 Wine Trails · 192 Wineries · <a href="/directory">Explore the Full Directory →</a></div>
{nav_html("near")}

<section class="page-hero">
  <div class="page-hero-bg" style="background-image:url('{esc(hero_img)}');"></div>
  <div class="page-hero-content">
    <div class="page-hero-brand">Michigan Vineyards</div>
    <div class="page-hero-tag">{esc(region)} · Within {radius} miles</div>
    <h1>{h1}</h1>
    <p class="page-hero-desc">{esc(hero_desc)}</p>
    <div class="hero-cta">
      <a class="btn-primary" href="#winery-list">See {n} tasting rooms</a>
      <a class="btn-secondary" href="{esc(map_page)}">Open statewide map</a>
    </div>
  </div>
</section>

<div class="breadcrumbs">
  <a href="/">Home</a><span class="sep">›</span>
  <a href="/directory">Wineries</a><span class="sep">›</span>
  <a href="/wineries-near">Near Towns</a><span class="sep">›</span>
  <span class="current">{esc(name)}</span>
</div>

<section class="section intro-copy reveal">
  <div class="section-header">
    <div class="section-tag">At a glance</div>
    <h2 class="section-title">{n} tasting rooms near {esc(name)}</h2>
  </div>
  <p>{body}</p>
  <div class="more-link-row" style="margin-top:22px;">
{region_btns}
    <a class="btn-secondary" href="/wineries-near" style="color:var(--forest);border-color:rgba(27,58,45,0.25);">Browse all towns</a>
  </div>
</section>

<section class="section" id="winery-list">
  <div class="section-header">
    <div class="section-tag">{esc(list_label)}</div>
    <h2 class="section-title">Sorted by distance from {esc(name)}</h2>
    <p class="section-subtitle">Distances are straight-line miles from the center of {esc(name)}. Drive times vary.</p>
  </div>
  <div class="winery-grid">
{cards_html}
  </div>
</section>

<section class="section reveal">
  <div class="section-header">
    <div class="section-tag">Map</div>
    <h2 class="section-title">Find {esc(name)} on the map</h2>
  </div>
  <div class="map-panel">
    <div class="map-embed">
      <iframe title="Map centered on {esc(name)}, Michigan" src="{esc(osm)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
    </div>
    <div class="map-side">
      <h3>Explore pins statewide</h3>
      <p>Use our interactive map for every Michigan tasting room, or open the directory map filtered for this area.</p>
      <a href="{esc(map_page)}">Michigan wineries map →</a>
      <a href="{esc(dir_map)}">Directory map for this area →</a>
      <a href="/plan-your-visit">Plan your visit →</a>
    </div>
  </div>
</section>

{nearby_towns}

<section class="cta-band">
  <div class="cta-inner">
    <h2>Ready to plan the route?</h2>
    <p>Browse the full directory, pick a wine trail, or jump to trip-planning tips for Michigan wine country.</p>
    <div class="cta-actions">
      <a class="btn-primary" href="/directory">Full winery directory</a>
      <a class="btn-secondary" href="/wine-trails">Wine trails</a>
      <a class="btn-secondary" href="/plan-your-visit">Plan your visit</a>
    </div>
  </div>
</section>

{FOOTER}

<script>
window.addEventListener('scroll',()=>{{document.getElementById('mainNav').classList.toggle('scrolled',window.scrollY>10);}});
const io=new IntersectionObserver((entries)=>{{entries.forEach(e=>{{if(e.isIntersecting)e.target.classList.add('in');}});}},{{threshold:0,rootMargin:'0px 0px -8% 0px'}});
document.querySelectorAll('.reveal').forEach(el=>io.observe(el));
</script>
</body>
</html>
"""


def town_card_html(t: dict) -> str:
    extra = f' · {t["in_town"]} in town' if t["in_town"] else ""
    if t["name"] in OUT_OF_STATE_TOWNS:
        detail = (
            f'{len(t["nearby"])} Michigan tasting rooms within {int(t["radius"])} miles'
        )
    else:
        detail = (
            f'{len(t["nearby"])} tasting rooms within {int(t["radius"])} miles{extra}'
        )
    return (
        f'<a class="town-index-card" href="/wineries-near/{esc(t["slug"])}">'
        f'<span class="tn">{esc(t["name"])}</span>'
        f'<span class="tc">{detail}</span></a>'
    )


def render_index(towns: list[dict]) -> str:
    url = "https://michiganvineyards.com/wineries-near"
    mi_towns = [t for t in towns if t["name"] not in OUT_OF_STATE_TOWNS]
    midwest_towns = [t for t in towns if t["name"] in OUT_OF_STATE_TOWNS]
    title = "Wineries Near Michigan Cities and Towns | MichiganVineyards.com"
    meta = (
        f"Find tasting rooms near {len(mi_towns)} Michigan towns, plus Chicago. "
        "Pick a city for nearby wineries sorted by distance — Traverse City, "
        "St. Joseph, Fennville, Suttons Bay, Petoskey, and more."
    )
    mi_cards = "\n".join(town_card_html(t) for t in mi_towns)
    midwest_cards = "\n".join(town_card_html(t) for t in midwest_towns)
    midwest_section = ""
    if midwest_towns:
        midwest_section = f"""
<section class="section town-group" id="midwest">
  <div class="section-header">
    <div class="section-tag">Out of state</div>
    <h2 class="section-title">Coming from Chicago and the Midwest</h2>
    <p class="section-subtitle">Chicago is the out-of-state starting point on this list. These pages show Michigan tasting rooms within driving distance, mostly along the southwest shore.</p>
  </div>
  <div class="town-index-grid">
{midwest_cards}
  </div>
</section>
"""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-JGRE0QBWPF"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'G-JGRE0QBWPF');
</script>
<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="icon" type="image/svg+xml" href="/favicon.svg"/>
<link rel="stylesheet" href="/fonts/inter.css"/>
<title>{esc(title)}</title>
<meta content="{esc(meta)}" name="description"/>
<link rel="canonical" href="{esc(url)}"/>
<style>
{SHARED_CSS}
</style>
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="MichiganVineyards.com"/>
<meta property="og:title" content="{esc(title)}"/>
<meta property="og:description" content="{esc(meta)}"/>
<meta property="og:url" content="{esc(url)}"/>
<meta property="og:image" content="https://michiganvineyards.com/images/regions/lake-michigan-shore-1.webp"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{esc(title)}"/>
<meta name="twitter:description" content="{esc(meta)}"/>
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "CollectionPage",
  "name": "Wineries Near Michigan Cities and Towns",
  "description": {json.dumps(meta)},
  "url": "{esc(url)}",
  "isPartOf": {{"@id": "https://michiganvineyards.com/#website"}},
  "breadcrumb": {{
    "@type": "BreadcrumbList",
    "itemListElement": [
      {{"@type": "ListItem", "position": 1, "name": "Home", "item": "https://michiganvineyards.com"}},
      {{"@type": "ListItem", "position": 2, "name": "Wineries", "item": "https://michiganvineyards.com/directory"}},
      {{"@type": "ListItem", "position": 3, "name": "Near Cities"}}
    ]
  }}
}}
</script>
</head>
<body>
<div class="top-bar">7 Wine Trails · 192 Wineries · <a href="/directory">Explore the Full Directory →</a></div>
{nav_html("near")}

<section class="index-hero">
  <div class="index-hero-inner">
    <h1>Find wineries near Michigan cities and towns</h1>
    <p>Choose a town to see tasting rooms nearby, sorted by distance, with hours and a link to each winery. {len(mi_towns)} Michigan towns, plus Chicago for visitors driving in from Illinois.</p>
  </div>
</section>

<div class="breadcrumbs">
  <a href="/">Home</a><span class="sep">›</span>
  <a href="/directory">Wineries</a><span class="sep">›</span>
  <span class="current">Near Cities</span>
</div>

<section class="section intro-copy">
  <div class="section-header">
    <div class="section-tag">Start here</div>
    <h2 class="section-title">Pick a city, then plan the rest of the day</h2>
  </div>
  <p>These town pages use the same winery list as the rest of the site. Most Michigan towns show tasting rooms within about 20 miles. Chicago uses a wider 80-mile radius because the closest rooms sit across the state line in southwest Michigan.</p>
  <p>Want the full picture? Browse the <a href="/directory">winery directory</a>, follow a <a href="/wine-trails">wine trail</a>, or open a region guide for <a href="/regions">all Michigan wine regions</a>. Region guides: <a href="/regions/old-mission">Old Mission Peninsula</a>, <a href="/regions/leelanau">Leelanau Peninsula</a>, <a href="/regions/lake-michigan-shore">Lake Michigan Shore</a>, <a href="/regions/fennville">Fennville</a>, and <a href="/regions/tip-of-the-mitt">Tip of the Mitt</a>.</p>
  <div class="hub-jumps">
    <a href="/directory">Winery directory</a>
    <a href="/wine-trails">Wine trails</a>
    <a href="/regions">Wine regions</a>
    <a href="/regions/old-mission">Old Mission</a>
    <a href="/regions/leelanau">Leelanau</a>
    <a href="/regions/lake-michigan-shore">Lake Michigan Shore</a>
    <a href="/regions/fennville">Fennville</a>
    <a href="/regions/tip-of-the-mitt">Tip of the Mitt</a>
    <a href="#michigan-towns">Michigan towns</a>
    <a href="#midwest">Chicago and the Midwest</a>
  </div>
</section>

<section class="section town-group" id="michigan-towns">
  <div class="section-header">
    <div class="section-tag">Michigan towns</div>
    <h2 class="section-title">Wineries near Michigan cities and towns</h2>
    <p class="section-subtitle">Each page lists tasting rooms within about 20 miles, using the same directory as the rest of the site.</p>
  </div>
  <div class="town-index-grid">
{mi_cards}
  </div>
</section>
{midwest_section}
<section class="cta-band">
  <div class="cta-inner">
    <h2>Prefer filters or a map?</h2>
    <p>The full directory lets you filter by region and city. The statewide map shows every pin at once.</p>
    <div class="cta-actions">
      <a class="btn-primary" href="/directory">Winery directory</a>
      <a class="btn-secondary" href="/wine-trails">Wine trails</a>
      <a class="btn-secondary" href="/regions">Wine regions</a>
      <a class="btn-secondary" href="/michigan-wineries-map">Michigan wineries map</a>
    </div>
  </div>
</section>

{FOOTER}

<script>
window.addEventListener('scroll',()=>{{document.getElementById('mainNav').classList.toggle('scrolled',window.scrollY>10);}});
</script>
</body>
</html>
"""


def patch_winery_pages(towns: list[dict]) -> int:
    by_city = {t["name"]: t for t in towns}
    changed = 0
    for path in sorted((ROOT / "wineries").glob("*.html")):
        slug = path.stem
        winery = next((w for w in DATA if w.get("slug") == slug), None)
        if not winery:
            continue
        city = winery.get("city")
        town = by_city.get(city)
        text = path.read_text(encoding="utf-8")
        text2 = TOWN_NEAR_LINK_RE.sub("\n", text)
        if not town:
            if text2 != text:
                path.write_text(text2, encoding="utf-8")
                changed += 1
            continue
        link = (
            f'\n<p class="town-near-link" style="margin:18px 0 0;font-size:.92rem;">'
            f'<a href="/wineries-near/{esc(town["slug"])}" '
            f'style="color:var(--forest);font-weight:600;text-decoration:none;border-bottom:1px solid rgba(27,58,45,0.2);">'
            f'More wineries near {esc(town["name"])} →</a></p>\n'
        )
        # Insert before nearby-section if present, else before closing detail-main
        if "town-near-link" in text and f'/wineries-near/{town["slug"]}' in text:
            # Refresh in place
            text2 = TOWN_NEAR_LINK_RE.sub(link, text)
        elif '<div class="nearby-section">' in text2:
            text2 = text2.replace(
                '<div class="nearby-section">',
                link + '<div class="nearby-section">',
                1,
            )
        elif "</div>\n\n<aside class=\"detail-sidebar\">" in text2:
            text2 = text2.replace(
                "</div>\n\n<aside class=\"detail-sidebar\">",
                link + "</div>\n\n<aside class=\"detail-sidebar\">",
                1,
            )
        else:
            continue
        if text2 != text:
            path.write_text(text2, encoding="utf-8")
            changed += 1
    return changed


def update_sitemap(towns: list[dict]) -> None:
    sm_path = ROOT / "sitemap.xml"
    text = sm_path.read_text(encoding="utf-8")
    # Remove any previous wineries-near entries so regenerations stay clean
    text = re.sub(
        r"\s*<url>\s*<loc>https://michiganvineyards\.com/wineries-near[^<]*</loc>.*?</url>",
        "",
        text,
        flags=re.S,
    )
    entries = []
    locs = [("/wineries-near", "0.85")] + [
        (f"/wineries-near/{t['slug']}", "0.8") for t in towns
    ]
    for loc, pri in locs:
        entries.append(
            "  <url>\n"
            f"    <loc>https://michiganvineyards.com{loc}</loc>\n"
            f"    <lastmod>{TODAY}</lastmod>\n"
            "    <changefreq>weekly</changefreq>\n"
            f"    <priority>{pri}</priority>\n"
            "  </url>"
        )
    block = "\n".join(entries) + "\n"
    if "</urlset>" not in text:
        raise SystemExit("sitemap.xml missing </urlset>")
    text = text.replace("</urlset>", block + "</urlset>")
    sm_path.write_text(text, encoding="utf-8")


def main() -> None:
    towns = pick_towns()
    OUT.mkdir(exist_ok=True)
    # Clear old town pages (keep directory clean on regen)
    for old in OUT.glob("*.html"):
        old.unlink()

    (OUT / "index.html").write_text(render_index(towns), encoding="utf-8")
    for t in towns:
        (OUT / f"{t['slug']}.html").write_text(
            render_town_page(t, towns), encoding="utf-8"
        )

    n_winery = patch_winery_pages(towns)
    update_sitemap(towns)

    n_mi = sum(1 for t in towns if t["name"] not in OUT_OF_STATE_TOWNS)
    n_midwest = sum(1 for t in towns if t["name"] in OUT_OF_STATE_TOWNS)
    print(f"Generated {len(towns)} town pages + index in {OUT.relative_to(ROOT)}/")
    print(f"  Michigan towns: {n_mi}")
    print(f"  Out-of-state / Midwest: {n_midwest}")
    for t in towns:
        print(f"  {t['slug']:28} {t['name']:22} {len(t['nearby']):3} within {int(t['radius'])}mi (in_town={t['in_town']})")
    print(f"Patched {n_winery} winery detail pages")
    print("Updated sitemap.xml")


if __name__ == "__main__":
    main()
