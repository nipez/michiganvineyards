# Michigan Vineyards

Michigan wine country guide — wineries, regions, wine trails, and trip-planning pages across the state.

This is a **static site**, recovered from the live Cloudflare Pages direct-upload deployment (`michiganvineyards`, production domain [michiganvineyards.com](https://michiganvineyards.com)). It was not previously on Git, so the published files are the source of truth.

## Run locally

```bash
npx serve .
```

Then open the URL `serve` prints (usually http://localhost:3000).

## Layout

- `index.html` — homepage
- `directory.html` — filterable winery directory (grid / list / **map** via `?view=map`)
- `directory/<region-slug>.html` — static regional directory lists (e.g. `/directory/leelanau`). Regenerate with `python3 scripts/generate-directory-region-pages.py`
- `regions.html`, `wine-trails.html`, `wine-tours.html`, `plan-your-visit.html` — planning pages
- `the-vine.html` — editorial / blog template
- `events.html`, `about.html`, `advertise.html`, `contact.html`
- `winery-detail.html` — winery detail template
- `wineries/` — 163 individual winery pages
- `winery-detail-images/` — 8 placeholder photos
- `wineries_data.json` — winery dataset (name, region, type, hours, city, lat/lng; optional `photo` / `photo_credit`)
- `scripts/wineries-data.js` — same dataset for the directory & map (optional `photo` / `photo_credit`)
- `images/regions/` — scenic WebP region photos for directory cards; credits in `images/credits.json`
- `city_coords.json` — city-level coordinate lookup used for the directory map
- `scripts/geocode-wineries.py` — regenerate lat/lng from city coords
- `sitemap.xml`, `sitemap.html`, `robots.txt`

## Design system

- **Primary:** Forest Green `#1B3A2D`
- **Accent:** Gold `#C9A96E`
- **Background:** Cream `#F5F0E8`
- **Fonts:** Playfair Display (headings), Cormorant Garamond (editorial), Outfit (body)

## Cloudflare Pages

- **Project name:** `michiganvineyards`
- **Production domain:** https://michiganvineyards.com
- **Pages.dev:** https://michiganvineyards.pages.dev

Direct Upload originally (not Git-connected). Re-deploy from this repo after connecting the project to GitHub if you want Git-based deploys.

Pages Functions under `functions/` handle SEO helpers plus form submit (`POST /api/submit`) and the password-protected submissions admin (`GET /admin`).

`wrangler.toml` is for **local Wrangler / D1 migrations only**. It deliberately omits `pages_build_output_dir` so Git-connected Pages keeps using the dashboard build settings (no build command, static files at the project root). That way PR previews and production keep deploying even before D1 or Resend secrets exist. Until those are configured, `/api/submit` returns a friendly error (no fake success).

### Forms (D1 + Resend)

Visitor forms (contact, advertise, newsletter, winery claim) POST to `/api/submit`. When `DB`, `RESEND_API_KEY`, and `ALERT_FROM` are set: store in D1 first, then send a Resend alert. If the email send fails after a successful store, the visitor still sees success and the error is logged. If any of those are missing, the endpoint returns an error and the form shows a plain friendly message.

**1. Create the D1 database and apply the migration**

```bash
npx wrangler d1 create michiganvineyards-forms
# Note the database_id from the output (do not commit a fake UUID into
# pages_build_output_dir production config).

npx wrangler d1 migrations apply michiganvineyards-forms --remote
# Local preview:
npx wrangler d1 migrations apply michiganvineyards-forms --local
```

**2. Bind D1 on the Pages project (dashboard)**

**Workers & Pages → michiganvineyards → Settings → Functions → D1 database bindings**

- Binding name: `DB`
- Database: `michiganvineyards-forms`
- Apply to Production and Preview as needed

**3. Set secrets and vars (dashboard)**

| Name | Kind | Purpose |
|------|------|---------|
| `RESEND_API_KEY` | secret | Resend API key |
| `ADMIN_PASSWORD` | secret | Password for HTTP Basic auth on `/admin` (any username) |
| `ALERT_TO` | var | Alert recipient (defaults to `nickperez@gmail.com` if unset) |
| `ALERT_FROM` | var | **Required.** From address on a **verified Resend domain** (never hardcode an unverified `@michiganvineyards.com` address). Example once verified: `Michigan Vineyards <onboarding@resend.dev>` for testing, or your own verified domain sender. |

```bash
npx wrangler pages secret put RESEND_API_KEY --project-name michiganvineyards
npx wrangler pages secret put ADMIN_PASSWORD --project-name michiganvineyards
```

Set `ALERT_TO` and `ALERT_FROM` under **Settings → Environment variables** for Production and Preview. Leave `ALERT_FROM` out of `wrangler.toml`.

**4. Local Functions preview**

```bash
npx wrangler d1 migrations apply michiganvineyards-forms --local
npx wrangler pages dev . --d1=DB=local-michiganvineyards-forms
```

Open `/admin` and use Basic auth with the password you set. Admin responses send `Cache-Control: no-store`, are marked `noindex`, and are excluded from `robots.txt` / `sitemap.xml`.

### Optional: forward hello@ to your inbox

The site no longer uses `mailto:hello@…` for claims (that address bounces without an MX record). To receive mail at `hello@michiganvineyards.com` later:

1. In Cloudflare DNS for `michiganvineyards.com`, add MX records for **Email Routing** (or your mail provider).
2. Cloudflare Dashboard → **Email → Email Routing** → enable routing → create address `hello@michiganvineyards.com` → destination `nickperez@gmail.com`.
3. Confirm the Gmail destination address when Cloudflare sends the verification email.

Do **not** point Resend’s sending domain MX at Email Routing in a way that breaks Resend; use Resend’s documented DNS (SPF/DKIM) for the send domain, and Email Routing only for inbound addresses you want to receive.

## IndexNow

Search engines that support [IndexNow](https://www.indexnow.org/) are notified when production URLs change.

- **Key file:** `https://michiganvineyards.com/ee38f26de2dac64dc49bd33f071ce337.txt` (plain text; body is the key). Served from the site root; `_routes.json` does not route it through Pages Functions.
- **Submit script:** `node scripts/indexnow-submit.mjs` — reads `sitemap.xml`, diffs against a previous sitemap (`INDEXNOW_PREVIOUS_SITEMAP` or `HEAD^:sitemap.xml`) and/or changed HTML paths (including new `/the-vine/*` articles), and POSTs up to 10,000 URLs per request to `https://api.indexnow.org/indexnow`. IndexNow HTTP errors are logged and do not fail the process.
- **Automatic:** `.github/workflows/indexnow.yml` runs on every push to `main` (and via **Actions → IndexNow submit → Run workflow**). It waits until production serves this commit’s `sitemap.xml` plus the key file, then submits. No GitHub secrets are required for IndexNow itself.
- **Manual examples:**

```bash
# Auto-detect changed/new URLs (falls back to the full sitemap)
node scripts/indexnow-submit.mjs

# Explicit paths or absolute URLs
node scripts/indexnow-submit.mjs /the-vine/michigan-wineries-in-winter /directory

# Force the full sitemap
node scripts/indexnow-submit.mjs --all
```
