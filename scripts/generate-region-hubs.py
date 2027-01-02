#!/usr/bin/env python3
"""Generate static /regions/<ava-slug> hub pages from wineries_data.json.

Idempotent. Run from repo root:
  python3 scripts/generate-region-hubs.py

Also inserts hub URLs into sitemap.xml when missing.
"""
from __future__ import annotations

import html
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "wineries_data.json").read_text())
OUT = ROOT / "regions"
TODAY = date.today().isoformat()

# Michigan's five official AVAs as described on /regions.
# Winery membership uses the existing `region` field in wineries_data.json.
AVAS = [
    {
        "slug": "lake-michigan-shore",
        "region_key": "Lake Michigan Shore",
        "display_name": "Lake Michigan Shore",
        "short_name": "Lake Michigan Shore",
        "title": "Lake Michigan Shore Wineries (AVA): Complete Guide & Map | MichiganVineyards.com",
        "h1": "Lake Michigan Shore Wineries",
        "h1_em": "AVA Guide & Map",
        "meta": "Explore every Lake Michigan Shore AVA winery on this site — towns from Baroda to Paw Paw, map links, the wine trail, and trip tips for southwest Michigan wine country.",
        "og_title": "Lake Michigan Shore Wineries (AVA): Complete Guide & Map",
        "tag": "Official AVA · Est. 1983 · Southwest Michigan",
        "hero_desc": "Michigan’s largest AVA: longer-season reds, glacial hills, and tasting rooms from St. Joseph and Baroda through Coloma and Paw Paw.",
        "accent": "#3A5A7A",
        "hero_img": "/images/regions/lake-michigan-shore-1.webp",
        "where": "Berrien and Van Buren Counties along Michigan’s southwest shore, roughly from New Buffalo toward South Haven and inland to Paw Paw.",
        "intro_paras": [
            "Lake Michigan Shore is Michigan’s largest American Viticultural Area, established in 1983. Lake Michigan’s lake effect lengthens the growing season compared with the northern peninsulas, which is why Cabernet Franc, Merlot, and other longer-season reds show up more often here.",
            "Base in St. Joseph, Baroda, Benton Harbor, Coloma, or Paw Paw and hop between nearby towns rather than zigzagging the whole AVA in one afternoon. St. Julian in Paw Paw is Michigan’s oldest winery (est. 1921); Tabor Hill helped spark the state’s vinifera push in the early 1970s.",
            "The Fennville AVA sits nested inside the northern edge of Lake Michigan Shore. This hub lists Lake Michigan Shore directory wineries; use the Fennville hub for that nested cluster around Saugatuck–Holland.",
        ],
        "grapes": ["Cabernet Franc", "Merlot", "Pinot Noir", "Riesling", "Chardonnay", "Vidal Blanc"],
        "best_time": "Summer and early fall are peak patio season; book ahead on weekends. Spring brings quieter tasting rooms and new releases; winter is slower but many rooms stay open — confirm hours before you go.",
        "trail_href": "/wine-trails/lake-michigan-shore",
        "trail_label": "Lake Michigan Shore Wine Trail",
        "directory_href": "/directory/lake-michigan-shore",
        "map_href": "/michigan-wineries-map?region=Lake%20Michigan%20Shore",
        "town_links": [
            ("Baroda", "/wineries-near/baroda"),
            ("Benton Harbor", "/wineries-near/benton-harbor"),
            ("Berrien Springs", "/wineries-near/berrien-springs"),
            ("Buchanan", "/wineries-near/buchanan"),
            ("Coloma", "/wineries-near/coloma"),
            ("Paw Paw", "/wineries-near/paw-paw"),
            ("South Haven", "/wineries-near/south-haven"),
            ("St. Joseph", "/wineries-near/st-joseph"),
        ],
        "related_links": [
            ("Southwest Michigan wineries guide", "/the-vine/southwest-michigan-wineries"),
            ("Fennville AVA hub", "/regions/fennville"),
            ("Fennville visitor guide", "/fennville"),
            ("Plan your visit", "/plan-your-visit"),
            ("Events", "/events"),
        ],
        "faqs": [
            (
                "What is the Lake Michigan Shore AVA?",
                "It is Michigan’s largest official wine appellation (established 1983), covering southwest Michigan vineyard country influenced by Lake Michigan’s lake effect and a longer growing season than the northern peninsulas.",
            ),
            (
                "How is Lake Michigan Shore different from Fennville?",
                "Fennville is its own smaller AVA nested inside the northern part of Lake Michigan Shore. Fennville leans aromatic whites, sparkling, and orchard country near Saugatuck–Holland; the broader Lake Michigan Shore corridor around Baroda, Buchanan, and Paw Paw is better known for longer-season reds.",
            ),
            (
                "How many wineries are listed for Lake Michigan Shore on this site?",
                "This hub lists every winery in our directory tagged Lake Michigan Shore, grouped by town. Counts can change as we add or update tasting rooms.",
            ),
            (
                "Is there a Lake Michigan Shore wine trail?",
                "Yes. The organized Lake Michigan Shore Wine Trail lists member tasting rooms across the AVA. Trail membership is a subset of all Lake Michigan Shore wineries — use both this hub and the trail page when you plan.",
            ),
        ],
    },
    {
        "slug": "fennville",
        "region_key": "Fennville",
        "display_name": "Fennville",
        "short_name": "Fennville",
        "title": "Fennville Wineries (AVA): Complete Guide & Map | MichiganVineyards.com",
        "h1": "Fennville Wineries",
        "h1_em": "AVA Guide & Map",
        "meta": "Browse every Fennville AVA winery on this site — tasting rooms near Fennville, Douglas, and Saugatuck, plus map, trail, and trip-planning links for Michigan’s pioneering AVA.",
        "og_title": "Fennville Wineries (AVA): Complete Guide & Map",
        "tag": "Official AVA · Est. 1981 · Allegan County",
        "hero_desc": "Michigan’s pioneering AVA — nested inside Lake Michigan Shore — with sandy soils, lake-cooled whites, cider, and an easy day from Saugatuck or Grand Rapids.",
        "accent": "#6A4A7A",
        "hero_img": "/images/regions/fennville-1.webp",
        "where": "Allegan County in southwest Michigan, inland from Saugatuck–Douglas and west of Holland, nested inside the larger Lake Michigan Shore AVA.",
        "intro_paras": [
            "Fennville earned federal AVA status in 1981 — the same year as Napa Valley, and among the earliest AVAs in the United States. Sandy glacial soils and a lake-moderated climate favor aromatic whites, sparkling wines, fruit-forward hybrids, and a serious cider scene.",
            "Fenn Valley Vineyards has grown grapes here since 1973 and still anchors many visitor itineraries. Base in Saugatuck, Douglas, Holland, or Fennville itself for a compact tasting loop.",
            "For longer-season reds and the denser Baroda–Buchanan–Paw Paw corridor, continue into the broader Lake Michigan Shore hub a short drive south.",
        ],
        "grapes": ["Riesling", "Chardonnay", "Chambourcin", "Vignoles", "Sparkling"],
        "best_time": "Summer and early fall for patios and orchard country; spring for quieter rooms and new releases. Confirm seasonal hours, especially midweek in the shoulder seasons.",
        "trail_href": "/wine-trails/lake-michigan-shore",
        "trail_label": "Lake Michigan Shore Wine Trail",
        "directory_href": "/directory/fennville",
        "map_href": "/michigan-wineries-map?region=Fennville",
        "town_links": [
            ("Fennville", "/wineries-near/fennville"),
            ("Douglas", "/wineries-near/douglas"),
            ("Saugatuck", "/wineries-near/saugatuck"),
        ],
        "related_links": [
            ("Fennville visitor guide", "/fennville"),
            ("Lake Michigan Shore AVA hub", "/regions/lake-michigan-shore"),
            ("Southwest Michigan wineries guide", "/the-vine/southwest-michigan-wineries"),
            ("Plan your visit", "/plan-your-visit"),
            ("Events", "/events"),
        ],
        "faqs": [
            (
                "What is the Fennville AVA?",
                "Fennville is a Michigan wine appellation established in 1981 in Allegan County. It sits nested inside the larger Lake Michigan Shore AVA and is known for sandy soils and lake-influenced whites, sparkling wines, and cider.",
            ),
            (
                "Is Fennville the same as Lake Michigan Shore?",
                "No. Fennville is its own AVA inside Lake Michigan Shore. Use this page for the Fennville cluster and the Lake Michigan Shore hub for the wider southwest map.",
            ),
            (
                "Where should I stay for a Fennville tasting day?",
                "Saugatuck, Douglas, Holland, and Fennville itself are the usual bases. Most tasting rooms sit on a compact loop compared with the longer Lake Michigan Shore corridor farther south.",
            ),
        ],
    },
    {
        "slug": "old-mission",
        "region_key": "Old Mission",
        "display_name": "Old Mission Peninsula",
        "short_name": "Old Mission",
        "title": "Old Mission Peninsula Wineries (AVA): Complete Guide & Map | MichiganVineyards.com",
        "h1": "Old Mission Peninsula Wineries",
        "h1_em": "AVA Guide & Map",
        "meta": "Explore every Old Mission Peninsula AVA winery on this site — Traverse City tasting rooms, map links, the wine trail, and tips for Michigan’s 45th-parallel wine country.",
        "og_title": "Old Mission Peninsula Wineries (AVA): Complete Guide & Map",
        "tag": "Official AVA · Est. 1987 · Traverse City",
        "hero_desc": "A slender peninsula into Grand Traverse Bay on the 45th parallel — Riesling, ice wine, and estate tasting rooms minutes from Traverse City.",
        "accent": "#8B5E3C",
        "hero_img": "/images/regions/old-mission-2.webp",
        "where": "Old Mission Peninsula north of Traverse City, a narrow finger of land between the east and west arms of Grand Traverse Bay.",
        "intro_paras": [
            "Old Mission Peninsula became an official AVA in 1987. Surrounded by bay water, the peninsula sits on the 45th parallel and produces aromatic whites — especially Riesling — along with ice wine and cool-climate reds.",
            "Chateau Grand Traverse helped launch modern Michigan wine here in 1974. Most tasting rooms sit along a single peninsula drive from Traverse City, so you can visit several stops without long highway hops.",
            "Pair Old Mission with nearby Leelanau for a two-peninsula Traverse City weekend, or stay on one peninsula per day for a slower pace.",
        ],
        "grapes": ["Riesling", "Pinot Grigio", "Chardonnay", "Pinot Noir", "Gewürztraminer", "Ice Wine"],
        "best_time": "Summer and harvest-season fall are busiest and most scenic. Spring is quieter; winter tasting rooms often stay open with shorter hours — confirm before you drive out the peninsula.",
        "sister_html": '<p>If you want a driver for the peninsula, <a href="https://traversecitywinetour.com" target="_blank" rel="noopener">Traverse City wine tours</a> cover Old Mission tasting days. After you are back in town, <a href="https://michiganhappyhour.com/regions/traverse-city" target="_blank" rel="noopener">Traverse City happy hour</a> listings and <a href="https://traverse.news" target="_blank" rel="noopener">Traverse City news</a> can help with dinner and weekend plans.</p>',
        "trail_href": "/wine-trails/old-mission",
        "trail_label": "Old Mission Peninsula Wine Trail",
        "directory_href": "/directory/old-mission",
        "map_href": "/michigan-wineries-map?region=Old%20Mission",
        "town_links": [
            ("Traverse City", "/wineries-near/traverse-city"),
            ("Suttons Bay", "/wineries-near/suttons-bay"),
        ],
        "related_links": [
            ("Old Mission vs. Leelanau", "/the-vine/old-mission-vs-leelanau"),
            ("Leelanau Peninsula hub", "/regions/leelanau"),
            ("Plan your visit", "/plan-your-visit"),
            ("Events", "/events"),
        ],
        "faqs": [
            (
                "What is the Old Mission Peninsula AVA?",
                "It is a Michigan wine appellation (established 1987) on the peninsula north of Traverse City between the arms of Grand Traverse Bay, known for Riesling, ice wine, and cool-climate whites.",
            ),
            (
                "How far is Old Mission from downtown Traverse City?",
                "Most tasting rooms are a short drive north of Traverse City along the peninsula. You can usually visit several stops in one day without leaving the Old Mission loop.",
            ),
            (
                "Should I visit Old Mission or Leelanau first?",
                "Both are excellent. Old Mission is a compact peninsula loop; Leelanau is larger with more stops. Compare them in our Old Mission vs. Leelanau guide, or give each peninsula its own day.",
            ),
        ],
    },
    {
        "slug": "leelanau",
        "region_key": "Leelanau",
        "display_name": "Leelanau Peninsula",
        "short_name": "Leelanau",
        "title": "Leelanau Peninsula Wineries (AVA): Complete Guide & Map | MichiganVineyards.com",
        "h1": "Leelanau Peninsula Wineries",
        "h1_em": "AVA Guide & Map",
        "meta": "Browse every Leelanau Peninsula AVA winery on this site — Suttons Bay, Lake Leelanau, Northport, and more, with map, trail, and Traverse City trip links.",
        "og_title": "Leelanau Peninsula Wineries (AVA): Complete Guide & Map",
        "tag": "Official AVA · Est. 1982 · Northwest Michigan",
        "hero_desc": "Michigan’s second AVA — Lake Michigan, Grand Traverse Bay, and Lake Leelanau shape aromatic whites, sparkling wine, and a full day of tasting rooms.",
        "accent": "#3A6B4A",
        "hero_img": "/images/regions/leelanau-1.webp",
        "where": "Leelanau County west of Traverse City, from Suttons Bay and Lake Leelanau north toward Northport and along the Lake Michigan shore.",
        "intro_paras": [
            "Leelanau Peninsula became an AVA in 1982. A triple-lake influence — Lake Michigan, Grand Traverse Bay, and inland Lake Leelanau — helps create conditions for aromatic whites, sparkling wine, and elegant cool-climate reds.",
            "The region is larger than Old Mission, with clusters around Suttons Bay, Lake Leelanau, Cedar, Northport, and Glen Arbor. Black Star Farms, L. Mawby, and dozens of family estates give you room to build a one- or two-day itinerary.",
            "Base in Traverse City, Suttons Bay, or Glen Arbor. Many visitors pair Leelanau with a separate Old Mission day rather than rushing both peninsulas in one afternoon.",
        ],
        "grapes": ["Riesling", "Pinot Noir", "Pinot Blanc", "Sparkling", "Chardonnay", "Cabernet Franc"],
        "best_time": "June through October for full hours and lake weather; September–October for harvest color. Shoulder seasons are quieter. Check winter hours if you visit off-peak.",
        "sister_html": '<p>For a planned Leelanau tasting day, see <a href="https://traversecitywinetour.com" target="_blank" rel="noopener">Traverse City wine tours</a>. Evening options around the peninsula are listed on <a href="https://michiganhappyhour.com/regions/leelanau" target="_blank" rel="noopener">Leelanau happy hour</a>.</p>',
        "trail_href": "/wine-trails/leelanau",
        "trail_label": "Leelanau Peninsula Wine Trail",
        "directory_href": "/directory/leelanau",
        "map_href": "/michigan-wineries-map?region=Leelanau",
        "town_links": [
            ("Suttons Bay", "/wineries-near/suttons-bay"),
            ("Lake Leelanau", "/wineries-near/lake-leelanau"),
            ("Traverse City", "/wineries-near/traverse-city"),
        ],
        "related_links": [
            ("Old Mission vs. Leelanau", "/the-vine/old-mission-vs-leelanau"),
            ("Old Mission Peninsula hub", "/regions/old-mission"),
            ("Plan your visit", "/plan-your-visit"),
            ("Events", "/events"),
        ],
        "faqs": [
            (
                "What is the Leelanau Peninsula AVA?",
                "Leelanau is a Michigan wine appellation established in 1982 on the peninsula west of Traverse City. It is known for aromatic whites, sparkling wine, and a large concentration of tasting rooms.",
            ),
            (
                "How many wineries are on Leelanau Peninsula?",
                "This hub lists every Leelanau-tagged winery in our directory, grouped by town. It is one of Michigan’s densest wine regions — plan more than a quick afternoon if you want to explore widely.",
            ),
            (
                "Where should I stay for Leelanau tastings?",
                "Traverse City, Suttons Bay, Glen Arbor, and Lake Leelanau are common bases. Cluster stops by town so you are not crossing the whole peninsula between every pour.",
            ),
        ],
    },
    {
        "slug": "tip-of-the-mitt",
        "region_key": "Tip of the Mitt",
        "display_name": "Tip of the Mitt",
        "short_name": "Tip of the Mitt",
        "title": "Tip of the Mitt Wineries (AVA): Complete Guide & Map | MichiganVineyards.com",
        "h1": "Tip of the Mitt Wineries",
        "h1_em": "AVA Guide & Map",
        "meta": "Explore every Tip of the Mitt AVA winery on this site — Petoskey, Harbor Springs, Charlevoix, and nearby towns, with map and Petoskey wine trail links.",
        "og_title": "Tip of the Mitt Wineries (AVA): Complete Guide & Map",
        "tag": "Official AVA · Est. 2016 · Northern Lower Peninsula",
        "hero_desc": "Michigan’s newest AVA near Petoskey and Little Traverse Bay — cold-hardy hybrids, farm tasting rooms, and an Up North vacation pairing.",
        "accent": "#5A7A5A",
        "hero_img": "/images/regions/tip-of-the-mitt-1.webp",
        "where": "The northern tip of Michigan’s Lower Peninsula around Petoskey, Harbor Springs, Charlevoix, Boyne City, and nearby lake towns.",
        "intro_paras": [
            "Tip of the Mitt became an AVA in 2016, making it Michigan’s newest appellation. Cool summers and cold winters favor cold-hardy hybrid grapes such as Marquette, Frontenac, and La Crescent more than classic warm-climate vinifera.",
            "Tasting rooms cluster around Petoskey and Little Traverse Bay, with additional stops in Harbor Springs, Charlevoix, Boyne City, Alanson, and nearby towns. Pair pours with bay views, the Tunnel of Trees, or a downtown Petoskey walk.",
            "The Petoskey Wine Region trail highlights many of these stops; this hub lists every Tip of the Mitt winery in our directory whether or not it is a current trail member.",
        ],
        "grapes": ["Marquette", "Frontenac", "La Crescent", "Riesling", "Pinot Noir"],
        "best_time": "Summer peak season aligns with Up North vacations. Fall color season is beautiful but cooler. Winter hours vary widely — call ahead, especially midweek.",
        "sister_html": '<p>If tastings turn into dinner in Petoskey or Charlevoix, <a href="https://michiganhappyhour.com/regions/charlevoix-petoskey" target="_blank" rel="noopener">Charlevoix and Petoskey happy hour</a> listings cover nearby bars and restaurants.</p>',
        "trail_href": "/wine-trails/petoskey",
        "trail_label": "Petoskey Wine Region trail",
        "directory_href": "/directory/tip-of-the-mitt",
        "map_href": "/michigan-wineries-map?region=Tip%20of%20the%20Mitt",
        "town_links": [
            ("Petoskey", "/wineries-near/petoskey"),
            ("Harbor Springs", "/wineries-near/harbor-springs"),
            ("Charlevoix", "/wineries-near/charlevoix"),
            ("Boyne City", "/wineries-near/boyne-city"),
        ],
        "related_links": [
            ("Plan your visit", "/plan-your-visit"),
            ("Events", "/events"),
            ("All wine trails", "/wine-trails"),
        ],
        "faqs": [
            (
                "What is the Tip of the Mitt AVA?",
                "Tip of the Mitt is Michigan’s newest wine appellation (established 2016) at the northern tip of the Lower Peninsula. It is known for cold-hardy hybrid grapes and tasting rooms around Petoskey and Little Traverse Bay.",
            ),
            (
                "What grapes grow well in Tip of the Mitt?",
                "Cold-hardy hybrids such as Marquette, Frontenac, and La Crescent are common. Some rooms also pour Riesling, fruit wines, maple wine, and cider — check each winery page for what they are known for.",
            ),
            (
                "Is the Petoskey Wine Region the same as Tip of the Mitt?",
                "The Petoskey Wine Region is the organized trail inside this AVA. Trail members are a curated subset; this hub lists all Tip of the Mitt wineries in our directory.",
            ),
        ],
    },
]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def known_str(w: dict) -> str:
    k = w.get("known") or []
    if isinstance(k, list):
        return " · ".join(k[:4])
    return str(k)


