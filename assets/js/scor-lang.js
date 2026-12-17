/* SCOR language preference: SEO-safe detection on the English homepage only. */
(function () {
  var KEY = 'scor-lang';
  function normalize(value) {
    var l = (value || 'en').toLowerCase();
    if (/^pt(?:-|$)/.test(l)) return 'pt-br';
    if (/^es(?:-|$)/.test(l)) return 'es-419';
    var m = l.match(/^(ar|de|tr|fr|af)(?:-|$)/);
    return m ? m[1] : 'en';
  }
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('#localization a') : null;
    if (!a) return;
    var h = a.getAttribute('href') || '';
    var p = h.split(/[?#]/)[0];
    var m = p.match(/^\/(en|ar|de|tr|fr|es-419|pt-br|af)(?:\/|$)/i);
    var lang = m ? normalize(m[1]) : null;
    if (!lang && (p === '/' || p === '/index.html' || p === 'index.html')) lang = 'en';
    if (lang) { try { localStorage.setItem(KEY, lang); } catch (err) {} }
  });
  var p = location.pathname;
  if (!(p === '/' || p === '/index.html')) return;
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (err) {}
  if (saved) {
    var preferred = normalize(saved);
    if (preferred !== 'en') location.replace('/' + preferred + '/');
    return;
  }
  var langs = navigator.languages || [navigator.language || 'en'];
  for (var i = 0; i < langs.length; i++) {
    var preferred = normalize(langs[i]);
    if (preferred !== 'en') {
      try { localStorage.setItem(KEY, preferred); } catch (err) {}
      location.replace('/' + preferred + '/');
      return;
    }
    if (/^en(?:-|$)/i.test(langs[i] || '')) break;
  }
  try { localStorage.setItem(KEY, 'en'); } catch (err) {}
})();
