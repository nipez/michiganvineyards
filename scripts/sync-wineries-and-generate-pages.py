#!/usr/bin/env python3
"""Sync wineries_data.json from scripts/wineries-data.js and generate any
missing /wineries/<slug>.html profile pages from the shared template.

Idempotent. Run from repo root:
  python3 scripts/sync-wineries-and-generate-pages.py
"""
from __future__ import annotations

import html
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote_plus

ROOT = Path(__file__).resolve().parents[1]
JS_PATH = ROOT / "scripts" / "wineries-data.js"
JSON_PATH = ROOT / "wineries_data.json"
WINERIES_DIR = ROOT / "wineries"
SITEMAP = ROOT / "sitemap.xml"
TEMPLATE = WINERIES_DIR / "karma-vista-vineyards.html"
TODAY = date.today().isoformat()

REGION_ANCHOR = {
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

REGION_SETTING = {
    "Old Mission": (
        "located on Old Mission Peninsula, a narrow strip of land stretching "
        "into Grand Traverse Bay north of Traverse City"
    ),
    "Leelanau": (
        "located on the Leelanau Peninsula, surrounded by Lake Michigan waters "
        "and rolling hills in northwest Michigan"
    ),
    "Lake Michigan Shore": (
        "located in southwest Michigan's Lake Michigan Shore region, where warm "
        "lake breezes create ideal growing conditions"
    ),
    "Fennville": (
        "located in the Fennville area of western Michigan, part of one of the "
        "state's oldest winemaking traditions"
    ),
    "Tip of the Mitt": (
        "located in northern Michigan's Tip of the Mitt region near Petoskey, "
        "one of the state's newest wine frontiers"
    ),
    "Southeast Michigan": (
        "located in southeast Michigan, bringing urban winemaking and vineyard "
        "experiences closer to Detroit and Ann Arbor"
    ),
    "Upper Peninsula": (
        "located in Michigan's Upper Peninsula, crafting wines in one of the "
        "most rugged and remote wine regions in the country"
    ),
    "Central Michigan": "located in Michigan wine country",
    "Northeast Michigan": "located in Michigan wine country",
    "West Michigan": "located in Michigan wine country",
    "Thumb & Sunrise Coast": "located in Michigan wine country",
}

ENTRY_RE = re.compile(
    r"\{name:\"((?:\\.|[^\"\\])*)\",slug:\"([^\"]+)\","
    r"region:\"((?:\\.|[^\"\\])*)\",type:\"((?:\\.|[^\"\\])*)\","
    r"featured:(true|false),known:\[(.*?)\],hours:\"((?:\\.|[^\"\\])*)\","
    r"city:\"((?:\\.|[^\"\\])*)\",badge:\"((?:\\.|[^\"\\])*)\","
    r"img:(\d+),lat:([-\d.]+),lng:([-\d.]+)\}",
    re.S,
)


def unescape_js(s: str) -> str:
    # wineries-data.js uses plain UTF-8 characters (e.g. Rosé), not \u escapes.
    return s.replace(r"\"", '"')


def parse_js() -> list[dict]:
    text = JS_PATH.read_text()
    entries: list[dict] = []
    for m in ENTRY_RE.finditer(text):
        known = [unescape_js(k) for k in re.findall(r'"((?:\\.|[^"\\])*)"', m.group(6))]
        entries.append(
            {
                "name": unescape_js(m.group(1)),
                "slug": m.group(2),
                "region": unescape_js(m.group(3)),
                "type": unescape_js(m.group(4)),
                "featured": m.group(5) == "true",
                "known": known,
                "hours": unescape_js(m.group(7)),
                "city": unescape_js(m.group(8)),
                "badge": unescape_js(m.group(9)),
                "lat": float(m.group(11)),
                "lng": float(m.group(12)),
            }
        )
    if len(entries) < 150:
        raise SystemExit(f"Parsed only {len(entries)} entries from wineries-data.js")
    return entries


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def town_slug(city: str) -> str:
    s = city.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def type_phrase(wtype: str) -> str:
    t = (wtype or "winery").strip()
    # "a" vs "an"
    article = "an" if t[:1].lower() in "aeiou" else "a"
    return f"{article} {esc(t).lower()}"


def grape_cards(w: dict) -> str:
    cards = []
    for i, k in enumerate(w.get("known") or []):
        cls = " signature" if i < 2 else ""
        note = f"A featured wine at {esc(w['name'])}."
        cards.append(
            f'<div class="grape-card{cls}"><div class="grape-name">{esc(k)}</div>'
            f'<div class="grape-note">{note}</div></div>'
        )
    return "\n".join(cards) + "\n"


def nearby_html(w: dict, all_wineries: list[dict], existing: set[str]) -> str:
    same = [
        x
        for x in all_wineries
        if x["region"] == w["region"] and x["slug"] != w["slug"] and x["slug"] in existing
    ]
    # Prefer featured, then name
    same.sort(key=lambda x: (0 if x.get("featured") else 1, x["name"].lower()))
    picks = same[:4]
    if not picks:
        return ""
    cards = []
    for i, n in enumerate(picks):
        img = (i % 8) + 1
        known = ", ".join((n.get("known") or [])[:3])
        cards.append(
            f'<a class="nearby-card" href="/wineries/{esc(n["slug"])}">\n'
            f'<div class="nearby-img" style="background:url(\'../winery-detail-images/{img}.jpg\') center/cover;"></div>\n'
            f'<div class="nearby-info">\n'
            f'<h4>{esc(n["name"])}</h4>\n'
            f'<div class="nearby-type">{esc(n.get("type") or "")}</div>\n'
            f'<div class="nearby-known">{esc(known)}</div>\n'
            f"</div></a>"
        )
    return (
        f'<div class="nearby-section"><div class="section-label">More in {esc(w["region"])}</div>'
        f'<div class="nearby-grid">{"".join(cards)}</div></div>'
    )


def maps_q(w: dict) -> str:
    return quote_plus(f"{w['name']} {w['city']} Michigan")


def build_page(w: dict, template: str, all_wineries: list[dict], existing: set[str]) -> str:
    name = w["name"]
    city = w["city"]
    region = w["region"]
    wtype = w.get("type") or "Winery"
    hours = w.get("hours") or "Seasonal"
    known = w.get("known") or []
    known_join = ", ".join(known)
    anchor = REGION_ANCHOR.get(region, town_slug(region))
    setting = REGION_SETTING.get(region, "located in Michigan wine country")
    title = f"{name} in {city} — {known[0]}" if known else f"{name} in {city}"
    if known and len(known) > 1:
        # Keep title reasonable
        title = f"{name} in {city} — {known[0]}"
    desc = (
        f"Visit {name} in {city}, {region}. Tasting room hours: {hours}."
        + (f" Known for {known_join}." if known else "")
    )
    desc = re.sub(r"\s+", " ", desc).strip()
    if len(desc) > 158:
        desc = desc[:157].rsplit(" ", 1)[0] + "."

    knows_json = ",\n    ".join(json.dumps(k, ensure_ascii=False) for k in known)
    mq = maps_q(w)
    hero_img = ((hash(w["slug"]) % 8) + 1)
    badge_html = ""
    if w.get("badge"):
        badge_html = (
            f'<span class="hero-badge pick">{esc(w["badge"])}</span>\n'
        )

    # Start from template shell: keep <style>…</style> block via karma-vista file
    style_m = re.search(r"(<style>.*?</style>)", template, re.S)
    if not style_m:
        raise SystemExit("template missing style block")
    style = style_m.group(1)
    # Update gallery image numbers in style for variety
    style = re.sub(
        r"\.gi-1\{background-image:url\('\.\./winery-detail-images/\d+\.jpg'\);\}",
        f".gi-1{{background-image:url('../winery-detail-images/{hero_img}.jpg');}}",
        style,
        count=1,
    )
    style = style.replace(
        "background:url('../winery-detail-images/8.jpg')",
        f"background:url('../winery-detail-images/{hero_img}.jpg')",
        1,
    )

    tslug = town_slug(city)
    town_link = (
        f'\n<p class="town-near-link" style="margin:18px 0 0;font-size:.92rem;">'
        f'<a href="/wineries-near/{esc(tslug)}" style="color:var(--forest);font-weight:600;'
        f'text-decoration:none;border-bottom:1px solid rgba(27,58,45,0.2);">'
        f"More wineries near {esc(city)} →</a></p>"
    )

    nearby = nearby_html(w, all_wineries, existing | {w["slug"]})
    ld_desc = f"{name} — {wtype} in {city}, {region}, Michigan"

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
<meta content="{esc(desc)}" name="description"/>
<link rel="canonical" href="https://michiganvineyards.com/wineries/{esc(w['slug'])}"/>
{style}
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="MichiganVineyards.com"/>
<meta property="og:title" content="{esc(title)}"/>
<meta property="og:description" content="{esc(desc)}"/>
<meta property="og:url" content="https://michiganvineyards.com/wineries/{esc(w['slug'])}"/>
<meta property="og:image" content="https://michiganvineyards.com/images/site/hero-old-mission.jpg"/>
<meta property="og:image:width" content="1200"/>
<meta property="og:image:height" content="630"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{esc(title)}"/>
<meta name="twitter:description" content="{esc(desc)}"/>
<meta name="twitter:image" content="https://michiganvineyards.com/images/site/hero-old-mission.jpg"/>
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "Winery",
  "name": {json.dumps(name, ensure_ascii=False)},
  "description": {json.dumps(ld_desc, ensure_ascii=False)},
  "url": "https://michiganvineyards.com/wineries/{w['slug']}",
  "address": {{
    "@type": "PostalAddress",
    "addressLocality": {json.dumps(city, ensure_ascii=False)},
    "addressRegion": "MI",
    "addressCountry": "US"
  }},
  "isPartOf": {{
    "@id": "https://michiganvineyards.com/#website"
  }},
  "knowsAbout": [
    {knows_json}
  ],
  "openingHours": {json.dumps(hours, ensure_ascii=False)}
}}
</script>
</head>
<body>
<div class="top-bar">7 Wine Trails · 192 Wineries · <a href="/directory">Explore the Full Directory →</a></div>
<nav id="mainNav"><div class="nav-inner">
<a class="logo" href="/"><div class="logo-icon"></div><div class="logo-text"><span class="logo-main">Michigan Vineyards</span><span class="logo-sub">Wine Country Guide</span></div></a>
<ul class="nav-links"><li><a href="/regions">Regions</a></li><li><a href="/directory">Wineries</a></li><li><a href="/wine-trails">Wine Trails</a></li><li><a href="/the-vine">The Vine</a></li><li><a href="/events">Events</a></li><li><a class="nav-cta" href="/plan-your-visit">Plan Your Visit</a></li></ul>
<button class="nav-toggle" onclick="document.querySelector('.nav-links').classList.toggle('show')" aria-label="Menu"><svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 12h18M3 6h18M3 18h18"/></svg></button>
</div></nav>