def wineries_for(region_key: str) -> list[dict]:
    return sorted(
        [w for w in DATA if w.get("region") == region_key],
        key=lambda w: (w.get("city") or "", w.get("name") or ""),
    )


def town_slug(city: str) -> str:
    return (
        city.lower()
        .replace(".", "")
        .replace("'", "")
        .replace("&", "and")
        .replace(" ", "-")
    )


def winery_tile(w: dict) -> str:
    badge = w.get("badge") or "Winery"
    known = known_str(w)
    hours = w.get("hours") or "Check winery page"
    return f"""      <a class="winery-tile" href="/wineries/{esc(w['slug'])}">
        <div class="wt-meta"><span class="wt-badge">{esc(badge)}</span><span class="wt-city">{esc(w['city'])}</span></div>
        <h3>{esc(w['name'])}</h3>
        <div class="wt-type">{esc(w.get('type') or 'Winery')}</div>
        <div class="wt-known">{esc(known)}</div>
        <div class="wt-hours">{esc(hours)}</div>
        <span class="wt-go">Winery page <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14M12 5l7 7-7 7"/></svg></span>
      </a>"""


def town_sections(wineries: list[dict]) -> str:
    by_town: dict[str, list[dict]] = defaultdict(list)
    for w in wineries:
        by_town[w.get("city") or "Michigan"].append(w)
    parts: list[str] = []
    for city in sorted(by_town.keys()):
        group = by_town[city]
        tiles = "\n".join(winery_tile(w) for w in group)
        near = f"/wineries-near/{town_slug(city)}"
        near_exists = (ROOT / "wineries-near" / f"{town_slug(city)}.html").exists()
        near_link = (
            f' <a class="town-near" href="{esc(near)}">Wineries near {esc(city)}</a>'
            if near_exists
            else ""
        )
        parts.append(
            f"""    <div class="town-block reveal" id="town-{esc(town_slug(city))}">
      <div class="town-heading">
        <h3>{esc(city)}</h3>
        <span class="town-count">{len(group)} tasting room{"s" if len(group) != 1 else ""}</span>{near_link}
      </div>
      <div class="winery-grid">
{tiles}
      </div>
    </div>"""
        )
    return "\n".join(parts)


