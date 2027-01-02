#!/usr/bin/env python3
"""Generate static /directory/<region-slug> pages from wineries_data.json.

These are crawlable regional directory views (not ?region= query URLs).
The Central Michigan page groups Northeast Michigan and Thumb & Sunrise Coast,
matching the directory filter.

Idempotent. Run from repo root:
  python3 scripts/generate-directory-region-pages.py

Also inserts new URLs into sitemap.xml when missing (lastmod 2027-01-02).
"""
from __future__ import annotations

import html
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "wineries_data.json").read_text())
OUT = ROOT / "directory"
NEAR = ROOT / "wineries-near"
LASTMOD = "2027-01-02"

REGIONS = [
    {
        "slug": "lake-michigan-shore",
        "region_keys": ["Lake Michigan Shore"],
        "display_name": "Lake Michigan Shore",
        "title": "Lake Michigan Shore Wineries Directory | MichiganVineyards.com",
        "h1": "Lake Michigan Shore",
        "h1_em": "Michigan wineries",
        "meta": "Browse every Lake Michigan Shore winery in the Michigan Vineyards directory — St. Joseph, Baroda, Paw Paw, and nearby towns — with links to each tasting room.",
        "intro": "These are the Lake Michigan Shore tasting rooms in our directory. Southwest Michigan’s longer season shows up in the reds, and most visitors base in St. Joseph, Baroda, or Paw Paw.",
        "ava_href": "/regions/lake-michigan-shore",
        "ava_label": "Lake Michigan Shore AVA guide",
        "map_region": "Lake Michigan Shore",
        "trail_href": "/wine-trails/lake-michigan-shore",
        "trail_label": "Lake Michigan Shore Wine Trail",
        "hero_img": "/images/regions/lake-michigan-shore-1.webp",
        "accent": "#3A5A7A",
    },
    {
        "slug": "fennville",
        "region_keys": ["Fennville"],
        "display_name": "Fennville",
        "title": "Fennville Wineries Directory | MichiganVineyards.com",
        "h1": "Fennville",
        "h1_em": "Michigan wineries",
        "meta": "See every Fennville winery in the Michigan Vineyards directory, near Fennville, Douglas, and Saugatuck, with links to each tasting-room page.",
        "intro": "Fennville is a compact pocket of tasting rooms inland from Saugatuck and Douglas. Use this list for every Fennville winery on the site, then open a winery page for hours.",
        "ava_href": "/regions/fennville",
        "ava_label": "Fennville AVA guide",
        "map_region": "Fennville",
        "trail_href": "/fennville",
        "trail_label": "Fennville visitor guide",
        "hero_img": "/images/regions/fennville-1.webp",
        "accent": "#6A4A7A",
        "extra_links": [("/wine-trails/lake-michigan-shore", "Lake Michigan Shore Wine Trail")],
    },
    {
        "slug": "old-mission",
        "region_keys": ["Old Mission"],
        "display_name": "Old Mission Peninsula",
        "title": "Old Mission Peninsula Wineries Directory | MichiganVineyards.com",
        "h1": "Old Mission Peninsula",
        "h1_em": "Michigan wineries",
        "meta": "Browse every Old Mission Peninsula winery in the Michigan Vineyards directory — Traverse City tasting rooms along the peninsula, with hours and winery pages.",
        "intro": "Old Mission is a short peninsula drive north of Traverse City. This directory list covers every Old Mission tasting room on the site, so you can pick stops before you head up M-37.",
        "sister_html": 'If you would rather not drive the peninsula yourself, <a href="https://traversecitywinetour.com" target="_blank" rel="noopener">Traverse City wine tours</a> cover Old Mission tasting days from town.',
        "ava_href": "/regions/old-mission",
        "ava_label": "Old Mission Peninsula AVA guide",
        "map_region": "Old Mission",
        "trail_href": "/wine-trails/old-mission",
        "trail_label": "Old Mission Peninsula Wine Trail",
        "hero_img": "/images/regions/old-mission-2.webp",
        "accent": "#8B5E3C",
    },
    {
        "slug": "leelanau",
        "region_keys": ["Leelanau"],
        "display_name": "Leelanau Peninsula",
        "title": "Leelanau Peninsula Wineries Directory | MichiganVineyards.com",
        "h1": "Leelanau Peninsula",
        "h1_em": "Michigan wineries",
        "meta": "Browse every Leelanau Peninsula winery in the Michigan Vineyards directory — Suttons Bay, Lake Leelanau, Traverse City, and nearby towns.",
        "intro": "Leelanau has more tasting rooms than Old Mission, spread from Traverse City and Suttons Bay toward Northport and Glen Arbor. This page lists every Leelanau winery in the directory.",
        "sister_html": 'For a planned tasting day on Leelanau, see <a href="https://traversecitywinetour.com" target="_blank" rel="noopener">Traverse City wine tours</a>. After you are back in town, <a href="https://michiganhappyhour.com/regions/traverse-city" target="_blank" rel="noopener">Traverse City happy hour</a> listings can help with the evening.',
        "ava_href": "/regions/leelanau",
        "ava_label": "Leelanau Peninsula AVA guide",
        "map_region": "Leelanau",
        "trail_href": "/wine-trails/leelanau",
        "trail_label": "Leelanau Peninsula Wine Trail",
        "hero_img": "/images/regions/leelanau-1.webp",
        "accent": "#3A6B4A",
    },
    {
        "slug": "tip-of-the-mitt",
        "region_keys": ["Tip of the Mitt"],
        "display_name": "Tip of the Mitt",
        "title": "Tip of the Mitt Wineries Directory | MichiganVineyards.com",
        "h1": "Tip of the Mitt",
        "h1_em": "Michigan wineries",
        "meta": "Browse every Tip of the Mitt winery in the Michigan Vineyards directory — Petoskey, Harbor Springs, Charlevoix, and nearby northern Michigan towns.",
        "intro": "Tip of the Mitt tasting rooms sit around Petoskey, Harbor Springs, Charlevoix, and nearby lake towns. This directory list is the full set of Tip of the Mitt wineries on the site.",
        "sister_html": 'If you are pairing tastings with a night in Petoskey or Charlevoix, <a href="https://michiganhappyhour.com/regions/charlevoix-petoskey" target="_blank" rel="noopener">Charlevoix and Petoskey happy hour</a> listings cover nearby bars and restaurants.',
        "ava_href": "/regions/tip-of-the-mitt",
        "ava_label": "Tip of the Mitt AVA guide",
        "map_region": "Tip of the Mitt",
        "trail_href": "/wine-trails/petoskey",
        "trail_label": "Petoskey Wine Region trail",
        "hero_img": "/images/regions/tip-of-the-mitt-1.webp",
        "accent": "#5A7A5A",
    },
    {
        "slug": "southeast-michigan",
        "region_keys": ["Southeast Michigan"],
        "display_name": "Southeast Michigan",
        "title": "Southeast Michigan Wineries Directory | MichiganVineyards.com",
        "h1": "Southeast Michigan",
        "h1_em": "Michigan wineries",
        "meta": "Browse every Southeast Michigan winery in the Michigan Vineyards directory — Detroit, Ann Arbor, the Irish Hills, and nearby towns.",
        "intro": "Southeast Michigan tasting rooms sit closer to Detroit, Ann Arbor, and Toledo than the northern peninsulas. Use this list for every Southeast winery in the directory, including River Raisin trail stops.",
        "ava_href": None,
        "ava_label": None,
        "map_region": "Southeast Michigan",
        "trail_href": "/wine-trails/river-raisin",
        "trail_label": "River Raisin Wine Trail",
        "hero_img": "/images/regions/southeast-michigan-1.webp",
        "accent": "#7A5A3A",
        "extra_links": [("/the-vine/southeast-michigan-wineries", "Southeast Michigan wineries guide")],
    },
    {
        "slug": "west-michigan",
        "region_keys": ["West Michigan"],
        "display_name": "West Michigan",
        "title": "West Michigan Wineries Directory | MichiganVineyards.com",
        "h1": "West Michigan",
        "h1_em": "Michigan wineries",
        "meta": "Browse every West Michigan winery in the Michigan Vineyards directory — Grand Rapids, Kalamazoo, the lakeshore, and nearby towns.",
        "intro": "West Michigan tasting rooms sit around Grand Rapids, Kalamazoo, and the lakeshore towns north of Holland. This page lists every West Michigan winery in the directory.",
        "ava_href": None,
        "ava_label": None,
        "map_region": "West Michigan",
        "trail_href": "/wine-trails",
        "trail_label": "Michigan wine trails",
        "hero_img": "/images/regions/west-michigan-1.webp",
        "accent": "#4A6A5A",
    },
    {
        "slug": "central-michigan",
        "region_keys": ["Central Michigan", "Northeast Michigan", "Thumb & Sunrise Coast"],
        "display_name": "Central, Northeast & Thumb",
        "title": "Central, Northeast & Thumb Michigan Wineries Directory | MichiganVineyards.com",
        "h1": "Central, Northeast & Thumb",
        "h1_em": "Michigan wineries",
        "meta": "Browse Central Michigan, Northeast Michigan, and Thumb & Sunrise Coast wineries in one directory list, matching the Central/NE filter on the main winery directory.",
        "intro": "The main directory groups Central Michigan with Northeast Michigan and the Thumb & Sunrise Coast. This page uses the same grouping, so you can browse those tasting rooms in one list.",
        "ava_href": None,
        "ava_label": None,
        "map_region": "Central Michigan",
        "trail_href": "/wine-trails",
        "trail_label": "Michigan wine trails",
        "hero_img": "/images/regions/central-michigan-1.webp",
        "accent": "#5A5A3A",
    },
    {
        "slug": "upper-peninsula",
        "region_keys": ["Upper Peninsula"],
        "display_name": "Upper Peninsula",
        "title": "Upper Peninsula Wineries Directory | MichiganVineyards.com",
        "h1": "Upper Peninsula",
        "h1_em": "Michigan wineries",
        "meta": "Browse every Upper Peninsula winery in the Michigan Vineyards directory — from the Soo and St. Ignace to Menominee and nearby U.P. towns.",
        "intro": "Upper Peninsula tasting rooms are spread across a long road trip rather than a tight afternoon loop. This directory list covers every U.P. winery on the site.",
        "ava_href": None,
        "ava_label": None,
        "map_region": "Upper Peninsula",
        "trail_href": "/wine-trails/upper-peninsula",
        "trail_label": "Upper Peninsula Wine Trail",
        "hero_img": "/images/regions/upper-peninsula-1.webp",
        "accent": "#4A6A6A",
    },
]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def town_slug(city: str) -> str:
    return (
        city.lower()
        .replace(".", "")
        .replace("'", "")
        .replace("&", "and")
        .replace(" ", "-")
    )


