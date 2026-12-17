/* SCOR temporary cookie consent (self-hosted).
   Stores the visitor choice locally. When SCOR analytics/marketing tools
   are added later, they must only load after an "accepted" choice:
   window.SCORDConsent.status() === 'accepted'                        */
(function () {
  var KEY = 'scor-consent-v1';
  function read() {
    try { var v = localStorage.getItem(KEY); return v ? JSON.parse(v) : null; }
    catch (e) { return null; }
  }
  function save(choice) {
    try { localStorage.setItem(KEY, JSON.stringify({ choice: choice, ts: Date.now() })); } catch (e) {}
    document.dispatchEvent(new CustomEvent('scor:consent', { detail: { choice: choice } }));
  }
  window.SCORDConsent = {
    status: function () { var r = read(); return r ? r.choice : null; },
    reset: function () { try { localStorage.removeItem(KEY); } catch (e) {} show(); }
  };
  var banner = null;
  var RAW_LANG = (document.documentElement.lang || 'en').toLowerCase();
  var LANG = /^pt(?:-|$)/.test(RAW_LANG) ? 'pt-br' : (/^es(?:-|$)/.test(RAW_LANG) ? 'es-419' : ((RAW_LANG.match(/^(ar|de|tr|fr|af)(?:-|$)/)||[])[1] || 'en'));
  var AR = LANG === 'ar';
  var STRINGS = {
    ar: {
      label: 'موافقة ملفات تعريف الارتباط',
      head: 'نحن نقدّر خصوصيتك.',
      body: 'نستخدم ملفات تعريف الارتباط لتحسين تجربة تصفحك وتحليل حركة الموقع. يمكنك قبول أو رفض ملفات تعريف الارتباط غير الأساسية. اقرأ ',
      policy: 'سياسة الخصوصية',
      reject: 'رفض', accept: 'قبول الكل', settings: 'إعدادات ملفات تعريف الارتباط'
    },
    de: {
      label: 'Cookie-Einwilligung',
      head: 'Wir respektieren Ihre Privatsphäre.',
      body: 'Wir verwenden Cookies, um Ihr Surferlebnis zu verbessern und den Website-Verkehr zu analysieren. Sie können nicht wesentliche Cookies akzeptieren oder ablehnen. Lesen Sie unsere ',
      policy: 'Datenschutzrichtlinie',
      reject: 'Ablehnen', accept: 'Alle akzeptieren', settings: 'Cookie-Einstellungen'
    },
    tr: {
      label: 'Çerez onayı',
      head: 'Gizliliğinize değer veriyoruz.',
      body: 'Tarama deneyiminizi iyileştirmek ve site trafiğini analiz etmek için çerezler kullanıyoruz. Zorunlu olmayan çerezleri kabul edebilir veya reddedebilirsiniz. Şunu okuyun: ',
      policy: 'Gizlilik Politikası',
      reject: 'Reddet', accept: 'Tümünü Kabul Et', settings: 'Çerez Ayarları'
    },
    fr: {
      label: 'Consentement aux cookies',
      head: 'Nous respectons votre vie privée.',
      body: 'Nous utilisons des cookies pour améliorer votre expérience de navigation et analyser le trafic du site. Vous pouvez accepter ou refuser les cookies non essentiels. Consultez notre ',
      policy: 'politique de confidentialité', reject: 'Refuser', accept: 'Tout accepter', settings: 'Paramètres des cookies'
    },
    'es-419': {
      label: 'Consentimiento de cookies',
      head: 'Valoramos tu privacidad.',
      body: 'Usamos cookies para mejorar tu experiencia de navegación y analizar el tráfico del sitio. Puedes aceptar o rechazar las cookies no esenciales. Lee nuestra ',
      policy: 'política de privacidad', reject: 'Rechazar', accept: 'Aceptar todas', settings: 'Configuración de cookies'
    },
    'pt-br': {
      label: 'Consentimento de cookies',
      head: 'Valorizamos sua privacidade.',
      body: 'Usamos cookies para melhorar sua experiência de navegação e analisar o tráfego do site. Você pode aceitar ou rejeitar cookies não essenciais. Leia nossa ',
      policy: 'Política de Privacidade', reject: 'Rejeitar', accept: 'Aceitar todas', settings: 'Configurações de cookies'
    },
    af: {
      label: 'Koekietoestemming',
      head: 'Ons waardeer jou privaatheid.',
      body: 'Ons gebruik koekies om jou blaai-ervaring te verbeter en webwerfverkeer te ontleed. Jy kan nie-noodsaaklike koekies aanvaar of weier. Lees ons ',
      policy: 'Privaatheidsbeleid', reject: 'Weier', accept: 'Aanvaar alles', settings: 'Koekie-instellings'
    }
  };
  var T = STRINGS[LANG] || {
      label: 'Cookie consent',
      head: 'We value your privacy.',
      body: 'We use cookies to improve your browsing experience and to analyse site traffic. You can accept or reject non-essential cookies. Read our ',
      policy: 'Privacy Policy',
      reject: 'Reject', accept: 'Accept All', settings: 'Cookie Settings'
    };
  function hide() { if (banner) { banner.classList.remove('show'); setTimeout(function () { banner.remove(); banner = null; }, 500); } }
  function show() {
    if (banner) return;
    var currentLocale = (location.pathname.split('/')[1] || 'en').toLowerCase();
    if (!/^(en|ar|de|tr|fr|es-419|pt-br|af)$/.test(currentLocale)) currentLocale = 'en';
    var privacy = (document.currentScript && document.currentScript.dataset.privacy) || '/' + currentLocale + '/services/protection-of-personal-data.html';
    banner = document.createElement('div');
    banner.className = 'scor-consent';
    banner.setAttribute('role', 'region');
    banner.setAttribute('aria-label', T.label);
    if (AR) { banner.setAttribute('dir', 'rtl'); }
    banner.innerHTML =
      '<div class="sc-inner">' +
        '<div class="sc-text"><strong>' + T.head + '</strong> ' +
        T.body + '<a href="' + privacy + '">' + T.policy + '</a>.</div>' +
        '<div class="sc-actions">' +
          '<button type="button" class="sc-reject">' + T.reject + '</button>' +
          '<button type="button" class="sc-accept">' + T.accept + '</button>' +
        '</div>' +
      '</div>';
    document.body.appendChild(banner);
    requestAnimationFrame(function () { banner.classList.add('show'); });
    banner.querySelector('.sc-accept').addEventListener('click', function () { save('accepted'); hide(); });
    banner.querySelector('.sc-reject').addEventListener('click', function () { save('rejected'); hide(); });
  }
  function addSettingsLink() {
    var copy = document.querySelector('.scor-footer .sf-copy');
    if (copy && !copy.querySelector('.scor-consent-settings')) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'scor-consent-settings'; b.textContent = T.settings;
      b.addEventListener('click', function () { window.SCORDConsent.reset(); });
      copy.appendChild(b);
    }
  }
  document.addEventListener('DOMContentLoaded', function () {
    addSettingsLink();
    if (!read()) show();
  });
})();