def faq_html(faqs: list[tuple[str, str]]) -> str:
    items = []
    for q, a in faqs:
        items.append(
            f"""    <details class="faq-item reveal">
      <summary>{esc(q)}</summary>
      <p>{esc(a)}</p>
    </details>"""
        )
    return "\n".join(items)


def faq_jsonld(faqs: list[tuple[str, str]]) -> str:
    entities = []
    for q, a in faqs:
        entities.append(
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
        )
    return json.dumps(
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": entities},
        indent=2,
    )


def other_hubs(current_slug: str) -> str:
    links = []
    for ava in AVAS:
        if ava["slug"] == current_slug:
            continue
        links.append(
            f'    <a href="/regions/{esc(ava["slug"])}">{esc(ava["display_name"])}</a>'
        )
    return "\n".join(links)


def render(ava: dict) -> str:
    wineries = wineries_for(ava["region_key"])
    count = len(wineries)
    url = f"https://michiganvineyards.com/regions/{ava['slug']}"
    accent = ava["accent"]
    towns_html = town_sections(wineries)
    grape_tags = "\n".join(
        f'        <span class="grape-tag">{esc(g)}</span>' for g in ava["grapes"]
    )
    town_chips = '      <a href="/wineries-near">All town guides</a>\n' + "\n".join(
        f'      <a href="{esc(href)}">{esc(label)}</a>' for label, href in ava["town_links"]
    )
    related = "\n".join(
        f'      <a href="{esc(href)}">{esc(label)}</a>'
        for label, href in ava["related_links"]
    )
    faqs = ava["faqs"]
    # Inject live count into the FAQ about listings when present.
    faqs_live = []
    for q, a in faqs:
        if "How many wineries are listed" in q or "How many wineries are on Leelanau" in q:
            a = f"This hub lists {count} wineries from our directory tagged {ava['region_key']}, grouped by town. Counts can change as we add or update tasting rooms."
        faqs_live.append((q, a))

    breadcrumb_ld = {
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
                "name": "Regions",
                "item": "https://michiganvineyards.com/regions",
            },
            {
                "@type": "ListItem",
                "position": 3,
                "name": ava["display_name"],
                "item": url,
            },
        ],
    }
    webpage_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": ava["og_title"],
        "description": ava["meta"],
        "url": url,
        "isPartOf": {"@id": "https://michiganvineyards.com/#website"},
        "about": {
            "@type": "Place",
            "name": f"{ava['display_name']} AVA",
        },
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
<title>{esc(ava['title'])}</title>
<meta content="{esc(ava['meta'])}" name="description"/>
<link rel="canonical" href="{esc(url)}"/>
<link href="https://fonts.googleapis.com" rel="preconnect"/>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500&family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;0,600;1,300;1,400&family=Outfit:wght@300;400;500;600&display=swap" rel="stylesheet"/>
<style>
*,*::before,*::after{{margin:0;padding:0;box-sizing:border-box;}}
:root{{
  --forest:#1B3A2D;--forest-deep:#0F2419;--forest-light:#2A5040;
  --gold:#C9A96E;--gold-light:#D4BC8B;--gold-warm:#B8943F;
  --cream:#F5F0E8;--cream-dark:#EDE6D8;
  --sage:#8FA68F;--sage-light:#B8CCB0;
  --charcoal:#2C2420;--text:#3A3330;--text-light:#7A7068;--white:#FEFCF9;
  --ava:{accent};
}}
html{{scroll-behavior:smooth;font-size:17px;}}
body{{font-family:'Outfit',sans-serif;color:var(--text);background:var(--white);overflow-x:hidden;}}
svg{{flex-shrink:0;}}
[id]{{scroll-margin-top:96px;}}