def known_str(w: dict) -> str:
    k = w.get("known") or []
    if isinstance(k, list):
        return " · ".join(k[:4])
    return str(k)


def wineries_for(region: dict) -> list[dict]:
    keys = set(region["region_keys"])
    return sorted(
        [w for w in DATA if w.get("region") in keys],
        key=lambda w: (w.get("city") or "", w.get("name") or ""),
    )


def winery_item(w: dict) -> str:
    known = known_str(w)
    hours = w.get("hours") or "Check winery page"
    region = w.get("region") or ""
    return f"""      <li class="winery-row">
        <a href="/wineries/{esc(w['slug'])}">{esc(w['name'])}</a>
        <span class="wr-meta">{esc(w.get('city') or '')} · {esc(region)}</span>
        <span class="wr-known">{esc(known)}</span>
        <span class="wr-hours">{esc(hours)}</span>
      </li>"""


def town_sections(wineries: list[dict]) -> str:
    by_town: dict[str, list[dict]] = defaultdict(list)
    for w in wineries:
        by_town[w.get("city") or "Michigan"].append(w)
    parts: list[str] = []
    for city in sorted(by_town.keys()):
        group = by_town[city]
        items = "\n".join(winery_item(w) for w in group)
        slug = town_slug(city)
        near = ""
        if (NEAR / f"{slug}.html").exists():
            near = f' <a class="town-near" href="/wineries-near/{esc(slug)}">Wineries near {esc(city)}</a>'
        parts.append(
            f"""    <section class="town-block" id="town-{esc(slug)}">
      <div class="town-heading">
        <h2>{esc(city)}</h2>
        <span class="town-count">{len(group)} tasting room{"s" if len(group) != 1 else ""}</span>{near}
      </div>
      <ul class="winery-list">
{items}
      </ul>
    </section>"""
        )
    return "\n".join(parts)


