/** Shared helpers for form submit + admin Pages Functions. */

export const FORM_TYPES = new Set(['contact', 'advertise', 'newsletter', 'claim']);

export const FIELD_LIMITS = {
  name: 120,
  email: 254,
  phone: 40,
  subject: 200,
  message: 4000,
  company: 200,
  website: 300,
  budget: 120,
  winery: 200,
  role: 80,
  page: 500,
  // honeypot
  company_url: 200,
};

export function json(data, status = 200, headers = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      ...headers,
    },
  });
}

export function html(body, status = 200, headers = {}) {
  return new Response(body, {
    status,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store',
      ...headers,
    },
  });
}

export function truncate(value, max) {
  if (value == null) return '';
  const s = String(value).trim();
  return s.length > max ? s.slice(0, max) : s;
}

export function isValidEmail(email) {
  if (!email || email.length > FIELD_LIMITS.email) return false;
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

/** SHA-256 hex of IP + day salt (privacy-preserving rate / audit key). */
export async function hashIp(ip, saltDay) {
  const data = new TextEncoder().encode(`${ip || 'unknown'}|${saltDay}`);
  const digest = await crypto.subtle.digest('SHA-256', data);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

export function clientIp(request) {
  return (
    request.headers.get('cf-connecting-ip') ||
    request.headers.get('x-forwarded-for')?.split(',')[0]?.trim() ||
    'unknown'
  );
}

/** In-memory sliding window (per isolate). Enough to blunt casual spam. */
const rateBuckets = new Map();

export function checkRateLimit(key, { limit = 8, windowMs = 60_000 } = {}) {
  const now = Date.now();
  let hits = rateBuckets.get(key) || [];
  hits = hits.filter((t) => now - t < windowMs);
  if (hits.length >= limit) {
    rateBuckets.set(key, hits);
    return false;
  }
  hits.push(now);
  rateBuckets.set(key, hits);
  return true;
}

export function timingSafeEqual(a, b) {
  const enc = new TextEncoder();
  const aa = enc.encode(String(a || ''));
  const bb = enc.encode(String(b || ''));
  if (aa.length !== bb.length) {
    // Still compare to avoid short-circuit timing on length alone for passwords of similar length.
    let out = aa.length ^ bb.length;
    const len = Math.max(aa.length, bb.length);
    for (let i = 0; i < len; i++) {
      out |= (aa[i] || 0) ^ (bb[i] || 0);
    }
    return false;
  }
  let diff = 0;
  for (let i = 0; i < aa.length; i++) diff |= aa[i] ^ bb[i];
  return diff === 0;
}

export async function sendResendAlert(env, { subject, text, replyTo }) {
  const apiKey = env.RESEND_API_KEY;
  const to = env.ALERT_TO || 'nickperez@gmail.com';
  const from = env.ALERT_FROM;
  if (!apiKey) {
    console.error('[forms] RESEND_API_KEY is not set; skipping alert email');
    return { ok: false, error: 'missing_api_key' };
  }
  if (!from) {
    console.error('[forms] ALERT_FROM is not set; skipping alert email');
    return { ok: false, error: 'missing_from' };
  }
  try {
    const res = await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        from,
        to: [to],
        subject,
        text,
        ...(replyTo ? { reply_to: replyTo } : {}),
      }),
    });
    if (!res.ok) {
      const body = await res.text();
      console.error('[forms] Resend error', res.status, body);
      return { ok: false, error: body };
    }
    return { ok: true };
  } catch (err) {
    console.error('[forms] Resend fetch failed', err);
    return { ok: false, error: String(err) };
  }
}

export function buildAlertText(type, fields, meta) {
  const lines = [
    `New ${type} submission`,
    `Time: ${meta.createdAt}`,
    `Page: ${meta.page || '(unknown)'}`,
    `ID: ${meta.id}`,
    '',
  ];
  for (const [k, v] of Object.entries(fields)) {
    if (v == null || v === '') continue;
    lines.push(`${k}: ${v}`);
  }
  return lines.join('\n');
}