.top-bar{{background:var(--forest-deep);color:var(--sage-light);font-size:0.72rem;letter-spacing:0.1em;text-transform:uppercase;padding:9px 0;text-align:center;}}
.top-bar a{{color:var(--gold-light);text-decoration:none;}}.top-bar a:hover{{text-decoration:underline;}}

nav{{position:sticky;top:0;z-index:100;background:rgba(254,252,249,0.96);backdrop-filter:blur(12px);border-bottom:1px solid rgba(27,58,45,0.06);transition:box-shadow 0.3s;}}
nav.scrolled{{box-shadow:0 2px 30px rgba(27,58,45,0.08);}}
.nav-inner{{max-width:1340px;margin:0 auto;padding:0 40px;display:flex;align-items:center;justify-content:space-between;height:72px;}}
.logo{{display:flex;align-items:center;gap:12px;text-decoration:none;}}
.logo-icon{{width:36px;height:36px;background:var(--forest);border-radius:50%;display:flex;align-items:center;justify-content:center;}}
.logo-icon::after{{content:'';font-size:17px;}}
.logo-text{{display:flex;flex-direction:column;line-height:1;}}
.logo-main{{font-family:'Playfair Display',serif;font-size:1.35rem;font-weight:600;color:var(--forest);letter-spacing:-0.01em;}}
.logo-sub{{font-family:'Outfit',sans-serif;font-size:0.56rem;letter-spacing:0.28em;text-transform:uppercase;color:var(--gold-warm);margin-top:2px;}}
.nav-links{{display:flex;gap:28px;list-style:none;align-items:center;}}
.nav-links a{{text-decoration:none;font-size:0.78rem;font-weight:500;letter-spacing:0.04em;text-transform:uppercase;color:var(--text);position:relative;padding:4px 0;transition:color 0.3s;}}
.nav-links a::after{{content:'';position:absolute;bottom:-2px;left:0;width:0;height:1.5px;background:var(--gold);transition:width 0.3s;}}
.nav-links a:hover{{color:var(--forest);}}.nav-links a:hover::after{{width:100%;}}
.nav-links a.active{{color:var(--forest);}}.nav-links a.active::after{{width:100%;}}
.nav-cta{{background:var(--forest)!important;color:var(--cream)!important;padding:10px 22px!important;border-radius:4px;font-size:0.74rem!important;letter-spacing:0.06em!important;transition:background 0.3s!important;}}
.nav-cta:hover{{background:var(--forest-light)!important;}}.nav-cta::after{{display:none!important;}}
.nav-toggle{{display:none;background:none;border:none;cursor:pointer;padding:8px;}}

