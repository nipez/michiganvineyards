#!/usr/bin/env python3
"""Upgrade winery profile <title> / meta description / OG / Twitter tags for CTR.

Uses only fields present in wineries_data.json (name, city, region, type,
known, hours). Never invents hours, prices, or amenities.

Idempotent. Run from repo root:
  python3 scripts/update-winery-seo-meta.py
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "wineries_data.json"
WINERIES_DIR = ROOT / "wineries"
DETAIL = ROOT / "winery-detail.html"

REGION_PHRASE = {
    "Old Mission": "Old Mission Peninsula",
    "Leelanau": "the Leelanau Peninsula",
    "Lake Michigan Shore": "Lake Michigan Shore",
    "Fennville": "the Fennville AVA",
    "Tip of the Mitt": "Tip of the Mitt",
    "Southeast Michigan": "Southeast Michigan",
    "West Michigan": "West Michigan",
    "Central Michigan": "Central Michigan",
    "Northeast Michigan": "Northeast Michigan",
    "Upper Peninsula": "Michigan's Upper Peninsula",
}

REGION_SHORT = {
    "Old Mission": "Old Mission",
    "Leelanau": "Leelanau",
    "Lake Michigan Shore": "Lake MI Shore",
    "Fennville": "Fennville",
    "Tip of the Mitt": "Tip of the Mitt",
    "Southeast Michigan": "Southeast MI",
    "West Michigan": "West Michigan",
    "Central Michigan": "Central MI",
    "Northeast Michigan": "Northeast MI",
    "Upper Peninsula": "U.P.",
}

VAGUE_HOURS = re.compile(
    r"^(seasonal( hours)?|by appointment|call for hours|varies|n/a|—|-)?$",
    re.I,
)

TITLE_RE = re.compile(r"<title>[^<]*</title>", re.I)
META_DESC_RE = re.compile(
    r'<meta content="[^"]*" name="description"/>',
    re.I,
)
OG_TITLE_RE = re.compile(
    r'<meta property="og:title" content="[^"]*"/>',
    re.I,
)
OG_DESC_RE = re.compile(
    r'<meta property="og:description" content="[^"]*"/>',
    re.I,
)
TW_TITLE_RE = re.compile(
    r'<meta name="twitter:title" content="[^"]*"/>',
    re.I,
)
TW_DESC_RE = re.compile(
    r'<meta name="twitter:description" content="[^"]*"/>',
    re.I,
)


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def join_known(known: list[str], limit: int = 2, amp: bool = False) -> str:
    items = [k.strip() for k in known if k and str(k).strip()][:limit]
    if not items:
        return ""
    joiner = " & " if amp else ", "
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]}{joiner}{items[1]}"
    return f"{', '.join(items[:-1])}{joiner}{items[-1]}"


def pick_title(candidates: list[str], city: str, styles: str, region_s: str,
               lo: int = 45, hi: int = 62) -> str:
    """Prefer city + wine styles when they fit; then longest useful title under hi."""

    def score(c: str) -> tuple[int, int]:
        points = 0
        if city and city in c:
            points += 100
        if styles and styles in c:
            points += 50
        elif styles and any(part and part in c for part in styles.split(" & ")):
            points += 35
        if region_s and region_s in c:
            points += 20
        return (points, len(c))

    in_range = [c for c in candidates if lo <= len(c) <= hi]
    if in_range:
        return max(in_range, key=score)
    under = [c for c in candidates if len(c) <= hi]
    if under:
        return max(under, key=score)
    return min(candidates, key=len)


def build_title(w: dict) -> str:
    name = w["name"].strip()
    city = (w.get("city") or "").strip()
    region = (w.get("region") or "").strip()
    region_s = REGION_SHORT.get(region, region)
    known = w.get("known") or []
    styles = join_known(known, limit=2, amp=True)
    style_one = join_known(known, limit=1, amp=True)
    wtype = (w.get("type") or "").strip()

    # Concrete visitor details first; generic tasting-room wording last.
    candidates: list[str] = []
    if city and styles:
        candidates.append(f"{name} in {city} — {styles}")
        candidates.append(f"{name} — {city} | {styles}")
    if city and style_one and style_one != styles:
        candidates.append(f"{name} in {city} — {style_one}")
    if city and region_s:
        candidates.append(f"{name} in {city} — {region_s}")
        candidates.append(f"{name} — {city}, {region_s}")
    if region_s and styles:
        candidates.append(f"{name} — {region_s} | {styles}")
    if city and wtype and "tasting" in wtype.lower():
        candidates.append(f"{name} — {city} Tasting Room")
    if city:
        candidates.append(f"{name} — {city}, MI")
    if region_s:
        candidates.append(f"{name} — {region_s}")
    candidates.append(name)

    # Deduplicate while preserving order
    seen: set[str] = set()
    uniq: list[str] = []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            uniq.append(c)
    return pick_title(uniq, city=city, styles=styles, region_s=region_s)


def trim_desc(text: str, hi: int = 158) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= hi:
        return text
    cut = text[: hi - 1].rsplit(" ", 1)[0].rstrip(".,;:")
    # Avoid dangling "Known for." after a mid-sentence cut.
    cut = re.sub(r"\bKnown for$", "", cut).rstrip(".,;: ")
    return cut + "."


def build_description(w: dict) -> str:
    name = w["name"].strip()
    city = (w.get("city") or "").strip()
    region = (w.get("region") or "").strip()
    region_phrase = REGION_PHRASE.get(region, region)
    wtype = (w.get("type") or "").strip()
    known = w.get("known") or []
    styles = join_known(known, limit=3, amp=False)
    hours = (w.get("hours") or "").strip()

    # Build candidates from most concrete → leaner so trim never orphans "Known for".
    lead = (
        f"Visit {name} in {city}, {region_phrase}."
        if city and region_phrase
        else (
            f"Visit {name} in {city}, Michigan."
            if city
            else (
                f"Visit {name} in {region_phrase}."
                if region_phrase
                else f"Visit {name} in Michigan wine country."
            )
        )
    )

    hours_bit = ""
    if hours and not VAGUE_HOURS.match(hours):
        hours_bit = f" Tasting room hours: {hours}."
    elif hours:
        # Keep the repo wording; shorten the wrapper so SERP length still fits.
        hours_bit = f" {hours[0].upper()}{hours[1:].lower()} — confirm before you go."

    type_bit = f" {wtype}." if wtype else ""
    known_bit = f" Known for {styles}." if styles else ""
    cta = " See hours, directions, and visit details."

    candidates = [
        f"{lead}{type_bit}{hours_bit}{known_bit}",
        f"{lead}{hours_bit}{known_bit}",
        f"{lead}{type_bit}{known_bit}",
        f"{lead}{known_bit}{cta}",
        f"{lead}{type_bit}{hours_bit}{cta}",
        f"{lead}{hours_bit}{cta}",
        f"{lead}{cta}",
    ]
    # Prefer longest description that already fits the SERP range.
    for text in candidates:
        text = re.sub(r"\s+", " ", text).strip()
        if 135 <= len(text) <= 158:
            return text
    for text in candidates:
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) <= 158:
            if len(text) < 135 and not text.endswith(cta.strip()):
                text = f"{text}{cta}".strip()
            if len(text) <= 158:
                return text if len(text) >= 120 else trim_desc(f"{text}{cta}", hi=158)
    return trim_desc(candidates[0], hi=158)


def patch_html(text: str, title: str, desc: str) -> str:
    title_esc = esc(title)
    desc_esc = esc(desc)
    # og/twitter titles: keep without forcing site suffix; match page title.
    og_title = title_esc

    def sub_one(pattern: re.Pattern[str], replacement: str, src: str) -> str:
        if not pattern.search(src):
            raise ValueError(f"missing pattern: {pattern.pattern[:48]}")
        return pattern.sub(replacement, src, count=1)

    text = sub_one(TITLE_RE, f"<title>{title_esc}</title>", text)
    text = sub_one(
        META_DESC_RE,
        f'<meta content="{desc_esc}" name="description"/>',
        text,
    )
    text = sub_one(
        OG_TITLE_RE,
        f'<meta property="og:title" content="{og_title}"/>',
        text,
    )
    text = sub_one(
        OG_DESC_RE,
        f'<meta property="og:description" content="{desc_esc}"/>',
        text,
    )
    text = sub_one(
        TW_TITLE_RE,
        f'<meta name="twitter:title" content="{og_title}"/>',
        text,
    )
    text = sub_one(
        TW_DESC_RE,
        f'<meta name="twitter:description" content="{desc_esc}"/>',
        text,
    )
    return text


def update_winery_detail_js(text: str) -> str:
    """Keep winery-detail.html SEO template aligned with static pages."""
    old_title = (
        "document.title = w.name + ' in ' + w.city + "
        "' — Tasting Hours & Visit Info | MichiganVineyards.com';"
    )
    new_title = """const regionShort = ({
      'Old Mission':'Old Mission','Leelanau':'Leelanau','Lake Michigan Shore':'Lake MI Shore',
      'Fennville':'Fennville','Tip of the Mitt':'Tip of the Mitt','Southeast Michigan':'Southeast MI',
      'West Michigan':'West Michigan','Central Michigan':'Central MI','Northeast Michigan':'Northeast MI',
      'Upper Peninsula':'U.P.'
    })[w.region] || w.region || '';
    const knownBit = (w.known && w.known.length)
      ? (' — ' + w.known.slice(0, 2).join(' & '))
      : (regionShort ? (' — ' + regionShort) : '');
    let seoTitle = w.name + (w.city ? (' in ' + w.city) : '') + knownBit;
    if (seoTitle.length > 62) {
      seoTitle = w.name + (w.city ? (' — ' + w.city) : '') + (regionShort ? (', ' + regionShort) : '');
    }
    if (seoTitle.length > 62) seoTitle = w.name + (w.city ? (' — ' + w.city + ', MI') : '');
    document.title = seoTitle;"""

    if old_title in text:
        text = text.replace(old_title, new_title, 1)

    old_desc_block = """    const hoursBit = w.hours
      ? ((/^(seasonal|by appointment)/i.test(String(w.hours).trim())
          ? (' Hours listed as ' + String(w.hours).toLowerCase() + ' — confirm before you go.')
          : (' Tasting room hours: ' + w.hours + '.')))
      : '';
    const seoDesc = 'Visit ' + w.name + ' in ' + w.city + ', Michigan.' +
      (w.type ? (' ' + w.type + '.') : '') +
      hoursBit +
      (w.known && w.known.length ? ' Known for ' + w.known.slice(0, 3).join(', ') + '.' : '');"""

    new_desc_block = """    const regionPhrase = ({
      'Old Mission':'Old Mission Peninsula','Leelanau':'the Leelanau Peninsula',
      'Lake Michigan Shore':'Lake Michigan Shore','Fennville':'the Fennville AVA',
      'Tip of the Mitt':'Tip of the Mitt','Southeast Michigan':'Southeast Michigan',
      'West Michigan':'West Michigan','Central Michigan':'Central Michigan',
      'Northeast Michigan':'Northeast Michigan','Upper Peninsula':"Michigan's Upper Peninsula"
    })[w.region] || w.region || 'Michigan wine country';
    const hoursRaw = String(w.hours || '').trim();
    const hoursVague = /^(seasonal( hours)?|by appointment|call for hours|varies|n\\/a|—|-)?$/i.test(hoursRaw);
    let hoursBit = '';
    if (hoursRaw && !hoursVague) hoursBit = ' Tasting room hours: ' + hoursRaw + '.';
    else if (hoursRaw) hoursBit = ' Hours listed as ' + hoursRaw.toLowerCase() + ' — confirm before you go.';
    let seoDesc = 'Visit ' + w.name +
      (w.city ? (' in ' + w.city + ', ' + regionPhrase + '.') : (' in ' + regionPhrase + '.')) +
      (w.type ? (' ' + w.type + '.') : '') +
      hoursBit +
      (w.known && w.known.length ? (' Known for ' + w.known.slice(0, 3).join(', ') + '.') : '');
    if (seoDesc.length < 135) seoDesc += ' See hours, directions, and visit details.';
    if (seoDesc.length > 158) {
      seoDesc = seoDesc.slice(0, 157).replace(/\\s+\\S*$/, '') + '.';
    }"""

    if old_desc_block in text:
        text = text.replace(old_desc_block, new_desc_block, 1)

    return text


def main() -> None:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    by_slug = {w["slug"]: w for w in data if w.get("slug")}

    updated = 0
    missing = []
    titles: list[str] = []
    descs: list[str] = []

    for path in sorted(WINERIES_DIR.glob("*.html")):
        slug = path.stem
        w = by_slug.get(slug)
        if not w:
            missing.append(slug)
            continue
        title = build_title(w)
        desc = build_description(w)
        titles.append(title)
        descs.append(desc)
        original = path.read_text(encoding="utf-8")
        patched = patch_html(original, title, desc)
        if patched != original:
            path.write_text(patched, encoding="utf-8")
            updated += 1

    if DETAIL.exists():
        detail_text = DETAIL.read_text(encoding="utf-8")
        new_detail = update_winery_detail_js(detail_text)
        if new_detail != detail_text:
            DETAIL.write_text(new_detail, encoding="utf-8")
            print("Updated winery-detail.html SEO template")

    dup_titles = len(titles) - len(set(titles))
    dup_descs = len(descs) - len(set(descs))
    print(f"Updated {updated} winery pages")
    print(f"Title length avg={sum(map(len, titles))/max(len(titles),1):.1f} "
          f"min={min(map(len, titles), default=0)} max={max(map(len, titles), default=0)}")
    print(f"Desc length avg={sum(map(len, descs))/max(len(descs),1):.1f} "
          f"min={min(map(len, descs), default=0)} max={max(map(len, descs), default=0)}")
    print(f"Duplicate titles: {dup_titles}; duplicate descriptions: {dup_descs}")
    if missing:
        print("Missing data for:", ", ".join(missing))


if __name__ == "__main__":
    main()