<section class="winery-hero"><div class="winery-hero-bg"></div>
<div class="winery-hero-content">
<div class="hero-badges">
<span class="hero-badge region">{esc(region)}</span>
{badge_html}
</div>
<h1>{esc(name)}</h1>
<div class="winery-hero-type">{esc(wtype)} · {esc(city)}</div>
</div></section>

<div class="breadcrumbs"><a href="/">Home</a><span class="sep">›</span><a href="/directory">Wineries</a><span class="sep">›</span><a href="/regions#{anchor}">{esc(region)}</a><span class="sep">›</span><span class="current">{esc(name)}</span></div>

<div class="detail-wrap">
<div class="detail-main">

<div class="about-section">
<div class="section-label">About the Winery</div>
<p><strong>{esc(name)}</strong> is {type_phrase(wtype)} {setting}. It&rsquo;s a valued part of the {esc(region)} wine community.</p>
<p>Known for wines including <strong>{esc(known_join)}</strong>, {esc(name)} offers visitors an authentic Michigan wine country experience in {esc(city)}.</p>
<div style="margin-top:16px;padding:14px 18px;background:var(--cream);border-radius:6px;font-size:.86rem;color:var(--text-light);line-height:1.55;border-left:3px solid var(--gold);"><strong style="color:var(--forest);">We're still filling in the full story.</strong> Hours and visit details above will get you started. <strong>Own this winery?</strong> <a href="#" onclick="document.getElementById('claimSection').scrollIntoView({{behavior:'smooth'}});return false;">Claim your listing</a> to add photos and tasting notes.</div>
</div>