.page-hero{{position:relative;min-height:52vh;display:flex;align-items:flex-end;overflow:hidden;}}
.page-hero-bg{{position:absolute;inset:0;background:url('{esc(ava['hero_img'])}') center/cover no-repeat;background-color:{accent};transform:scale(1.02);animation:heroDrift 18s ease-in-out infinite alternate;}}
.page-hero-bg::before{{content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(15,36,25,0.35) 0%,rgba(15,36,25,0.55) 38%,rgba(15,36,25,0.92) 100%);}}
.page-hero-bg::after{{content:'';position:absolute;inset:0;background:radial-gradient(ellipse 60% 45% at 70% 20%,color-mix(in srgb, var(--ava) 35%, transparent) 0%,transparent 55%);}}
.page-hero-content{{position:relative;z-index:2;max-width:1340px;width:100%;margin:0 auto;padding:90px 40px 56px;}}
.page-hero-brand{{font-family:'Outfit',sans-serif;font-size:0.68rem;letter-spacing:0.28em;text-transform:uppercase;color:var(--gold-light);margin-bottom:14px;opacity:0;animation:fadeUp .7s .1s forwards;}}
.page-hero-tag{{display:inline-flex;align-items:center;gap:12px;font-size:0.66rem;letter-spacing:0.28em;text-transform:uppercase;color:var(--gold);margin-bottom:16px;opacity:0;animation:fadeUp .7s .2s forwards;}}
.page-hero-tag::before,.page-hero-tag::after{{content:'';width:28px;height:1px;background:var(--gold);opacity:.5;}}
.page-hero h1{{font-family:'Playfair Display',serif;font-size:clamp(2.1rem,4.6vw,3.3rem);font-weight:500;line-height:1.1;color:var(--cream);max-width:860px;opacity:0;animation:fadeUp .7s .35s forwards;}}
.page-hero h1 em{{font-style:italic;color:var(--gold-light);}}
.page-hero-desc{{font-family:'Cormorant Garamond',serif;font-size:clamp(1.05rem,1.8vw,1.25rem);line-height:1.65;color:rgba(245,240,232,0.72);margin-top:16px;max-width:600px;opacity:0;animation:fadeUp .7s .5s forwards;}}
.hero-cta{{display:flex;flex-wrap:wrap;gap:12px;margin-top:28px;opacity:0;animation:fadeUp .7s .65s forwards;}}
.btn-primary,.btn-secondary{{display:inline-flex;align-items:center;gap:8px;padding:13px 24px;border-radius:4px;font-family:'Outfit',sans-serif;font-size:0.78rem;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;text-decoration:none;transition:all .25s;}}
.btn-primary{{background:var(--gold);color:var(--forest-deep);}}
.btn-primary:hover{{background:var(--gold-light);transform:translateY(-1px);}}
.btn-secondary{{background:transparent;color:var(--cream);border:1px solid rgba(245,240,232,0.35);}}
.btn-secondary:hover{{border-color:var(--gold);color:var(--gold-light);}}

.breadcrumbs{{max-width:1340px;margin:0 auto;padding:14px 40px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:0.76rem;color:var(--text-light);}}
.breadcrumbs a{{color:var(--text-light);text-decoration:none;transition:color .3s;}}.breadcrumbs a:hover{{color:var(--forest);}}
.breadcrumbs .sep{{opacity:.4;}}.breadcrumbs .current{{color:var(--forest);font-weight:500;}}

