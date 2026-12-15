/**
 * Shared form submit helper for contact, advertise, newsletter, and claim.
 * Forms should use data-form-type="contact|advertise|newsletter|claim"
 * and include a hidden honeypot input name="company_url".
 */
(function () {
  const ENDPOINT = '/api/submit';

  function ensureStatusEl(form) {
    let el = form.querySelector('[data-form-status]');
    if (!el) {
      el = document.createElement('p');
      el.setAttribute('data-form-status');
      el.setAttribute('role', 'status');
      el.style.marginTop = '12px';
      el.style.fontSize = '0.9rem';
      form.appendChild(el);
    }
    return el;
  }

  function setStatus(form, message, kind) {
    const el = ensureStatusEl(form);
    el.textContent = message || '';
    el.style.color = kind === 'error' ? '#8b2e2e' : kind === 'ok' ? '#1b3a2d' : '';
  }

  function formPayload(form) {
    const type = form.getAttribute('data-form-type') || form.dataset.formType;
    const fd = new FormData(form);
    const data = { page: location.pathname + location.search };
    fd.forEach((value, key) => {
      if (typeof value !== 'string') return;
      // Advertise uses name="type" for business category — keep it off the API type.
      if (key === 'type') {
        data.business_type = value;
        return;
      }
      data[key] = value;
    });
    data.type = type;
    // Map advertise "business" → company for the API
    if (data.business && !data.company) data.company = data.business;
    if (data.interest && !data.budget) data.budget = data.interest;
    // Prefer explicit winery from data attribute on claim forms
    if (type === 'claim' && form.dataset.winery && !data.winery) {
      data.winery = form.dataset.winery;
    }
    return data;
  }

  async function submitForm(form) {
    const btn = form.querySelector('[type="submit"], button:not([type]), .claim-submit');
    const prevLabel = btn ? btn.textContent : '';
    if (btn) {
      btn.disabled = true;
      btn.textContent = 'Sending…';
    }
    setStatus(form, '', '');

    try {
      const res = await fetch(ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(formPayload(form)),
      });
      let data = {};
      try {
        data = await res.json();
      } catch (_) {
        data = {};
      }
      if (!res.ok || !data.ok) {
        setStatus(form, data.error || 'Something went wrong. Please try again.', 'error');
        return false;
      }
      return true;
    } catch (_) {
      setStatus(form, 'Something went wrong. Please try again.', 'error');
      return false;
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.textContent = prevLabel;
      }
    }
  }

  function honeypotField() {
    const wrap = document.createElement('div');
    wrap.setAttribute('aria-hidden', 'true');
    wrap.style.cssText = 'position:absolute;left:-9999px;top:auto;width:1px;height:1px;overflow:hidden;';
    wrap.innerHTML =
      '<label>Company URL<input type="text" name="company_url" tabindex="-1" autocomplete="off"></label>';
    return wrap;
  }

  function wireForm(form) {
    if (form.dataset.formsWired === '1') return;
    form.dataset.formsWired = '1';
    if (!form.querySelector('[name="company_url"]')) {
      form.appendChild(honeypotField());
    }
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const ok = await submitForm(form);
      if (!ok) return;

      const type = form.getAttribute('data-form-type');
      const successMsg =
        form.getAttribute('data-success-message') ||
        (type === 'newsletter'
          ? "You're on the list. Thanks for signing up."
          : type === 'claim'
            ? "Thanks — we'll review your request and get back to you soon."
            : 'Thanks. Your message was sent.');

      const successTarget = form.getAttribute('data-success-target');
      if (successTarget) {
        const panel = document.querySelector(successTarget);
        if (panel) {
          form.style.display = 'none';
          panel.style.display = '';
          return;
        }
      }

      // Inline success: replace form contents lightly
      const keep = form.querySelector('[data-keep-on-success]');
      form.innerHTML = '';
      const p = document.createElement('p');
      p.setAttribute('data-form-status');
      p.setAttribute('role', 'status');
      p.style.color = '#1b3a2d';
      p.style.fontSize = '0.95rem';
      p.textContent = successMsg;
      form.appendChild(p);
      if (keep) form.appendChild(keep);
    });
  }

  /* —— Claim modal injected for static winery pages —— */
  function ensureClaimModal() {
    if (document.getElementById('mvClaimOverlay')) return;
    const style = document.createElement('style');
    style.textContent = `
#mvClaimOverlay{position:fixed;inset:0;background:rgba(20,30,24,.55);z-index:9999;display:none;align-items:center;justify-content:center;padding:20px;}
#mvClaimOverlay.active{display:flex;}
#mvClaimOverlay .mv-claim-modal{background:#fff;max-width:480px;width:100%;border-radius:10px;padding:28px 24px;box-shadow:0 20px 60px rgba(0,0,0,.2);font-family:Outfit,system-ui,sans-serif;color:#1b3a2d;max-height:90vh;overflow:auto;}
#mvClaimOverlay h2{margin:0 0 6px;font-size:1.35rem;font-family:Cormorant Garamond,Georgia,serif;}
#mvClaimOverlay .mv-sub{margin:0 0 18px;color:#7a7068;font-size:.88rem;}
#mvClaimOverlay label{display:block;font-size:.68rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#7a7068;margin:0 0 6px;}
#mvClaimOverlay .mv-field{margin-bottom:14px;}
#mvClaimOverlay input,#mvClaimOverlay select,#mvClaimOverlay textarea{width:100%;padding:11px 12px;border:1px solid rgba(27,58,45,.14);border-radius:6px;font:inherit;font-size:.9rem;}
#mvClaimOverlay textarea{min-height:80px;resize:vertical;}
#mvClaimOverlay button.mv-submit{width:100%;margin-top:6px;padding:12px;border:none;border-radius:6px;background:#1b3a2d;color:#fff;font-weight:600;cursor:pointer;}
#mvClaimOverlay .mv-close{float:right;background:none;border:none;font-size:1.4rem;cursor:pointer;line-height:1;color:#7a7068;}
#mvClaimOverlay [data-form-status]{margin-top:10px;}
`;
    document.head.appendChild(style);

    const overlay = document.createElement('div');
    overlay.id = 'mvClaimOverlay';
    overlay.innerHTML = `
<div class="mv-claim-modal" role="dialog" aria-labelledby="mvClaimTitle">
  <button type="button" class="mv-close" aria-label="Close">&times;</button>
  <h2 id="mvClaimTitle">Claim this listing</h2>
  <p class="mv-sub">Tell us who you are and what needs updating. We'll verify and follow up.</p>
  <form data-form-type="claim" data-success-message="Thanks — we'll review your request and get back to you soon.">
    <input type="hidden" name="winery" value="">
    <div class="mv-field"><label for="mvClaimName">Your name</label><input id="mvClaimName" name="name" required autocomplete="name"></div>
    <div class="mv-field"><label for="mvClaimRole">Your role</label>
      <select id="mvClaimRole" name="role" required>
        <option value="" disabled selected>Select your role</option>
        <option>Owner</option>
        <option>General Manager</option>
        <option>Marketing / PR</option>
        <option>Tasting Room Manager</option>
        <option>Other</option>
      </select>
    </div>
    <div class="mv-field"><label for="mvClaimEmail">Email</label><input id="mvClaimEmail" type="email" name="email" required autocomplete="email"></div>
    <div class="mv-field"><label for="mvClaimPhone">Phone (optional)</label><input id="mvClaimPhone" type="tel" name="phone" autocomplete="tel"></div>
    <div class="mv-field"><label for="mvClaimMsg">Message</label><textarea id="mvClaimMsg" name="message" placeholder="Hours, description, photos, contact info, etc."></textarea></div>
    <button type="submit" class="mv-submit">Submit claim request</button>
  </form>
</div>`;
    document.body.appendChild(overlay);

    const close = () => overlay.classList.remove('active');
    overlay.querySelector('.mv-close').addEventListener('click', close);
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) close();
    });
    wireForm(overlay.querySelector('form'));
  }

  function openClaimModal(wineryName) {
    ensureClaimModal();
    const overlay = document.getElementById('mvClaimOverlay');
    const form = overlay.querySelector('form');
    // Reset if previously succeeded
    if (!form.querySelector('[name="name"]')) {
      location.reload();
      return;
    }
    form.querySelector('[name="winery"]').value = wineryName || '';
    form.dataset.winery = wineryName || '';
    setStatus(form, '', '');
    overlay.classList.add('active');
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('form[data-form-type]').forEach(wireForm);

    document.querySelectorAll('.js-open-claim').forEach((el) => {
      el.addEventListener('click', (e) => {
        e.preventDefault();
        openClaimModal(el.getAttribute('data-winery') || el.dataset.winery || '');
      });
    });
  });

  // Expose for winery-detail inline handlers
  window.MVForms = { submitForm, wireForm, openClaimModal, setStatus };
})();
