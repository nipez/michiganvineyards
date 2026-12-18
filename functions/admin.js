import { html, json, timingSafeEqual, FORM_TYPES } from './_lib/forms.js';

function unauthorized() {
  return html(
    `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><title>Admin</title></head><body><p>Authentication required.</p></body></html>`,
    401,
    { 'WWW-Authenticate': 'Basic realm="Michigan Vineyards Admin"' }
  );
}

function checkAuth(request, env) {
  const expected = env.ADMIN_PASSWORD;
  if (!expected) {
    console.error('[admin] ADMIN_PASSWORD is not set');
    return false;
  }
  const header = request.headers.get('Authorization') || '';
  if (!header.startsWith('Basic ')) return false;
  let decoded;
  try {
    decoded = atob(header.slice(6));
  } catch {
    return false;
  }
  const colon = decoded.indexOf(':');
  if (colon < 0) return false;
  const password = decoded.slice(colon + 1);
  return timingSafeEqual(password, expected);
}

function escapeHtml(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function renderPage({ rows, typeFilter, error }) {
  const options = ['', ...FORM_TYPES].map((t) => {
    const label = t || 'All types';
    const selected = typeFilter === t ? ' selected' : '';
    return `<option value="${escapeHtml(t)}"${selected}>${escapeHtml(label)}</option>`;
  }).join('');

  const tableRows = (rows || [])
    .map((r) => {
      let fields = {};
      try {
        fields = JSON.parse(r.fields || '{}');
      } catch {
        fields = { raw: r.fields };
      }
      const fieldHtml = Object.entries(fields)
        .map(([k, v]) => `<div><strong>${escapeHtml(k)}:</strong> ${escapeHtml(v)}</div>`)
        .join('');
      return `<tr>
        <td>${escapeHtml(r.created_at)}</td>
        <td><span class="type">${escapeHtml(r.type)}</span></td>
        <td>${escapeHtml(r.email || '')}</td>
        <td class="page">${escapeHtml(r.page || '')}</td>
        <td class="fields">${fieldHtml}</td>
      </tr>`;
    })
    .join('');

  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Form submissions · Admin</title>
<style>
  :root { --ink:#1b3a2d; --muted:#7a7068; --line:rgba(27,58,45,.12); --bg:#f7f4ef; --gold:#c4a35a; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:Georgia, "Times New Roman", serif; background:var(--bg); color:var(--ink); }
  header { padding:28px 24px 12px; max-width:1100px; margin:0 auto; }
  h1 { font-size:1.6rem; margin:0 0 6px; font-weight:600; }
  p.sub { margin:0; color:var(--muted); font-family:system-ui,sans-serif; font-size:.9rem; }
  form.filter { max-width:1100px; margin:16px auto; padding:0 24px; font-family:system-ui,sans-serif; display:flex; gap:12px; align-items:center; }
  select { padding:8px 12px; border:1px solid var(--line); border-radius:6px; background:#fff; }
  button { padding:8px 14px; border:none; border-radius:6px; background:var(--ink); color:#fff; cursor:pointer; }
  .wrap { max-width:1100px; margin:0 auto 40px; padding:0 24px; overflow-x:auto; }
  table { width:100%; border-collapse:collapse; background:#fff; border:1px solid var(--line); border-radius:8px; overflow:hidden; font-family:system-ui,sans-serif; font-size:.85rem; }
  th, td { text-align:left; padding:12px 14px; border-bottom:1px solid var(--line); vertical-align:top; }
  th { background:#efeae2; font-size:.72rem; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
  .type { display:inline-block; padding:2px 8px; border-radius:4px; background:#efeae2; font-size:.75rem; }
  .page { max-width:180px; word-break:break-all; color:var(--muted); font-size:.78rem; }
  .fields div { margin-bottom:4px; }
  .empty, .error { max-width:1100px; margin:24px auto; padding:0 24px; font-family:system-ui,sans-serif; color:var(--muted); }
  .error { color:#8b2e2e; }
</style>
</head>
<body>
<header>
  <h1>Form submissions</h1>
  <p class="sub">Newest first. Not indexed. Do not share this URL.</p>
</header>
<form class="filter" method="get" action="/admin">
  <label for="type">Type</label>
  <select id="type" name="type">${options}</select>
  <button type="submit">Filter</button>
</form>
${error ? `<p class="error">${escapeHtml(error)}</p>` : ''}
${!(rows && rows.length) && !error ? `<p class="empty">No submissions yet.</p>` : ''}
${rows && rows.length ? `<div class="wrap"><table>
  <thead><tr><th>When</th><th>Type</th><th>Email</th><th>Page</th><th>Fields</th></tr></thead>
  <tbody>${tableRows}</tbody>
</table></div>` : ''}
</body>
</html>`;
}

export async function onRequestGet(context) {
  const { request, env } = context;

  if (!checkAuth(request, env)) return unauthorized();

  const url = new URL(request.url);
  const typeFilter = (url.searchParams.get('type') || '').toLowerCase();
  const validType = FORM_TYPES.has(typeFilter) ? typeFilter : '';

  if (!env.DB) {
    return html(renderPage({ rows: [], typeFilter: validType, error: 'Database binding missing.' }), 500);
  }

  try {
    let result;
    if (validType) {
      result = await env.DB.prepare(
        `SELECT id, type, fields, email, page, created_at, ip_hash
         FROM submissions WHERE type = ? ORDER BY created_at DESC LIMIT 500`
      )
        .bind(validType)
        .all();
    } else {
      result = await env.DB.prepare(
        `SELECT id, type, fields, email, page, created_at, ip_hash
         FROM submissions ORDER BY created_at DESC LIMIT 500`
      ).all();
    }
    return html(renderPage({ rows: result.results || [], typeFilter: validType, error: null }));
  } catch (e) {
    console.error('[admin] query failed', e);
    return html(renderPage({ rows: [], typeFilter: validType, error: 'Could not load submissions.' }), 500);
  }
}

export async function onRequest(context) {
  const { request } = context;
  if (request.method === 'GET' || request.method === 'HEAD') {
    if (request.method === 'HEAD') {
      const res = await onRequestGet(context);
      return new Response(null, { status: res.status, headers: res.headers });
    }
    return onRequestGet(context);
  }
  return json({ ok: false, error: 'Method not allowed.' }, 405);
}