.section{{max-width:1340px;margin:0 auto;padding:64px 40px;}}
.section-tag{{font-size:.66rem;font-weight:600;letter-spacing:.18em;text-transform:uppercase;color:var(--gold-warm);margin-bottom:10px;}}
.section-title{{font-family:'Playfair Display',serif;font-size:clamp(1.55rem,2.6vw,2.15rem);font-weight:500;color:var(--forest);line-height:1.2;margin-bottom:10px;}}
.section-subtitle{{font-family:'Cormorant Garamond',serif;font-size:1.12rem;color:var(--text-light);line-height:1.65;max-width:720px;}}
.section-header{{margin-bottom:36px;}}

.story-grid{{display:grid;grid-template-columns:1.2fr 0.8fr;gap:40px;align-items:start;}}
.story-copy p{{font-size:0.98rem;line-height:1.8;color:var(--text);margin-bottom:16px;}}
.story-copy p:last-child{{margin-bottom:0;}}
.story-copy a{{color:var(--forest);font-weight:600;text-decoration:none;border-bottom:1px solid rgba(27,58,45,0.2);}}
.story-copy a:hover{{border-bottom-color:var(--gold);}}
.meta-panel{{background:linear-gradient(160deg,color-mix(in srgb, var(--ava) 10%, transparent) 0%,rgba(27,58,45,0.04) 100%);border:1px solid rgba(27,58,45,0.08);padding:28px;}}
.meta-panel .nest-label{{font-size:0.66rem;letter-spacing:0.16em;text-transform:uppercase;color:var(--ava);font-weight:600;margin-bottom:14px;}}
.meta-list{{list-style:none;display:flex;flex-direction:column;gap:14px;}}
.meta-list li{{display:flex;flex-direction:column;gap:2px;}}
.meta-list .ml{{font-size:0.62rem;font-weight:600;letter-spacing:0.12em;text-transform:uppercase;color:var(--text-light);}}
.meta-list .mv{{font-size:0.9rem;color:var(--text);line-height:1.45;}}
.grape-tags{{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px;}}
.grape-tag{{font-size:0.72rem;letter-spacing:0.04em;padding:6px 12px;border:1px solid rgba(27,58,45,0.12);color:var(--forest);background:rgba(27,58,45,0.03);}}

.plan-strip{{display:flex;flex-wrap:wrap;gap:10px;margin-top:8px;}}
.plan-strip a{{display:inline-flex;align-items:center;padding:10px 16px;border:1px solid rgba(27,58,45,0.12);text-decoration:none;color:var(--forest);font-size:0.82rem;font-weight:500;transition:all .2s;}}
.plan-strip a:hover{{border-color:var(--ava);background:rgba(27,58,45,0.03);}}

.town-block{{margin-bottom:42px;}}
.town-heading{{display:flex;flex-wrap:wrap;align-items:baseline;gap:12px 18px;margin-bottom:16px;padding-bottom:10px;border-bottom:1px solid rgba(27,58,45,0.1);}}
.town-heading h3{{font-family:'Playfair Display',serif;font-size:1.35rem;color:var(--forest);font-weight:600;}}
.town-count{{font-size:0.78rem;color:var(--text-light);}}
.town-near{{font-size:0.78rem;font-weight:600;color:var(--ava);text-decoration:none;}}
.town-near:hover{{text-decoration:underline;}}

.winery-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;}}
.winery-tile{{display:flex;flex-direction:column;gap:8px;padding:22px 22px 20px;text-decoration:none;color:inherit;border-bottom:1px solid rgba(27,58,45,0.1);transition:background .25s,transform .25s,border-color .25s;}}
.winery-tile:hover{{background:rgba(27,58,45,0.03);transform:translateY(-2px);border-bottom-color:var(--gold);}}
.winery-tile .wt-meta{{display:flex;justify-content:space-between;gap:10px;align-items:center;}}
.winery-tile .wt-badge{{font-size:0.62rem;letter-spacing:0.12em;text-transform:uppercase;color:var(--gold-warm);font-weight:600;}}
.winery-tile .wt-city{{font-size:0.72rem;color:var(--text-light);letter-spacing:0.04em;}}
.winery-tile h3{{font-family:'Playfair Display',serif;font-size:1.15rem;font-weight:600;color:var(--forest);line-height:1.25;}}
.winery-tile .wt-type{{font-size:0.82rem;color:var(--text-light);}}
.winery-tile .wt-known{{font-size:0.84rem;color:var(--text);line-height:1.5;margin-top:4px;}}
.winery-tile .wt-hours{{font-size:0.76rem;color:var(--text-light);margin-top:auto;padding-top:10px;}}
.winery-tile .wt-go{{font-size:0.74rem;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;color:var(--forest);display:inline-flex;align-items:center;gap:6px;margin-top:10px;}}
.winery-tile:hover .wt-go{{color:var(--ava);}}

.faq-list{{display:flex;flex-direction:column;gap:12px;max-width:860px;}}
.faq-item{{border:1px solid rgba(27,58,45,0.1);padding:4px 18px;background:var(--white);}}
.faq-item summary{{cursor:pointer;padding:14px 0;font-weight:600;color:var(--forest);list-style:none;}}
.faq-item summary::-webkit-details-marker{{display:none;}}
.faq-item p{{padding:0 0 16px;line-height:1.7;color:var(--text);font-size:0.95rem;}}

.cta-band{{padding:70px 40px;background:linear-gradient(135deg,color-mix(in srgb, var(--ava) 12%, transparent) 0%,rgba(27,58,45,0.08) 100%);}}
.cta-inner{{max-width:900px;margin:0 auto;text-align:center;}}
.cta-inner h2{{font-family:'Playfair Display',serif;font-size:clamp(1.7rem,3vw,2.3rem);color:var(--forest);margin-bottom:12px;}}
.cta-inner p{{font-family:'Cormorant Garamond',serif;font-size:1.15rem;color:var(--text-light);line-height:1.65;margin-bottom:28px;}}
.cta-actions{{display:flex;flex-wrap:wrap;gap:12px;justify-content:center;}}
.cta-actions .btn-primary{{background:var(--forest);color:var(--cream);}}
.cta-actions .btn-primary:hover{{background:var(--forest-light);}}
.cta-actions .btn-secondary{{color:var(--forest);border-color:rgba(27,58,45,0.25);}}
.cta-actions .btn-secondary:hover{{border-color:var(--forest);color:var(--forest);}}