def town_chips(wineries: list[dict], limit: int = 10) -> str:
    cities = []
    seen = set()
    for w in wineries:
        city = w.get("city") or ""
        if not city or city in seen:
            continue
        slug = town_slug(city)
        if (NEAR / f"{slug}.html").exists():
            cities.append((city, slug))
            seen.add(city)
    chips = [
        f'      <a href="/wineries-near/{esc(slug)}">{esc(city)}</a>'
        for city, slug in cities[:limit]
    ]
    return "\n".join(chips)


def other_region_links(current: str) -> str:
    links = []
    for region in REGIONS:
        if region["slug"] == current:
            continue
        links.append(
            f'      <a href="/directory/{esc(region["slug"])}">{esc(region["display_name"])}</a>'
        )
    return "\n".join(links)


def render(region: dict) -> str:
    wineries = wineries_for(region)
    count = len(wineries)
    url = f"https://michiganvineyards.com/directory/{region['slug']}"
    map_href = f"/michigan-wineries-map?region={quote(region['map_region'])}"
    plan_bits = [
        f'      <a href="{esc(map_href)}">See this region on the map</a>',
        f'      <a href="{esc(region["trail_href"])}">{esc(region["trail_label"])}</a>',
        '      <a href="/directory">Full winery directory</a>',
        '      <a href="/wineries-near">Wineries by town</a>',
    ]
    if region.get("ava_href"):
        plan_bits.insert(
            0,
            f'      <a href="{esc(region["ava_href"])}">{esc(region["ava_label"])}</a>',
        )
    for href, label in region.get("extra_links") or []:
        plan_bits.append(f'      <a href="{esc(href)}">{esc(label)}</a>')

    ava_line = ""
    if region.get("ava_href"):
        ava_line = (
            f'    <p class="intro-copy">For grapes, timing, and trip notes, read the '
            f'<a href="{esc(region["ava_href"])}">{esc(region["ava_label"])}</a>.</p>\n'
        )
    sister_block = ""
    if region.get("sister_html"):
        sister_block = f'  <p class="intro-copy">{region["sister_html"]}</p>\n'

    item_list = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": region["title"].replace(" | MichiganVineyards.com", ""),
        "description": region["meta"],
        "url": url,
        "isPartOf": {"@id": "https://michiganvineyards.com/#website"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": count,
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "url": f"https://michiganvineyards.com/wineries/{w['slug']}",
                    "name": w["name"],
                }
                for i, w in enumerate(wineries)
            ],
        },
    }
    breadcrumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": 1,
                "name": "Home",
                "item": "https://michiganvineyards.com",
            },
            {
                "@type": "ListItem",
                "position": 2,
                "name": "Wineries",
                "item": "https://michiganvineyards.com/directory",
            },
            {
                "@type": "ListItem",
                "position": 3,
                "name": region["display_name"],
                "item": url,
            },
        ],
    }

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
<title>{esc(region['title'])}</title>
<meta content="{esc(region['meta'])}" name="description"/>
<link rel="canonical" href="{esc(url)}"/>
<style>
*,*::before,*::after{{margin:0;padding:0;box-sizing:border-box;}}
:root{{
  --forest:#1B3A2D;--forest-deep:#0F2419;--forest-light:#2A5040;
  --gold:#C9A96E;--gold-light:#D4BC8B;--gold-warm:#B8943F;
  --cream:#F5F0E8;--cream-dark:#EDE6D8;
  --sage:#8FA68F;--sage-light:#B8CCB0;
  --charcoal:#2C2420;--text:#3A3330;--text-light:#7A7068;--white:#FEFCF9;
  --region:{region['accent']};
}}
html{{scroll-behavior:smooth;font-size:17px;}}
body{{font-family:'Inter',sans-serif;color:var(--text);background:var(--white);overflow-x:hidden;}}
.top-bar{{background:var(--forest-deep);color:var(--sage-light);font-size:0.72rem;letter-spacing:0.1em;text-transform:uppercase;padding:9px 0;text-align:center;}}
.top-bar a{{color:var(--gold-light);text-decoration:none;}}
nav{{position:sticky;top:0;z-index:100;background:rgba(254,252,249,0.96);backdrop-filter:blur(12px);border-bottom:1px solid rgba(27,58,45,0.06);}}
.nav-inner{{max-width:1340px;margin:0 auto;padding:0 40px;display:flex;align-items:center;justify-content:space-between;height:72px;}}
.logo{{display:flex;align-items:center;gap:12px;text-decoration:none;}}
.logo-icon{{width:36px;height:36px;background:var(--forest);border-radius:50%;display:flex;align-items:center;justify-content:center;}}
.logo-icon::after{{content:'';width:10px;height:10px;border:2px solid var(--gold);border-radius:50% 0 50% 50%;transform:rotate(-45deg);display:block;}}
.logo-text{{display:flex;flex-direction:column;line-height:1;}}
.logo-main{{font-family:'Inter',sans-serif;font-size:1.35rem;font-weight:600;color:var(--forest);}}
.logo-sub{{font-size:0.56rem;letter-spacing:0.28em;text-transform:uppercase;color:var(--gold-warm);margin-top:2px;}}
.nav-links{{display:flex;gap:28px;list-style:none;align-items:center;}}
.nav-links a{{text-decoration:none;font-size:0.78rem;font-weight:500;letter-spacing:0.04em;text-transform:uppercase;color:var(--text);}}
.nav-links a.active{{color:var(--forest);}}
.nav-cta{{background:var(--forest)!important;color:var(--cream)!important;padding:10px 22px!important;border-radius:4px;}}
.nav-toggle{{display:none;background:none;border:none;cursor:pointer;padding:8px;}}
.page-hero{{position:relative;min-height:38vh;display:flex;align-items:flex-end;overflow:hidden;}}
.page-hero-bg{{position:absolute;inset:0;background:url('{esc(region['hero_img'])}') center/cover no-repeat;background-color:var(--region);}}
.page-hero-bg::before{{content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(15,36,25,0.35) 0%,rgba(15,36,25,0.88) 100%);}}
.page-hero-content{{position:relative;z-index:2;max-width:1340px;width:100%;margin:0 auto;padding:80px 40px 48px;}}
.page-hero-tag{{font-size:0.66rem;letter-spacing:0.28em;text-transform:uppercase;color:var(--gold);margin-bottom:14px;}}
.page-hero h1{{font-family:'Inter',sans-serif;font-size:clamp(2rem,4.4vw,3.1rem);font-weight:800;line-height:1.12;color:var(--cream);}}
.page-hero h1 em{{font-style:normal;font-weight:700;color:var(--gold-light);}}
.page-hero-desc{{font-size:1.05rem;line-height:1.7;color:rgba(245,240,232,0.72);margin-top:12px;max-width:640px;}}
.breadcrumbs{{max-width:1340px;margin:0 auto;padding:14px 40px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:0.76rem;color:var(--text-light);}}
.breadcrumbs a{{color:var(--text-light);text-decoration:none;}}
.breadcrumbs .current{{color:var(--forest);font-weight:500;}}
.section{{max-width:1340px;margin:0 auto;padding:28px 40px 12px;}}
.intro-copy{{font-size:0.98rem;line-height:1.8;color:var(--text);margin-bottom:14px;max-width:760px;}}
.intro-copy a{{color:var(--forest);font-weight:600;text-decoration:none;border-bottom:1px solid rgba(27,58,45,0.2);}}
.plan-strip{{display:flex;flex-wrap:wrap;gap:10px;margin:8px 0 18px;}}
.plan-strip a{{display:inline-flex;padding:10px 16px;border:1px solid rgba(27,58,45,0.12);text-decoration:none;color:var(--forest);font-size:0.82rem;font-weight:500;}}
.plan-strip a:hover{{border-color:var(--region);}}
.town-block{{margin:28px 0 8px;}}
.town-heading{{display:flex;flex-wrap:wrap;align-items:baseline;gap:12px 18px;margin-bottom:12px;padding-bottom:8px;border-bottom:1px solid rgba(27,58,45,0.1);}}
.town-heading h2{{font-size:1.25rem;color:var(--forest);font-weight:700;}}
.town-count{{font-size:0.78rem;color:var(--text-light);}}
.town-near{{font-size:0.78rem;font-weight:600;color:var(--region);text-decoration:none;}}
.winery-list{{list-style:none;display:flex;flex-direction:column;}}
.winery-row{{display:grid;grid-template-columns:minmax(180px,1.3fr) minmax(140px,0.8fr) 1.4fr minmax(140px,0.9fr);gap:8px 16px;padding:14px 0;border-bottom:1px solid rgba(27,58,45,0.08);}}
.winery-row a{{color:var(--forest);font-weight:600;text-decoration:none;}}
.winery-row a:hover{{text-decoration:underline;}}
.wr-meta,.wr-known,.wr-hours{{font-size:0.84rem;color:var(--text-light);line-height:1.45;}}
.wr-known{{color:var(--text);}}
.other-regions{{max-width:1340px;margin:0 auto;padding:36px 40px 64px;}}
.other-regions h2{{font-size:1.25rem;color:var(--forest);margin-bottom:14px;}}
.other-grid{{display:flex;flex-wrap:wrap;gap:10px;}}
.other-grid a{{padding:10px 16px;border:1px solid rgba(27,58,45,0.1);text-decoration:none;color:var(--forest);font-size:0.82rem;font-weight:500;}}
footer{{background:var(--charcoal);padding:70px 40px 36px;color:rgba(245,240,232,0.6);}}
.footer-inner{{max-width:1340px;margin:0 auto;}}
.footer-grid{{display:grid;grid-template-columns:1.5fr 1fr 1fr 1fr;gap:50px;margin-bottom:50px;}}
.footer-brand p{{font-size:.86rem;line-height:1.7;margin-top:14px;color:rgba(245,240,232,0.4);}}
.footer-col h4{{font-size:.7rem;letter-spacing:.2em;text-transform:uppercase;color:var(--gold);margin-bottom:18px;}}
.footer-col ul{{list-style:none;}}.footer-col li{{margin-bottom:9px;}}
.footer-col a{{font-size:.86rem;color:rgba(245,240,232,0.4);text-decoration:none;}}
.footer-bottom{{border-top:1px solid rgba(245,240,232,0.07);padding-top:28px;display:flex;justify-content:space-between;align-items:center;font-size:.76rem;}}
.footer-bottom a{{color:rgba(245,240,232,0.35);text-decoration:none;}}
@media(max-width:900px){{
  .winery-row{{grid-template-columns:1fr;gap:4px;}}
  .nav-links{{display:none;position:absolute;top:72px;left:0;right:0;background:var(--white);flex-direction:column;padding:20px 40px;gap:14px;}}
  .nav-links.show{{display:flex;}}.nav-toggle{{display:block;}}
  .page-hero-content,.section,.other-regions,.breadcrumbs{{padding-left:20px;padding-right:20px;}}
  .footer-grid{{grid-template-columns:1fr;gap:28px;}}
  .footer-bottom{{flex-direction:column;gap:10px;text-align:center;}}
}}
</style>
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="MichiganVineyards.com"/>
<meta property="og:title" content="{esc(region['title'].replace(' | MichiganVineyards.com', ''))}"/>
<meta property="og:description" content="{esc(region['meta'])}"/>
<meta property="og:url" content="{esc(url)}"/>
<meta property="og:image" content="https://michiganvineyards.com{esc(region['hero_img'])}"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{esc(region['title'].replace(' | MichiganVineyards.com', ''))}"/>
<meta name="twitter:description" content="{esc(region['meta'])}"/>
<script type="application/ld+json">
{json.dumps(item_list, indent=2)}
</script>
<script type="application/ld+json">
{json.dumps(breadcrumb, indent=2)}
</script>
</head>
<body>
<div class="top-bar">{count} {esc(region['display_name'])} wineries · <a href="/directory">Full directory</a> · <a href="/plan-your-visit">Plan your visit</a></div>
<nav id="mainNav">
  <div class="nav-inner">
    <a class="logo" href="/">
      <div class="logo-icon"></div>
      <div class="logo-text">
        <span class="logo-main">Michigan Vineyards</span>
        <span class="logo-sub">Wine Country Guide</span>
      </div>
    </a>
    <button class="nav-toggle" aria-label="Menu" onclick="document.querySelector('.nav-links').classList.toggle('show')">
      <svg width="22" height="22" fill="none" stroke="#1B3A2D" stroke-width="2"><path d="M3 6h16M3 11h16M3 16h16"/></svg>
    </button>
    <ul class="nav-links">
      <li><a class="active" href="/directory">Wineries</a></li>
      <li><a href="/regions">Regions</a></li>
      <li><a href="/wine-trails">Wine Trails</a></li>
      <li><a href="/the-vine">The Vine</a></li>
      <li><a href="/events">Events</a></li>
      <li><a class="nav-cta" href="/plan-your-visit">Plan Your Visit</a></li>
    </ul>
  </div>