<div class="known-section">
<div class="section-label">Known For</div>
<div class="grape-grid">
{grape_cards(w)}
</div>
</div>

<div class="gallery-section">
<div class="section-label">Gallery</div>
<div class="gallery-grid">
<div class="gallery-item large"><div class="gallery-item-inner gi-1"></div></div>
<div class="gallery-item"><div class="gallery-item-inner gi-2"></div></div>
<div class="gallery-item"><div class="gallery-item-inner gi-3"></div></div>
<div class="gallery-item"><div class="gallery-item-inner gi-4"></div></div>
<div class="gallery-item"><div class="gallery-item-inner gi-5"></div></div>
</div>
</div>

<div class="claim-banner" id="claimSection">
<div class="claim-banner-icon"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/></svg></div>
<div>
<div class="claim-banner-title">Is this your winery?</div>

<div class="claim-banner-text">Claim this listing to update your hours, photos, description, and contact info: free of charge. <a href="#" class="js-open-claim" data-winery="{esc(name)}">Claim This Listing →</a></div>
</div>
</div>

{town_link}
{nearby}

</div>

<aside class="detail-sidebar"><div class="sidebar-sticky">
<div class="action-card">
<h3>Plan Your Visit</h3>
<p>Find the winery’s official site for tasting details and reservations.</p>
<div class="visit-hours"><span class="visit-hours-label">Hours</span><span class="visit-hours-value">{esc(hours)}</span></div>
<a href="https://www.google.com/search?q={mq}+website" class="action-btn gold" target="_blank" rel="noopener">Find Tasting Info</a>
<a href="https://maps.google.com/maps?q={mq}" class="action-btn outline" target="_blank" rel="noopener">Get Directions</a>
</div>
<div class="map-card">
<iframe src="https://maps.google.com/maps?q={mq}&t=&z=14&ie=UTF8&iwloc=&output=embed" width="100%" height="200" style="border:0;display:block;border-radius:10px 10px 0 0;" allowfullscreen="" loading="lazy"></iframe>
<div class="map-info">
<div class="map-address">{esc(city)}, Michigan</div>
<a class="map-link" href="https://maps.google.com/maps?q={mq}" target="_blank" rel="noopener">Get Directions →</a>
</div>
</div>