.other-hubs{{max-width:1340px;margin:0 auto;padding:48px 40px 64px;}}
.other-hubs h2{{font-family:'Playfair Display',serif;font-size:1.4rem;color:var(--forest);margin-bottom:18px;}}
.other-grid{{display:flex;flex-wrap:wrap;gap:10px;}}
.other-grid a{{padding:10px 16px;border:1px solid rgba(27,58,45,0.1);text-decoration:none;color:var(--forest);font-size:0.82rem;font-weight:500;transition:all .2s;}}
.other-grid a:hover{{border-color:var(--ava);background:rgba(27,58,45,0.03);}}

footer{{background:var(--charcoal);padding:70px 40px 36px;color:rgba(245,240,232,0.6);}}
.footer-inner{{max-width:1340px;margin:0 auto;}}
.footer-grid{{display:grid;grid-template-columns:1.5fr 1fr 1fr 1fr;gap:50px;margin-bottom:50px;}}
.footer-brand p{{font-size:.92rem;line-height:1.7;margin-top:14px;color:rgba(245,240,232,0.4);}}
.footer-col h4{{font-size:.74rem;letter-spacing:.2em;text-transform:uppercase;color:var(--gold);margin-bottom:18px;}}
.footer-col ul{{list-style:none;}}.footer-col li{{margin-bottom:9px;}}
.footer-col a{{font-size:.92rem;color:rgba(245,240,232,0.4);text-decoration:none;transition:color .3s;}}.footer-col a:hover{{color:var(--gold-light);}}
.footer-bottom{{border-top:1px solid rgba(245,240,232,0.07);padding-top:28px;display:flex;justify-content:space-between;align-items:center;font-size:.76rem;}}
.footer-bottom a{{color:rgba(245,240,232,0.35);text-decoration:none;transition:color .3s;}}.footer-bottom a:hover{{color:var(--gold-light);}}

@keyframes fadeUp{{from{{opacity:0;transform:translateY(18px);}}to{{opacity:1;transform:translateY(0);}}}}
@keyframes heroDrift{{from{{transform:scale(1.02) translateY(0);}}to{{transform:scale(1.06) translateY(-1.5%);}}}}
.reveal{{opacity:0;transform:translateY(22px);transition:opacity .65s ease,transform .65s ease;}}
.reveal.in{{opacity:1;transform:translateY(0);}}

@media(max-width:1024px){{
  .story-grid{{grid-template-columns:1fr;}}
  .winery-grid{{grid-template-columns:repeat(2,1fr);}}
  .footer-grid{{grid-template-columns:1fr 1fr;gap:36px;}}
}}
@media(max-width:768px){{
  .nav-links{{display:none;position:absolute;top:72px;left:0;right:0;background:var(--white);flex-direction:column;padding:20px 40px;gap:14px;border-bottom:1px solid rgba(27,58,45,0.08);box-shadow:0 8px 30px rgba(27,58,45,0.08);}}
  .nav-links.show{{display:flex;}}.nav-toggle{{display:block;}}
  .page-hero{{min-height:70vh;}}
  .page-hero-content{{padding:70px 20px 44px;}}
  .section,.other-hubs{{padding-left:20px;padding-right:20px;}}
  .breadcrumbs{{padding:10px 20px;}}
  .winery-grid{{grid-template-columns:1fr;}}
  .cta-band{{padding:50px 20px;}}
  .footer-grid{{grid-template-columns:1fr;gap:28px;}}
  .footer-bottom{{flex-direction:column;gap:10px;text-align:center;}}
}}
@media(prefers-reduced-motion:reduce){{
  .page-hero-bg{{animation:none;}}
  .page-hero-brand,.page-hero-tag,.page-hero h1,.page-hero-desc,.hero-cta{{opacity:1;animation:none;}}
  .reveal{{opacity:1;transform:none;transition:none;}}
}}
</style>
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="MichiganVineyards.com"/>
<meta property="og:title" content="{esc(ava['og_title'])}"/>
<meta property="og:description" content="{esc(ava['meta'])}"/>
<meta property="og:url" content="{esc(url)}"/>
<meta property="og:image" content="https://michiganvineyards.com{esc(ava['hero_img'])}"/>
<meta property="og:image:width" content="1200"/>
<meta property="og:image:height" content="630"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{esc(ava['og_title'])}"/>
<meta name="twitter:description" content="{esc(ava['meta'])}"/>
<meta name="twitter:image" content="https://michiganvineyards.com{esc(ava['hero_img'])}"/>
<script type="application/ld+json">
{json.dumps(webpage_ld, indent=2)}
</script>
<script type="application/ld+json">
{json.dumps(breadcrumb_ld, indent=2)}
</script>
<script type="application/ld+json">
{faq_jsonld(faqs_live)}
</script>
</head>
<body>

<div class="top-bar">
  Michigan wine regions · <a href="#wineries">{count} wineries in this AVA</a> · <a href="/plan-your-visit">Plan your visit</a>
</div>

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
      <li><a href="/directory">Wineries</a></li>
      <li><a class="active" href="/regions">Regions</a></li>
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
    <div class="page-hero-brand">Michigan Vineyards</div>
    <div class="page-hero-tag">{esc(ava['tag'])}</div>
    <h1>{esc(ava['h1'])}<br/><em>{esc(ava['h1_em'])}</em></h1>
    <p class="page-hero-desc">{esc(ava['hero_desc'])}</p>
    <div class="hero-cta">
      <a class="btn-primary" href="#wineries">Browse {count} wineries</a>
      <a class="btn-secondary" href="{esc(ava['map_href'])}">Open region map</a>
    </div>
  </div>
</section>

<div class="breadcrumbs">
  <a href="/">Home</a><span class="sep">›</span>
  <a href="/regions">Regions</a><span class="sep">›</span>
  <span class="current">{esc(ava['display_name'])}</span>
</div>

<section class="section" id="about">
  <div class="section-header reveal">
    <div class="section-tag">About This AVA</div>
    <h2 class="section-title">Where it is, what grows, when to go</h2>
    <p class="section-subtitle">{esc(ava['where'])}</p>
  </div>
  <div class="story-grid reveal">
    <div class="story-copy">
      {''.join(f'<p>{esc(p)}</p>' for p in ava['intro_paras'])}
      {ava.get('sister_html') or ''}
      <p><strong>Best time to visit:</strong> {esc(ava['best_time'])}</p>
    </div>
    <aside class="meta-panel">
      <div class="nest-label">Region snapshot</div>
      <ul class="meta-list">
        <li><span class="ml">Wineries listed</span><span class="mv">{count} tasting rooms</span></li>
        <li><span class="ml">Signature styles</span><span class="mv">{esc(', '.join(ava['grapes'][:4]))}</span></li>
        <li><span class="ml">Wine trail</span><span class="mv"><a href="{esc(ava['trail_href'])}" style="color:var(--forest);font-weight:600;text-decoration:none;">{esc(ava['trail_label'])}</a></span></li>
        <li><span class="ml">Directory list</span><span class="mv"><a href="{esc(ava['directory_href'])}" style="color:var(--forest);font-weight:600;text-decoration:none;">Open {esc(ava['short_name'])} in directory</a></span></li>
      </ul>
      <div class="grape-tags">
{grape_tags}
      </div>
    </aside>
  </div>