</nav>

<section class="page-hero">
  <div class="page-hero-bg" aria-hidden="true"></div>
  <div class="page-hero-content">
    <div class="page-hero-tag">Winery directory · {esc(region['display_name'])}</div>
    <h1>{esc(region['h1'])}<br/><em>{esc(region['h1_em'])}</em></h1>
    <p class="page-hero-desc">{count} tasting rooms in this part of Michigan. Open a winery for hours, then use the map or nearby towns to plan the rest of the day.</p>
  </div>
</section>

<div class="breadcrumbs">
  <a href="/">Home</a><span>›</span>
  <a href="/directory">Wineries</a><span>›</span>
  <span class="current">{esc(region['display_name'])}</span>
</div>

<section class="section">
  <p class="intro-copy">{esc(region['intro'])}</p>
{ava_line}{sister_block}  <div class="plan-strip">
{chr(10).join(plan_bits)}
  </div>
  <div class="plan-strip">
{town_chips(wineries)}
  </div>
</section>

<section class="section" id="wineries">
{town_sections(wineries)}
</section>

<section class="other-regions">
  <h2>More regional winery lists</h2>
  <div class="other-grid">
{other_region_links(region['slug'])}
    <a href="/directory">All Michigan wineries</a>
  </div>
</section>

<footer>
  <div class="footer-inner">
    <div class="footer-grid">
      <div class="footer-brand">
        <div style="display:flex;flex-direction:column;">
          <span class="logo-main" style="color:var(--cream);">Michigan Vineyards</span>
          <span class="logo-sub" style="color:var(--gold);">Wine Country Guide</span>
        </div>
        <p>Your complete guide to Michigan wine country — wineries, regions, wine trails, and trip planning across the state.</p>
      </div>
      <div class="footer-col">
        <h4>Directory lists</h4>
        <ul>
          <li><a href="/directory/old-mission">Old Mission Peninsula</a></li>
          <li><a href="/directory/leelanau">Leelanau Peninsula</a></li>
          <li><a href="/directory/lake-michigan-shore">Lake Michigan Shore</a></li>
          <li><a href="/directory/fennville">Fennville</a></li>
          <li><a href="/directory/tip-of-the-mitt">Tip of the Mitt</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h4>Explore</h4>
        <ul>
          <li><a href="/directory">All Wineries</a></li>
          <li><a href="/michigan-wineries-map">Wineries Map</a></li>
          <li><a href="/wine-trails">Wine Trails</a></li>
          <li><a href="/the-vine">The Vine</a></li>
          <li><a href="/plan-your-visit">Plan Your Visit</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h4>Resources</h4>
        <ul>
          <li><a href="/about">About Us</a></li>
          <li><a href="/advertise">Advertise</a></li>
          <li><a href="/contact">Contact</a></li>
          <li><a href="/sitemap">Sitemap</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© 2026 MichiganVineyards.com · All Rights Reserved</span>
      <div style="display:flex;gap:24px;">
        <a href="/sitemap">Sitemap</a>
        <a href="https://traversecitywinetour.com">Traverse City Wine Tours</a>
      </div>
    </div>
  </div>
