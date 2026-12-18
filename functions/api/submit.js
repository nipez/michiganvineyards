import {
  FORM_TYPES,
  FIELD_LIMITS,
  json,
  truncate,
  isValidEmail,
  hashIp,
  clientIp,
  checkRateLimit,
  sendResendAlert,
  buildAlertText,
} from '../_lib/forms.js';

function pickFields(type, raw) {
  const out = {};
  const take = (key) => {
    if (raw[key] == null || raw[key] === '') return;
    out[key] = truncate(raw[key], FIELD_LIMITS[key] || 500);
  };

  if (type === 'contact') {
    take('name');
    take('email');
    take('subject');
    take('message');
  } else if (type === 'advertise') {
    take('name');
    take('email');
    take('company');
    if (!out.company && raw.business) out.company = truncate(raw.business, FIELD_LIMITS.company);
    take('website');
    take('budget');
    if (!out.budget && raw.interest) out.budget = truncate(raw.interest, FIELD_LIMITS.budget);
    if (raw.business_type) out.business_type = truncate(raw.business_type, 120);
    take('message');
  } else if (type === 'newsletter') {
    take('email');
    take('name');
  } else if (type === 'claim') {
    take('winery');
    take('name');
    take('role');
    take('email');
    take('phone');
    take('message');
  }
  return out;
}

function validate(type, fields) {
  if (!fields.email || !isValidEmail(fields.email)) {
    return 'Please enter a valid email address.';
  }
  if (type === 'newsletter') return null;
  if (!fields.name) return 'Please enter your name.';
  if (type === 'contact' && !fields.message) return 'Please enter a message.';
  if (type === 'claim') {
    if (!fields.winery) return 'Please include the winery name.';
    if (!fields.role) return 'Please select your role.';
  }
  return null;
}

export async function onRequestPost(context) {
  const { request, env } = context;

  let body;
  try {
    const ct = request.headers.get('content-type') || '';
    if (ct.includes('application/json')) {
      body = await request.json();
    } else if (ct.includes('application/x-www-form-urlencoded') || ct.includes('multipart/form-data')) {
      const fd = await request.formData();
      body = Object.fromEntries(fd.entries());
    } else {
      body = await request.json();
    }
  } catch {
    return json({ ok: false, error: 'Invalid request.' }, 400);
  }

  const type = truncate(body.type || '', 40).toLowerCase();
  if (!FORM_TYPES.has(type)) {
    return json({ ok: false, error: 'Unknown form type.' }, 400);
  }

  // Honeypot — bots fill hidden fields; humans should leave blank.
  const honeypot = truncate(body.company_url || body.website_url || '', FIELD_LIMITS.company_url);
  if (honeypot) {
    // Quiet success so bots think it worked.
    return json({ ok: true });
  }

  const ip = clientIp(request);
  const day = new Date().toISOString().slice(0, 10);
  const ipHash = await hashIp(ip, day);

  if (!checkRateLimit(`submit:${ipHash}`, { limit: 8, windowMs: 60_000 })) {
    return json({ ok: false, error: 'Too many submissions. Please wait a minute and try again.' }, 429);
  }

  const fields = pickFields(type, body);
  const err = validate(type, fields);
  if (err) return json({ ok: false, error: err }, 400);

  // Fail closed when backend is not configured yet (preview / pre-setup).
  // Visitors see a friendly error instead of a fake success.
  if (!env.DB) {
    console.error('[forms] D1 binding DB is missing');
    return json({ ok: false, error: 'Something went wrong. Please try again later.' }, 503);
  }
  if (!env.RESEND_API_KEY) {
    console.error('[forms] RESEND_API_KEY is not set');
    return json({ ok: false, error: 'Something went wrong. Please try again later.' }, 503);
  }
  if (!env.ALERT_FROM) {
    console.error('[forms] ALERT_FROM is not set (must be on a verified Resend domain)');
    return json({ ok: false, error: 'Something went wrong. Please try again later.' }, 503);
  }

  const page = truncate(body.page || request.headers.get('referer') || '', FIELD_LIMITS.page);
  const id = crypto.randomUUID();
  const createdAt = new Date().toISOString();

  try {
    await env.DB.prepare(
      `INSERT INTO submissions (id, type, fields, email, page, created_at, ip_hash)
       VALUES (?, ?, ?, ?, ?, ?, ?)`
    )
      .bind(id, type, JSON.stringify(fields), fields.email || null, page || null, createdAt, ipHash)
      .run();
  } catch (e) {
    console.error('[forms] D1 insert failed', e);
    return json({ ok: false, error: 'Something went wrong. Please try again later.' }, 500);
  }

  const subjectMap = {
    contact: `Contact: ${fields.subject || fields.name || 'message'}`,
    advertise: `Advertise inquiry: ${fields.company || fields.name || 'new'}`,
    newsletter: `Newsletter signup: ${fields.email}`,
    claim: `Winery claim: ${fields.winery || 'unknown'}`,
  };

  // Store first. If Resend fails transiently after store, still return success
  // (config presence was already checked above).
  const alert = await sendResendAlert(env, {
    subject: subjectMap[type] || `Form: ${type}`,
    text: buildAlertText(type, fields, { id, createdAt, page }),
    replyTo: fields.email,
  });
  if (!alert.ok) {
    console.error('[forms] Alert email failed after store; submission id=', id, alert.error);
  }

  return json({ ok: true });
}

export async function onRequest(context) {
  if (context.request.method === 'POST') return onRequestPost(context);
  if (context.request.method === 'OPTIONS') {
    return new Response(null, {
      status: 204,
      headers: {
        'Access-Control-Allow-Methods': 'POST, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Cache-Control': 'no-store',
      },
    });
  }
  return json({ ok: false, error: 'Method not allowed.' }, 405);
}
