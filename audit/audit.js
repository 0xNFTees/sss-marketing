/* SSS — free Google audit widget (sss.marketing).
 * Flow: clinic name → pick the right Google listing → instant teaser → email for the full report.
 * Talks to the Supabase function gaudit-public. No scores, no percentages.
 * Usage: <div data-sss-audit data-audit-api="https://…/functions/v1/gaudit-public"></div>
 *        SSSAudit.mount(el, { lang: 'fr' | 'en' })
 */
(function () {
  'use strict';

  var T = {
    fr: {
      clinic: 'Nom de la clinique', city: 'Ville', check: 'Vérifier ma clinique', checking: 'Recherche…',
      pickTitle: 'Laquelle est votre clinique ?', pickGo: 'Voir les résultats',
      notListed: 'Pas dans la liste ? Ajoutez la rue ou le quartier au nom, puis cherchez de nouveau.',
      noneFound: 'Aucune clinique trouvée sur Google. Vérifiez le nom ou ajoutez la ville.',
      teaserTitle: 'Ce que Google montre de {clinic}',
      speedPending: 'Vitesse mobile : mesure en cours…', speedNone: 'Vitesse mobile : non mesurée',
      gateTitle: 'Le rapport complet',
      gateLede: 'Votre position dans Google Maps comparée aux cliniques les mieux placées autour de vous, et ce que chaque écart vous coûte. Envoyé par courriel, gratuit.',
      email: 'Courriel', firstName: 'Prénom', role: 'Votre rôle', roleOwner: 'Propriétaire', roleManager: 'Gestionnaire', roleOther: 'Autre',
      updates: 'Recevoir aussi les nouvelles de SSS (facultatif)',
      privacy: 'Vos coordonnées servent à vous envoyer ce rapport et à vous contacter à son sujet. Vous pouvez vous désabonner en tout temps.',
      send: 'Recevoir le rapport complet', sending: 'Envoi…',
      doneTitle: 'C’est noté.',
      done: 'Votre rapport complet arrivera d’ici un jour ouvrable, de audit@sss.marketing.',
      doneBook: 'Ou réservez tout de suite un appel de 30 minutes',
      errEmail: 'Adresse courriel invalide.', errFields: 'Inscrivez votre courriel et votre prénom.',
      errLookupLimit: 'Vous avez fait plusieurs recherches. Réessayez dans une heure, ou réservez un appel de 30 minutes.',
      errRequestLimit: 'Un rapport a déjà été demandé aujourd’hui depuis cette connexion : il est en route. Pour aller plus vite, réservez un appel de 30 minutes.',
      errGeneric: 'Le service ne répond pas pour l’instant. Réessayez dans quelques minutes.',
      book: 'Réserver un appel', again: 'Chercher une autre clinique', booking: '/#contact'
    },
    en: {
      clinic: 'Clinic name', city: 'City', check: 'Check my clinic', checking: 'Searching…',
      pickTitle: 'Which one is your clinic?', pickGo: 'See the results',
      notListed: 'Not listed? Add the street or neighbourhood to the name and search again.',
      noneFound: 'No clinic found on Google. Check the name or add the city.',
      teaserTitle: 'What Google shows for {clinic}',
      speedPending: 'Mobile speed: measuring…', speedNone: 'Mobile speed: not measured',
      gateTitle: 'The full report',
      gateLede: 'Your Google Maps position compared with the best-placed clinics around you, and what each gap costs you. Sent by email, free.',
      email: 'Email', firstName: 'First name', role: 'Your role', roleOwner: 'Owner', roleManager: 'Practice manager', roleOther: 'Other',
      updates: 'Also send me SSS updates (optional)',
      privacy: 'Your details are used to send you this report and to follow up with you about it. You can unsubscribe at any time.',
      send: 'Send me the full report', sending: 'Sending…',
      doneTitle: 'Got it.',
      done: 'Your full report will arrive within one business day, from audit@sss.marketing.',
      doneBook: 'Or book a 30-minute call right now',
      errEmail: 'Invalid email address.', errFields: 'Please enter your email and first name.',
      errLookupLimit: 'You’ve run several searches. Try again in an hour, or book a 30-minute call.',
      errRequestLimit: 'A report was already requested today from this connection: it’s on its way. To move faster, book a 30-minute call.',
      errGeneric: 'The service isn’t responding right now. Please try again in a few minutes.',
      book: 'Book a call', again: 'Check another clinic', booking: '/en/#contact'
    }
  };
  var EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fill(t, v) { return t.replace(/\{(\w+)\}/g, function (_, k) { return v[k] != null ? v[k] : ''; }); }

  function mount(el, opts) {
    opts = opts || {};
    var lang = opts.lang === 'en' ? 'en' : 'fr';
    var t = T[lang];
    var api = opts.api || el.getAttribute('data-audit-api') || '';
    var state = { placeId: null, clinic: null, speedTimer: null, gen: (el.__sssAuditGen || 0) + 1 };
    el.__sssAuditGen = state.gen;
    el.setAttribute('data-sss-audit', '');
    el.classList.add('ssa');

    function alive() { return el.__sssAuditGen === state.gen; }

    function call(body) {
      if (!api) return Promise.reject({ status: 0 });
      return fetch(api, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
        .then(function (r) {
          return r.json().catch(function () { return {}; }).then(function (j) {
            if (!r.ok) throw { status: r.status, body: j };
            return j;
          });
        });
    }

    function errorBox(msg, withBook) {
      return '<p class="ssa-error" role="alert">' + esc(msg) +
        (withBook ? ' <a class="ssa-link" href="' + t.booking + '">' + esc(t.book) + ' →</a>' : '') + '</p>';
    }

    function renderForm(prefill, error) {
      prefill = prefill || {};
      el.innerHTML =
        '<form class="ssa-step" data-step="form" novalidate>' +
          '<div class="ssa-row">' +
            '<label class="ssa-field"><span>' + esc(t.clinic) + '</span><input name="clinic" autocomplete="organization" required value="' + esc(prefill.name || '') + '"></label>' +
            '<label class="ssa-field ssa-field--city"><span>' + esc(t.city) + '</span><input name="city" autocomplete="address-level2" value="' + esc(prefill.city || '') + '"></label>' +
          '</div>' +
          (error || '') +
          '<button type="submit" class="ssa-btn">' + esc(t.check) + ' <span aria-hidden="true">→</span></button>' +
        '</form>';
      var f = el.querySelector('form');
      f.addEventListener('submit', function (e) {
        e.preventDefault();
        var name = f.clinic.value.trim(), city = f.city.value.trim();
        if (!name) { f.clinic.focus(); return; }
        var btn = f.querySelector('button'); btn.disabled = true; btn.textContent = t.checking;
        call({ action: 'lookup', name: name, city: city }).then(function (j) {
          if (!alive()) return;
          var c = (j && j.candidates) || [];
          if (!c.length) return renderForm({ name: name, city: city }, errorBox(t.noneFound));
          renderPick(c, { name: name, city: city });
        }).catch(function (err) {
          if (!alive()) return;
          renderForm({ name: name, city: city }, errorBox(err && err.status === 429 ? t.errLookupLimit : t.errGeneric, err && err.status === 429));
        });
      });
    }

    function renderPick(cands, prefill) {
      el.innerHTML =
        '<form class="ssa-step" data-step="pick" novalidate>' +
          '<p class="ssa-q">' + esc(t.pickTitle) + '</p>' +
          '<div class="ssa-cands">' + cands.map(function (c, i) {
            return '<label class="ssa-cand"><input type="radio" name="place" value="' + esc(c.placeId) + '"' + (i === 0 ? ' checked' : '') + '>' +
              '<span><b>' + esc(c.name) + '</b><small>' + esc(c.address) + '</small></span></label>';
          }).join('') + '</div>' +
          '<p class="ssa-hint"><button type="button" class="ssa-link" data-act="again">' + esc(t.notListed) + '</button></p>' +
          '<button type="submit" class="ssa-btn">' + esc(t.pickGo) + ' <span aria-hidden="true">→</span></button>' +
        '</form>';
      var f = el.querySelector('form');
      f.querySelector('[data-act=again]').addEventListener('click', function () { renderForm(prefill); el.querySelector('input[name=clinic]').focus(); });
      f.addEventListener('submit', function (e) {
        e.preventDefault();
        var picked = f.querySelector('input[name=place]:checked');
        if (!picked) return;
        state.placeId = picked.value;
        var btn = f.querySelector('button[type=submit]'); btn.disabled = true; btn.textContent = t.checking;
        call({ action: 'teaser', placeId: state.placeId, lang: lang }).then(function (j) {
          if (!alive()) return;
          renderTeaser(j);
        }).catch(function () { if (alive()) renderForm(prefill, errorBox(t.errGeneric)); });
      });
    }

    function lineHtml(l) {
      return '<li class="ssa-line ssa-line--' + esc(l.severity) + '" data-line="' + esc(l.key) + '"><span class="ssa-dot" aria-hidden="true"></span><span class="ssa-line-text">' + esc(l.text) + '</span></li>';
    }

    function renderTeaser(j) {
      state.clinic = j.clinic;
      var lines = (j.lines || []).slice();
      var speedLine = j.speedPending
        ? { key: 'teaser.speed', severity: 'pending', text: t.speedPending }
        : { key: 'teaser.speed', severity: 'unknown', text: t.speedNone };
      lines.push(speedLine);
      el.innerHTML =
        '<div class="ssa-step" data-step="teaser">' +
          '<p class="ssa-q">' + esc(fill(t.teaserTitle, { clinic: j.clinic && j.clinic.name })) + '</p>' +
          '<ul class="ssa-lines">' + lines.map(lineHtml).join('') + '</ul>' +
        '</div>' + gateHtml();
      bindGate();
      if (j.speedPending) startSpeed();
    }

    function setSpeed(line) {
      var li = el.querySelector('[data-line="teaser.speed"]');
      if (!li) return;
      li.outerHTML = lineHtml(line);
    }

    function startSpeed() {
      var done = false;
      var timeout = parseInt(el.getAttribute('data-speed-timeout') || '45000', 10);
      var placeId = state.placeId;
      state.speedTimer = setTimeout(function () {
        if (done || !alive()) return;
        done = true;
        setSpeed({ key: 'teaser.speed', severity: 'unknown', text: t.speedNone });
      }, timeout);
      call({ action: 'speed', placeId: placeId, lang: lang }).then(function (j) {
        if (done || !alive() || placeId !== state.placeId) return;
        done = true; clearTimeout(state.speedTimer);
        setSpeed(j && j.line && j.line.text ? j.line : { key: 'teaser.speed', severity: 'unknown', text: t.speedNone });
      }).catch(function () {
        if (done || !alive()) return;
        done = true; clearTimeout(state.speedTimer);
        setSpeed({ key: 'teaser.speed', severity: 'unknown', text: t.speedNone });
      });
    }

    function gateHtml(error) {
      return '<form class="ssa-step ssa-gate" data-step="gate" novalidate>' +
        '<p class="ssa-gate-title">' + esc(t.gateTitle) + '</p>' +
        '<p class="ssa-gate-lede">' + esc(t.gateLede) + '</p>' +
        '<div class="ssa-row">' +
          '<label class="ssa-field"><span>' + esc(t.email) + '</span><input name="email" type="email" autocomplete="email" required></label>' +
          '<label class="ssa-field"><span>' + esc(t.firstName) + '</span><input name="firstName" autocomplete="given-name" required></label>' +
        '</div>' +
        '<label class="ssa-field"><span>' + esc(t.role) + '</span><select name="role">' +
          '<option value="owner">' + esc(t.roleOwner) + '</option>' +
          '<option value="manager">' + esc(t.roleManager) + '</option>' +
          '<option value="other">' + esc(t.roleOther) + '</option>' +
        '</select></label>' +
        '<label class="ssa-check"><input type="checkbox" name="updates"> <span>' + esc(t.updates) + '</span></label>' +
        '<div class="ssa-gate-error">' + (error || '') + '</div>' +
        '<button type="submit" class="ssa-btn">' + esc(t.send) + ' <span aria-hidden="true">→</span></button>' +
        '<p class="ssa-privacy">' + esc(t.privacy) + '</p>' +
      '</form>';
    }

    function bindGate() {
      var f = el.querySelector('form[data-step=gate]');
      var errEl = f.querySelector('.ssa-gate-error');
      f.addEventListener('submit', function (e) {
        e.preventDefault();
        var email = f.email.value.trim(), first = f.firstName.value.trim();
        if (!email || !first) { errEl.innerHTML = errorBox(t.errFields); return; }
        if (!EMAIL.test(email)) { errEl.innerHTML = errorBox(t.errEmail); f.email.focus(); return; }
        errEl.innerHTML = '';
        var btn = f.querySelector('button[type=submit]'); btn.disabled = true; btn.textContent = t.sending;
        call({
          action: 'request', placeId: state.placeId, email: email, firstName: first,
          role: f.role.value, lang: lang, updatesOptIn: !!f.updates.checked
        }).then(function () {
          if (!alive()) return;
          f.outerHTML =
            '<div class="ssa-step ssa-done" data-step="done" role="status">' +
              '<p class="ssa-gate-title">' + esc(t.doneTitle) + '</p>' +
              '<p>' + esc(t.done) + '</p>' +
              '<p><a class="ssa-link" href="' + t.booking + '">' + esc(t.doneBook) + ' →</a></p>' +
            '</div>';
        }).catch(function (err) {
          if (!alive()) return;
          btn.disabled = false; btn.innerHTML = esc(t.send) + ' <span aria-hidden="true">→</span>';
          var limited = err && err.status === 429;
          errEl.innerHTML = errorBox(limited ? t.errRequestLimit : t.errGeneric, limited);
        });
      });
    }

    renderForm();
  }

  window.SSSAudit = { mount: mount };
})();