</footer>
</body>
</html>
"""


def update_sitemap(slugs: list[str]) -> None:
    path = ROOT / "sitemap.xml"
    text = path.read_text()
    for slug in slugs:
        loc = f"https://michiganvineyards.com/directory/{slug}"
        if loc in text:
            continue
        entry = (
            f"  <url>\n"
            f"    <loc>{loc}</loc>\n"
            f"    <lastmod>{LASTMOD}</lastmod>\n"
            f"    <changefreq>weekly</changefreq>\n"
            f"    <priority>0.85</priority>\n"
            f"  </url>\n"
        )
        anchor = "https://michiganvineyards.com/directory</loc>"
        idx = text.find(anchor)
        if idx != -1:
            end = text.find("</url>", idx)
            if end != -1:
                insert_at = end + len("</url>\n")
                text = text[:insert_at] + entry + text[insert_at:]
                continue
        text = text.replace("</urlset>", entry + "</urlset>")
    # Bump /directory lastmod
    import re

    text = re.sub(
        r"(<loc>https://michiganvineyards.com/directory</loc>\s*<lastmod>)[^<]+",
        rf"\g<1>{LASTMOD}",
        text,
        count=1,
    )
    path.write_text(text)
    print(f"Updated {path.relative_to(ROOT)}")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    counts = []
    for region in REGIONS:
        wineries = wineries_for(region)
        path = OUT / f"{region['slug']}.html"
        path.write_text(render(region))
        print(f"Wrote {path.relative_to(ROOT)} ({len(wineries)} wineries)")
        counts.append((region["slug"], len(wineries)))
    update_sitemap([r["slug"] for r in REGIONS])
    print("Counts:", ", ".join(f"{s}={n}" for s, n in counts))


if __name__ == "__main__":
    main()