</section>

<section class="section" id="plan" style="padding-top:12px;">
  <div class="section-header reveal">
    <div class="section-tag">Plan The Trip</div>
    <h2 class="section-title">Map, trail, and nearby towns</h2>
    <p class="section-subtitle">Jump to a focused map view, the matching wine trail, town guides, or trip logistics.</p>
  </div>
  <div class="plan-strip reveal">
    <a href="{esc(ava['map_href'])}">Region map</a>
    <a href="{esc(ava['trail_href'])}">{esc(ava['trail_label'])}</a>
    <a href="{esc(ava['directory_href'])}">Directory list</a>
    <a href="/plan-your-visit">Plan your visit</a>
    <a href="/events">Events</a>
{town_chips}
{related}
  </div>
</section>

<section class="section" id="wineries" style="padding-top:12px;">
  <div class="section-header reveal">
    <div class="section-tag">Tasting Rooms</div>
    <h2 class="section-title">All {esc(ava['display_name'])} wineries by town</h2>
    <p class="section-subtitle">{count} tasting rooms from our directory, grouped by town. Each link goes to the winery page with hours and details.</p>
  </div>
{towns_html}
  <div class="plan-strip reveal" style="margin-top:8px;">
    <a href="{esc(ava['directory_href'])}">See this region in the directory</a>
    <a href="{esc(ava['map_href'])}">See these pins on the map</a>
  </div>
</section>

<section class="section" id="faq" style="padding-top:12px;">
  <div class="section-header reveal">
    <div class="section-tag">FAQ</div>
    <h2 class="section-title">Common questions</h2>
  </div>
  <div class="faq-list">
{faq_html(faqs_live)}
  </div>
</section>

<section class="cta-band">
  <div class="cta-inner reveal">
    <h2>Ready to build the itinerary?</h2>
    <p>Open the map for this AVA, follow the wine trail, or sketch a full day on Plan Your Visit.</p>
    <div class="cta-actions">
      <a class="btn-primary" href="{esc(ava['map_href'])}">Open region map</a>
      <a class="btn-secondary" href="{esc(ava['trail_href'])}">{esc(ava['trail_label'])}</a>
      <a class="btn-secondary" href="/plan-your-visit">Plan your visit</a>
    </div>
  </div>
</section>

<section class="other-hubs">
  <h2 class="reveal">More Michigan AVA hubs</h2>
  <div class="other-grid reveal">
{other_hubs(ava['slug'])}
    <a href="/regions">All regions overview</a>
  </div>
</section>

<footer>
  <div class="footer-inner">
    <div class="footer-grid">
      <div class="footer-brand">
        <div style="display:flex;flex-direction:column;">
          <span class="logo-main" style="font-family:'Playfair Display',serif;font-weight:600;color:var(--cream);">Michigan Vineyards</span>
          <span class="logo-sub" style="font-size:0.58rem;letter-spacing:0.28em;text-transform:uppercase;margin-top:2px;color:var(--gold);">Wine Country Guide</span>
        </div>
        <p>Your complete guide to Michigan wine country — wineries, regions, wine trails, and trip planning across the state.</p>
      </div>
      <div class="footer-col">
        <h4>AVA Hubs</h4>
        <ul>
          <li><a href="/regions/old-mission">Old Mission Peninsula</a></li>
          <li><a href="/regions/leelanau">Leelanau Peninsula</a></li>
          <li><a href="/regions/lake-michigan-shore">Lake Michigan Shore</a></li>
          <li><a href="/regions/fennville">Fennville</a></li>
          <li><a href="/regions/tip-of-the-mitt">Tip of the Mitt</a></li>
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

<script>
const nav=document.getElementById('mainNav');
window.addEventListener('scroll',()=>{{nav.classList.toggle('scrolled',window.scrollY>10);}});
const obs=new IntersectionObserver(entries=>{{
  entries.forEach(e=>{{if(e.isIntersecting){{e.target.classList.add('in');obs.unobserve(e.target);}}}});
}},{{threshold:0.12}});
document.querySelectorAll('.reveal').forEach(el=>obs.observe(el));
</script>
</body>
</html>
"""


def update_sitemap(slugs: list[str]) -> None:
    path = ROOT / "sitemap.xml"
    text = path.read_text()
    changed = False
    for slug in slugs:
        loc = f"https://michiganvineyards.com/regions/{slug}"
        if loc in text:
            continue
        entry = (
            f"  <url>\n"
            f"    <loc>{loc}</loc>\n"
            f"    <lastmod>{TODAY}</lastmod>\n"
            f"    <changefreq>weekly</changefreq>\n"
            f"    <priority>0.9</priority>\n"
            f"  </url>\n"
        )
        # Insert after the /regions overview entry when present.
        anchor = "https://michiganvineyards.com/regions</loc>"
        idx = text.find(anchor)
        if idx != -1:
            # Find end of that <url> block
            end = text.find("</url>", idx)
            if end != -1:
                insert_at = end + len("</url>\n")
                text = text[:insert_at] + entry + text[insert_at:]
                changed = True
                continue
        text = text.replace("</urlset>", entry + "</urlset>")
        changed = True
    # Bump /regions lastmod
    text = re.sub(
        r"(<loc>https://michiganvineyards.com/regions</loc>\s*<lastmod>)[^<]+",
        rf"\g<1>{TODAY}",
        text,
        count=1,
    )
    if changed:
        path.write_text(text)
        print(f"Updated {path.relative_to(ROOT)}")
    else:
        # still write lastmod bump
        path.write_text(text)
        print(f"Refreshed /regions lastmod in {path.relative_to(ROOT)}")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    counts = []
    for ava in AVAS:
        wineries = wineries_for(ava["region_key"])
        path = OUT / f"{ava['slug']}.html"
        path.write_text(render(ava))
        print(f"Wrote {path.relative_to(ROOT)} ({len(wineries)} wineries)")
        counts.append((ava["slug"], len(wineries)))
    update_sitemap([a["slug"] for a in AVAS])
    print("Counts:", ", ".join(f"{s}={n}" for s, n in counts))


if __name__ == "__main__":
    main()