</div></aside>
</div>

<footer><div class="footer-inner">
<div class="footer-grid">
<div class="footer-brand"><div style="display:flex;flex-direction:column;"><span class="logo-main">Michigan Vineyards</span><span class="logo-sub" style="color:var(--gold);">Wine Country Guide</span></div><p>Your complete guide to Michigan wine country. 192 wineries across 11 regions, plan vineyard tours, and explore the best of the Great Lakes State.</p></div>
<div class="footer-col"><h4>Regions</h4><ul><li><a href="/regions#old-mission">Old Mission Peninsula</a></li><li><a href="/regions#leelanau">Leelanau Peninsula</a></li><li><a href="/regions#lake-michigan-shore">Lake Michigan Shore</a></li><li><a href="/regions#fennville">Fennville</a></li><li><a href="/regions#southeast-michigan">Southeast Michigan</a></li><li><a href="/regions#tip-of-the-mitt">Tip of the Mitt</a></li></ul></div>
<div class="footer-col"><h4>Explore</h4><ul><li><a href="/directory">All Wineries</a></li><li><a href="/wine-trails">Wine Trails</a></li><li><a href="/the-vine">The Vine</a></li><li><a href="/events">Events Calendar</a></li><li><a href="/plan-your-visit">Plan Your Visit</a></li></ul></div>
<div class="footer-col"><h4>Resources</h4><ul><li><a href="/about">About Us</a></li><li><a href="/advertise">Advertise</a></li><li><a href="/contact">Contact</a></li><li><a href="/sitemap">Sitemap</a></li></ul></div>
</div>
<div class="footer-bottom"><span>© 2026 MichiganVineyards.com · All Rights Reserved</span><div style="display:flex;gap:24px;"><a href="/sitemap">Sitemap</a><a href="https://traversecitywinetour.com">Traverse City Wine Tours</a></div></div>
</div></footer>

<script>
const nav=document.getElementById('mainNav');
window.addEventListener('scroll',()=>{{nav.classList.toggle('scrolled',window.scrollY>10);}});
</script>

<script src="/scripts/forms.js" defer></script>
<script src="/scripts/wineries-data.js"></script>
<script src="/scripts/winery-hero-photo.js"></script>
</body>
</html>
"""


def update_sitemap(slugs: list[str]) -> int:
    text = SITEMAP.read_text()
    added = 0
    for slug in slugs:
        loc = f"https://michiganvineyards.com/wineries/{slug}"
        if loc in text:
            continue
        entry = (
            "  <url>\n"
            f"    <loc>{loc}</loc>\n"
            f"    <lastmod>{TODAY}</lastmod>\n"
            "    <changefreq>monthly</changefreq>\n"
            "    <priority>0.7</priority>\n"
            "  </url>\n"
        )
        if "</urlset>" not in text:
            raise SystemExit("sitemap.xml missing </urlset>")
        text = text.replace("</urlset>", entry + "</urlset>")
        added += 1
    SITEMAP.write_text(text)
    return added


def main() -> None:
    entries = parse_js()
    # Preserve Filkins Coloma fix already in JS
    JSON_PATH.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n")
    print(f"Synced wineries_data.json ({len(entries)} wineries)")

    existing = {p.stem for p in WINERIES_DIR.glob("*.html")}
    template = TEMPLATE.read_text()
    created = []
    for w in entries:
        path = WINERIES_DIR / f"{w['slug']}.html"
        if path.exists():
            continue
        path.write_text(build_page(w, template, entries, existing))
        existing.add(w["slug"])
        created.append(w["slug"])
        print(f"  created wineries/{w['slug']}.html")

    added = update_sitemap([w["slug"] for w in entries])
    print(f"Created {len(created)} profile pages; added {added} sitemap URLs")
    missing = sorted({w["slug"] for w in entries} - {p.stem for p in WINERIES_DIR.glob("*.html")})
    if missing:
        print("Still missing pages:", missing)


if __name__ == "__main__":
    main()
