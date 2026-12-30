/* Çizgi Yapı site paneli — tek sayfalık arayüz (bağımlılıksız). Tüm veriler textContent ile yazılır; innerHTML kullanılmaz. */
(function () {
  'use strict';
  var BASE = '/yonetim';
  var S = { csrf: '', user: '', langs: [], menu: [], sum: null, fields: [], open: {}, view: null, nav: 0 };
  var SHORT = { tr: 'TR', en: 'EN', de: 'DE', ru: 'RU', ro: 'RO', ar: 'AR' };
  var uid = 0;

  /* ------------------------------------------------------------------ yardımcılar */
  function $(s, r) { return (r || document).querySelector(s); }
  function clear(el) { while (el.firstChild) el.removeChild(el.firstChild); return el; }
  function append(el, c) {
    if (c == null || c === false) return;
    if (Array.isArray(c)) { c.forEach(function (x) { append(el, x); }); return; }
    el.appendChild(c.nodeType ? c : document.createTextNode(String(c)));
  }
  function h(tag, attrs) {
    var el = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        var v = attrs[k];
        if (v == null || v === false) return;
        if (k === 'class') el.className = v;
        else if (k === 'text') el.textContent = v;
        else if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), v);
        else if (k === 'dataset') Object.keys(v).forEach(function (d) { el.dataset[d] = v[d]; });
        else el.setAttribute(k, v === true ? '' : v);
      });
    }
    for (var i = 2; i < arguments.length; i++) append(el, arguments[i]);
    return el;
  }
  function mk(msg, status, data) { var e = new Error(msg); e.status = status; e.data = data; return e; }
  function api(path, o) {
    o = o || {};
    var opt = { method: o.method || 'GET', credentials: 'same-origin', headers: { 'X-CSRF-Token': S.csrf } };
    if (o.body !== undefined) { opt.body = JSON.stringify(o.body); opt.headers['Content-Type'] = 'application/json'; }
    if (o.raw !== undefined) { opt.body = o.raw; opt.headers['Content-Type'] = 'application/octet-stream'; }
    return fetch(BASE + '/api/' + path, opt).then(function (r) {
      return r.json().catch(function () { return null; }).then(function (j) {
        if (r.status === 401) { location.href = BASE + '/giris'; throw mk('Oturum süresi doldu.', 401, j); }
        if (!r.ok || !j || j.ok === false) throw mk((j && j.error) || ('İstek başarısız oldu (' + r.status + ').'), r.status, j);
        return j;
      });
    }, function () { throw mk('Sunucuya ulaşılamadı. İnternet bağlantınızı kontrol edin.', 0, null); });
  }
  function fmtDate(iso) {
    try { return new Date(iso).toLocaleString('tr-TR', { timeZone: 'Europe/Istanbul', dateStyle: 'medium', timeStyle: 'short' }); }
    catch (e) { return iso; }
  }
  function debounce(fn, ms) { var t; return function () { var a = arguments; clearTimeout(t); t = setTimeout(function () { fn.apply(null, a); }, ms); }; }
  function toast(msg, kind) {
    var t = h('div', { class: 'toast' + (kind ? ' ' + kind : ''), text: msg });
    var box = $('#toasts');
    box.appendChild(t);
    while (box.children.length > 3) box.removeChild(box.firstChild);          // üst üste yığılmasın
    setTimeout(function () { if (t.parentNode) t.parentNode.removeChild(t); }, kind === 'bad' ? 7000 : 3800);
  }
  function mount(el) { var v = $('#view'); clear(v); v.appendChild(el); window.scrollTo(0, 0); return el; }
  function loading() { return h('p', { class: 'muted', text: 'Yükleniyor…' }); }
  function langName(code) { var l = S.langs.filter(function (x) { return x.code === code; })[0]; return l ? l.name : code; }
  function unsaved() { return S.fields.some(function (f) { return f.dirty(); }); }
  function whenSaved() {
    if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
    return new Promise(function (res) {
      var n = 0;
      (function chk() { if (!unsaved() || ++n > 60) res(); else setTimeout(chk, 100); })();
    });
  }

  /* ------------------------------------------------------------------ pencere */
  function modal(o) {
    var bg = h('div', { class: 'modal-bg', role: 'dialog', 'aria-modal': 'true', 'aria-label': o.title });
    var err = h('div', { class: 'merr', role: 'alert', hidden: true });
    var ctx = {
      close: function () { document.removeEventListener('keydown', onKey); if (bg.parentNode) bg.parentNode.removeChild(bg); if (prev && prev.focus) prev.focus(); },
      error: function (m) { err.textContent = m || ''; err.hidden = !m; },
      body: null
    };
    var prev = document.activeElement;
    var foot = h('footer');
    (o.buttons || []).forEach(function (b) {
      var btn = h('button', { type: 'button', class: 'btn ' + (b.kind || ''), text: b.text });
      btn.addEventListener('click', function () {
        if (!b.run) { ctx.close(); return; }
        ctx.error('');
        var all = foot.querySelectorAll('button');
        all.forEach(function (x) { x.disabled = true; });
        var old = btn.textContent;
        if (b.busy) btn.textContent = b.busy;
        Promise.resolve(b.run(ctx)).then(function (keep) { if (keep === true) { reset(); } else ctx.close(); }, function (e) { ctx.error(e.message); reset(); });
        function reset() { all.forEach(function (x) { x.disabled = false; }); btn.textContent = old; }
      });
      foot.appendChild(btn);
    });
    var body = h('div', { class: 'mb' }, o.body, err);
    ctx.body = body;
    var box = h('div', { class: 'modal' + (o.wide ? ' wide' : '') }, h('header', null, h('h2', { text: o.title })), body, foot);
    bg.appendChild(box);
    bg.addEventListener('mousedown', function (e) { if (e.target === bg && !o.sticky) ctx.close(); });
    function onKey(e) { if (e.key === 'Escape' && !o.sticky) ctx.close(); }
    document.addEventListener('keydown', onKey);
    document.body.appendChild(bg);
    var first = box.querySelector('input,textarea,select') || foot.querySelector('button:last-child');
    if (first) first.focus();
    return ctx;
  }
  function confirmBox(title, text, okText, kind) {
    return new Promise(function (res) {
      modal({
        title: title, body: Array.isArray(text) ? text : h('p', { text: text }), sticky: true,
        buttons: [{ text: 'Vazgeç', run: function () { res(false); } }, { text: okText, kind: kind || 'pri', run: function () { res(true); } }]
      });
    });
  }

  /* ------------------------------------------------------------------ durum ve menü */
  function renderChip() {
    var c = $('#stateChip'), s = S.sum;
    if (!s) return;
    c.className = 'chip ' + (!s.live ? 'bad' : (s.dirty ? 'warn' : 'ok'));
    clear(c);
    c.appendChild(h('span', { class: 'lg', text: !s.live ? 'Site yayında değil' : (s.dirty ? 'Yayınlanmamış değişiklik var' : 'Her şey yayında') }));
    c.appendChild(h('span', { class: 'sm', 'aria-hidden': 'true', text: !s.live ? 'Yayında değil' : (s.dirty ? 'Değişiklik var' : 'Yayında') }));
  }
  function refreshMeta() {
    return Promise.all([api('ozet'), api('bolumler')]).then(function (r) {
      S.sum = r[0]; S.menu = r[1].menu; renderChip(); renderNav(); updateTabs();
    }).catch(function () {});
  }
  var refreshSoon = debounce(refreshMeta, 600);

  function navLink(href, text, on, extra) {
    return h('a', { href: href, class: on ? 'on' : '', 'aria-current': on ? 'page' : null }, h('span', { text: text }), extra || null);
  }
  function renderNav() {
    var nav = $('#nav'), r = route();
    clear(nav);
    nav.appendChild(navLink('#/ozet', 'Özet', r.name === 'ozet'));
    S.menu.forEach(function (g) {
      var hasCur = r.name === 'metin' && g.items.some(function (i) { return i.id === r.sid; });
      var open = S.open[g.title] != null ? S.open[g.title] : (hasCur || g.title === 'Sayfalar');
      var d = h('details', { open: open ? true : null });
      d.addEventListener('toggle', function () { S.open[g.title] = d.open; });
      d.appendChild(h('summary', { text: g.title }));
      g.items.forEach(function (i) {
        var stale = Object.keys(i.stale).some(function (k) { return i.stale[k] > 0; });
        d.appendChild(navLink('#/metin/' + i.id + '/tr', i.title, r.name === 'metin' && r.sid === i.id,
          stale ? h('span', { class: 'dot', title: 'Çevirisi güncel olmayan metin var' }) : null));
      });
      nav.appendChild(d);
    });
    nav.appendChild(h('hr'));
    nav.appendChild(navLink('#/projeler', 'Projeler ve fotoğrafları', r.name === 'projeler'));
    nav.appendChild(navLink('#/gorseller', 'Görseller', r.name === 'gorseller'));
    nav.appendChild(navLink('#/ayarlar', 'Telefon, adres ve harita', r.name === 'ayarlar'));
    nav.appendChild(navLink('#/yayin', 'Yayın geçmişi', r.name === 'yayin'));
    nav.appendChild(navLink('#/hesap', 'Hesap ve yedek', r.name === 'hesap'));
  }

  /* ------------------------------------------------------------------ yönlendirme */
  function route() {
    var raw = (location.hash || '#/ozet').replace(/^#\/?/, '');
    var parts = raw.split('?');
    var p = parts[0].split('/');
    return { name: p[0] || 'ozet', sid: p[1] || '', lang: p[2] || 'tr', q: new URLSearchParams(parts[1] || '') };
  }
  function render() {
    S.fields.forEach(function (f) { if (f.flush && f.dirty()) f.flush(); });   // ekran değişmeden önce yazılanları kaydet
    S.nav++;
    document.body.classList.remove('nav-open');
    $('#menuBtn').setAttribute('aria-expanded', 'false');
    var r = route();
    S.fields = [];
    S.view = r.name;
    renderNav();
    if (r.name === 'metin') viewSection(r.sid, r.lang, r.q.get('ptr'));
    else if (r.name === 'projeler') { if (r.sid) viewProject(r.sid); else viewProjects(); }
    else if (r.name === 'gorseller') viewImages();
    else if (r.name === 'ayarlar') viewSettings();
    else if (r.name === 'yayin') viewReleases();
    else if (r.name === 'hesap') viewAccount();
    else viewHome();
    var v = $('#view'); if (v) v.focus({ preventScroll: true });
  }

  /* ------------------------------------------------------------------ özet */
  function viewHome() {
    var root = mount(h('div', null, h('h1', { text: 'Site yönetimi' }),
      h('p', { class: 'lead', text: 'Sitenin yazılarını, görsellerini ve iletişim bilgilerini buradan değiştirirsiniz. Yaptığınız değişiklikler önce taslağa kaydedilir; siz «Yayınla» deyince sitede görünür.' }), loading()));
    var tok = S.nav;
    refreshMeta().then(function () {
      if (S.nav !== tok) return;
      var s = S.sum;
      clear(root);
      root.appendChild(h('h1', { text: 'Site yönetimi' }));
      root.appendChild(h('p', { class: 'lead', text: 'Sitenin yazılarını, görsellerini ve iletişim bilgilerini buradan değiştirirsiniz. Yaptığınız değişiklikler önce taslağa kaydedilir; siz «Yayınla» deyince sitede görünür.' }));
      var st = h('div', { class: 'card' }, h('h2', { text: 'Yayın durumu' }));
      if (s.live && s.current) {
        st.appendChild(h('p', null, 'Sitede yayında olan sürüm: ', h('b', { text: fmtDate(s.current.at) }), ' · ' + s.current.pages + ' sayfa · ' + (s.current.by === 'sistem' ? 'ilk kurulum' : s.current.by) + (s.current.note && s.current.by !== 'sistem' ? ' · “' + s.current.note + '”' : '')));
      }
      if (s.dirty) st.appendChild(h('div', { class: 'callout', text: 'Yayınlanmamış değişiklikleriniz var. Siteye yansıması için «Yayınla» düğmesine basın. Önce «Önizle» ile nasıl göründüğüne bakabilirsiniz.' }));
      else st.appendChild(h('div', { class: 'callout ok', text: 'Sitede en güncel içerik yayında; bekleyen değişiklik yok.' }));
      st.appendChild(h('div', { class: 'row' },
        h('button', { class: 'btn', type: 'button', onclick: doPreview, text: 'Önizle' }),
        h('button', { class: 'btn pri', type: 'button', onclick: doPublish, text: 'Yayınla' }),
        h('a', { class: 'btn', href: s.public_url + '/', target: '_blank', rel: 'noopener', text: 'Siteyi aç ↗' })));
      root.appendChild(st);

      var rows = Object.keys(s.stale).map(function (l) {
        var first = null;
        S.menu.forEach(function (g) { g.items.forEach(function (i) { if (!first && i.stale[l] > 0) first = i; }); });
        return h('tr', null, h('td', null, h('b', { text: langName(l) })),
          h('td', null, s.stale[l] ? h('span', { class: 'badge', text: s.stale[l] + ' metin güncel değil' }) : h('span', { class: 'badge ok', text: 'Hepsi güncel' })),
          h('td', null, first ? h('a', { href: '#/metin/' + first.id + '/' + l, text: 'İlkine git →' }) : ''));
      });
      root.appendChild(h('div', { class: 'card' }, h('h2', { text: 'Çeviri durumu' }),
        h('p', { class: 'muted', text: 'Türkçe bir metni değiştirdiğinizde diğer dillerdeki karşılığı «güncel değil» olarak işaretlenir. Çeviriyi güncellemezseniz site o dilde eski çeviriyi göstermeye devam eder.' }),
        h('table', { class: 't' }, h('tbody', null, rows))));

      var tile = function (href, t, d) { return h('a', { class: 'card', href: href, style: null }, h('h2', { text: t }), h('p', { class: 'muted', text: d })); };
      root.appendChild(h('div', { class: 'grid2' },
        tile('#/metin/ana-sayfa/tr', 'Yazıları düzenle', 'Ana sayfa, ürünler, rehber yazıları ve tüm sayfa metinleri; 6 dilde.'),
        tile('#/gorseller', 'Görselleri değiştir', 'Ürün ve ana sayfa görsellerini kendi fotoğraflarınızla değiştirin.'),
        tile('#/ayarlar', 'Telefon, adres, harita', 'Bir kez değiştirin; sitedeki tüm sayfalarda güncellenir.'),
        tile('#/yayin', 'Yayın geçmişi', 'Önceki sürümlere tek tıkla geri dönün.')));
    });
  }

  /* ------------------------------------------------------------------ metin düzenleyici */
  function findItem(sid) {
    var out = null;
    S.menu.forEach(function (g) { g.items.forEach(function (i) { if (i.id === sid) out = i; }); });
    return out;
  }
  var tabsBox = null, tabsSid = null, tabsLang = null;
  function buildTabs(sid, cur) {
    var it = findItem(sid);
    return S.langs.map(function (l) {
      var n = (l.code !== 'tr' && it && it.stale[l.code]) || 0;
      return h('a', { href: '#/metin/' + sid + '/' + l.code, class: l.code === cur ? 'on' : '', 'aria-current': l.code === cur ? 'page' : null },
        l.code === 'tr' ? 'Türkçe (asıl metin)' : l.name, n ? h('span', { class: 'n', title: n + ' metin güncel değil ya da çevrilmemiş', text: n }) : null);
    });
  }
  function updateTabs() { if (tabsBox && tabsBox.isConnected) { clear(tabsBox); append(tabsBox, buildTabs(tabsSid, tabsLang)); } }

  function makeField(f, lang, sid) {
    var id = 'f' + (++uid), isTr = lang === 'tr';
    var ta = h('textarea', { id: id, lang: lang, dir: lang === 'ar' ? 'rtl' : null, maxlength: 3000, rows: 1, spellcheck: 'true' });
    ta.value = f.v;
    var st = h('span', { class: 'st', 'aria-live': 'polite' });
    var err = h('div', { class: 'err', role: 'alert', hidden: true });
    var cnt = f.soft ? h('span', { class: 'cnt' }) : null;
    var meta = h('div', { class: 'meta' });
    var extra = h('span');
    var okBtn = null;
    var box = h('div', { class: 'fld' + (f.stale ? ' stale' : ''), dataset: { ptr: f.ptr } });
    var last = f.v, busy = false, again = false, timer = null, fade = null;

    function grow() { ta.style.height = 'auto'; ta.style.height = (ta.scrollHeight + 2) + 'px'; }
    function setSt(kind, text) {
      clearTimeout(fade);
      st.className = 'st ' + kind; st.textContent = text;
      if (kind === 'ok') fade = setTimeout(function () { st.textContent = ''; }, 2600);
    }
    function showErr(m) { err.textContent = m || ''; err.hidden = !m; }
    function count() { if (cnt) { var n = ta.value.length; cnt.textContent = n + '/' + f.soft; cnt.className = 'cnt' + (n > f.soft ? ' over' : ''); cnt.title = 'Arama sonuçlarında kısaltılmaması için önerilen en çok karakter sayısı'; } }
    function setStale(on) {
      box.classList.toggle('stale', !!on);
      if (okBtn) okBtn.hidden = !on || !ta.value.trim();
      extra.textContent = '';
    }
    function showTrStale(langs) {
      clear(extra);
      if (langs && langs.length) {
        extra.appendChild(h('a', { class: 'badge', href: '#/metin/' + sid + '/' + langs[0], title: 'Bu metnin Türkçesi değişti; çevirileri gözden geçirin',
          text: 'Çeviri bekleyen: ' + langs.map(function (l) { return SHORT[l]; }).join(' ') }));
      }
    }
    function save() {
      clearTimeout(timer);
      var v = ta.value;
      if (busy) { again = true; return; }
      if (v === last) return;
      if (isTr && !v.trim() && !f.optional) { showErr('Türkçe metin boş bırakılamaz.'); setSt('bad', 'Kaydedilmedi'); return; }
      busy = true; setSt('busy', 'Kaydediliyor…'); showErr('');
      api('metin', { method: 'POST', body: { items: [{ ptr: f.ptr, lang: lang, value: v }] } }).then(function (j) {
        last = v;
        setSt('ok', 'Kaydedildi ✓');
        var w = j.warnings && j.warnings[0];
        if (w) { showErr(''); err.textContent = '⚠ ' + w.warning; err.hidden = false; err.style.color = 'var(--warn)'; } else { err.style.color = ''; }
        var r = j.results && j.results[0];
        if (r) { if (isTr) showTrStale(r.stale_langs); else setStale(r.stale); }
        refreshSoon();
      }, function (e) {
        var fe = e.data && e.data.fields && e.data.fields[0];
        showErr(fe ? fe.error : e.message); setSt('bad', 'Kaydedilemedi');
      }).then(function () { busy = false; if (again) { again = false; save(); } });
    }
    ta.addEventListener('input', function () { grow(); count(); showErr(''); err.style.color = ''; setSt('busy', 'Yazılıyor…'); clearTimeout(timer); timer = setTimeout(save, 1100); });
    ta.addEventListener('blur', save);
    ta.addEventListener('keydown', function (e) { if ((e.ctrlKey || e.metaKey) && (e.key === 's' || e.key === 'S')) { e.preventDefault(); save(); } });

    var label = h('label', { for: id }, h('span', { text: f.label }), f.where ? h('span', { class: 'w', text: f.where + ' sayfada' }) : null);
    box.appendChild(label);
    if (!isTr) box.appendChild(h('div', { class: 'ref', lang: 'tr' }, h('b', { text: 'Türkçe (asıl metin)' }), f.tr));
    box.appendChild(ta);
    if (!isTr) {
      okBtn = h('button', { type: 'button', class: 'btn sm', text: 'Çeviri doğru, güncel say', hidden: !f.stale || f.empty });
      okBtn.addEventListener('click', function () {
        api('metin/onayla', { method: 'POST', body: { lang: lang, ptrs: [f.ptr] } }).then(function () { setStale(false); refreshSoon(); toast('Çeviri güncel sayıldı.', 'ok'); }, function (e) { toast(e.message, 'bad'); });
      });
    }
    append(meta, cnt);
    if (f.stale && !isTr) meta.appendChild(h('span', { class: 'badge', text: f.empty ? 'Çevrilmemiş (Türkçe görünür)' : 'Türkçesi değişti' }));
    meta.appendChild(extra);
    if (okBtn) meta.appendChild(okBtn);
    if (isTr && f.shared) meta.appendChild(h('span', { class: 'hint', text: 'Tüm dillerde aynıdır.' }));
    if (f.optional) meta.appendChild(h('span', { class: 'hint', text: 'Boş bırakırsanız bu yazı sitede görünmez.' }));
    if (/\{\{tel\}\}/.test(f.v)) meta.appendChild(h('span', { class: 'hint', text: '{{tel}} = telefon numarası yerine geçer; silmeyin.' }));
    meta.appendChild(st);
    box.appendChild(meta); box.appendChild(err);
    if (isTr && f.stale_langs && f.stale_langs.length) showTrStale(f.stale_langs);
    count();
    S.fields.push({ dirty: function () { return ta.value !== last; }, flush: save, ta: ta, box: box });
    setTimeout(grow, 0);
    box.growNow = grow;
    return box;
  }

  function viewSection(sid, lang, hlPtr) {
    var root = mount(h('div', null, loading())), tok = S.nav;
    api('bolum/' + encodeURIComponent(sid) + '?lang=' + encodeURIComponent(lang)).then(function (d) {
      if (S.nav !== tok) return;
      clear(root);
      tabsSid = sid; tabsLang = lang;
      root.appendChild(h('p', { class: 'muted', text: d.menu }));
      root.appendChild(h('h1', { text: d.title }));
      tabsBox = h('div', { class: 'tabs', role: 'navigation', 'aria-label': 'Dil' }, buildTabs(sid, lang));
      root.appendChild(tabsBox);
      if (lang === 'tr') {
        root.appendChild(h('p', { class: 'lead', text: 'Yazdıkça otomatik kaydedilir. Değişiklikler «Yayınla» deyince sitede görünür.' }));
      } else {
        var bar = h('div', { class: 'row' });
        var only = h('input', { type: 'checkbox', id: 'onlyStale' });
        bar.appendChild(h('label', { for: 'onlyStale', class: 'row' }, only, 'Yalnızca güncel olmayanları göster'));
        if (d.stale) {
          bar.appendChild(h('button', { type: 'button', class: 'btn sm', text: 'Bu bölümün tüm çevirilerini güncel say', onclick: function () {
            confirmBox('Çeviriler güncel sayılsın mı?', 'Bu bölümde ' + langName(lang) + ' dilinde dolu olan tüm metinler, Türkçesi değişmiş olsa bile “güncel” olarak işaretlenir. Çevirileri gözden geçirdiyseniz devam edin.', 'Güncel say').then(function (ok) {
              if (!ok) return;
              api('metin/onayla', { method: 'POST', body: { lang: lang, section: sid } }).then(function (j) { toast(j.marked + ' çeviri güncel sayıldı.', 'ok'); refreshMeta(); if (S.nav === tok) render(); }, function (e) { toast(e.message, 'bad'); });
            });
          } }));
        }
        root.appendChild(h('p', { class: 'lead', text: langName(lang) + ' çevirileri. Üstte Türkçe asıl metin görünür; altına çeviriyi yazın. Boş bırakırsanız sitede o metin Türkçe görünür.' }));
        root.appendChild(bar);
        only.addEventListener('change', function () { root.classList.toggle('only-stale', only.checked); root.querySelectorAll('.fld').forEach(function (x) { x.hidden = only.checked && !x.classList.contains('stale'); }); });
      }
      var target = null;
      d.groups.forEach(function (g) {
        var grp = h('section', { class: 'grp' }, h('h2', { text: g.title }));
        g.fields.forEach(function (f) { var b = makeField(f, lang, sid); if (hlPtr && f.ptr === hlPtr) target = b; grp.appendChild(b); });
        root.appendChild(grp);
      });
      if (!d.groups.length) root.appendChild(h('p', { class: 'muted', text: 'Bu bölümde çevrilecek metin yok.' }));
      root.querySelectorAll('.fld').forEach(function (x) { if (x.growNow) x.growNow(); });
      if (target) {
        target.classList.add('hl');
        target.scrollIntoView({ block: 'center' });
        var t = target.querySelector('textarea'); if (t) t.focus({ preventScroll: true });
        setTimeout(function () { target.classList.remove('hl'); }, 3500);
      }
    }, function (e) { clear(root); root.appendChild(h('div', { class: 'callout bad', text: e.message })); });
  }

  /* ------------------------------------------------------------------ görseller */
  function viewImages() {
    var root = mount(h('div', null, loading())), tok = S.nav;
    api('gorseller').then(function (d) {
      if (S.nav !== tok) return;
      clear(root);
      root.appendChild(h('h1', { text: 'Görseller' }));
      root.appendChild(h('p', { class: 'lead', text: 'Ürün ve ana sayfa görselleri temsilidir (proje fotoğrafları için soldaki «Projeler» bölümüne bakın). Kendi fotoğraflarınızı yükleyerek değiştirebilirsiniz; görsel alanın oranına göre kırpılır, istediğiniz bölgeyi odak olarak seçebilirsiniz. Yüklediğiniz görsel «Yayınla» deyince sitede görünür.' }));
      var hide = h('input', { type: 'checkbox', id: 'hideAll', checked: d.hide_all ? true : null });
      hide.checked = !!d.hide_all;
      hide.addEventListener('change', function () {
        api('gorsel-etiket', { method: 'POST', body: { hide_all: hide.checked } }).then(function () { toast(hide.checked ? '«Temsili görsel» etiketleri gizlendi.' : '«Temsili görsel» etiketleri gösteriliyor.', 'ok'); refreshSoon(); }, function (e) { hide.checked = !hide.checked; toast(e.message, 'bad'); });
      });
      root.appendChild(h('div', { class: 'card' }, h('label', { for: 'hideAll', class: 'row' }, hide, h('span', null, h('b', { text: 'Tüm görsellerdeki «Temsili görsel» etiketini gizle' }), h('br'), h('span', { class: 'muted', text: 'Hepsini gerçek fotoğraflarla değiştirdiyseniz bunu işaretleyin. Tek tek de ayarlayabilirsiniz.' })))));
      var grid = h('div', { class: 'imgs' });
      d.items.forEach(function (it) { grid.appendChild(imageCard(it)); });
      root.appendChild(grid);
    }, function (e) { clear(root); root.appendChild(h('div', { class: 'callout bad', text: e.message })); });
  }
  function imageCard(it) {
    var fid = 'file' + (++uid), tok = S.nav;
    var img = h('img', { src: BASE + '/api/gorsel-dosya/' + it.name + '?w=480&v=' + it.v, alt: it.label, loading: 'lazy', width: it.w, height: it.h });
    var file = h('input', { type: 'file', id: fid, class: 'sr', accept: 'image/jpeg,image/png,image/webp' });
    file.addEventListener('change', function () { if (file.files && file.files[0]) openCropper(it, file.files[0]); file.value = ''; });
    var real = h('input', { type: 'checkbox', id: fid + 'r' });
    real.checked = !!it.real;
    real.addEventListener('change', function () {
      api('gorsel/' + it.name + '/ayar', { method: 'POST', body: { real: real.checked } }).then(function () { refreshSoon(); }, function (e) { real.checked = !real.checked; toast(e.message, 'bad'); });
    });
    var acts = h('div', { class: 'acts' }, h('label', { class: 'btn sm pri', for: fid, tabindex: '0', role: 'button', text: 'Değiştir…' }));
    if (it.custom) acts.appendChild(h('button', { type: 'button', class: 'btn sm', text: 'Orijinale dön', onclick: function () {
      confirmBox('Orijinal görsele dönülsün mü?', 'Yüklediğiniz görsel bu alandan kaldırılır ve ilk görsel geri gelir.', 'Orijinale dön').then(function (ok) {
        if (ok) api('gorsel/' + it.name + '/sifirla', { method: 'POST', body: {} }).then(function () { toast('Orijinal görsel geri yüklendi.', 'ok'); refreshSoon(); if (S.nav === tok) viewImages(); }, function (e) { toast(e.message, 'bad'); });
      });
    } }));
    var lab = acts.querySelector('label');
    lab.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); file.click(); } });
    return h('div', { class: 'ic' },
      h('div', { class: 'pic' + (it.hero ? ' hero' : '') }, img, it.custom ? h('span', { class: 'badge ok', text: 'Sizin yüklediğiniz' }) : null),
      h('div', { class: 'bd' }, h('h3', { text: it.label }), h('div', { class: 'sub', text: it.hint + ' · ' + it.w + '×' + it.h + ' px' }),
        h('label', { class: 'chk', for: fid + 'r' }, real, h('span', { text: 'Gerçek fotoğraf (bu görselde «Temsili görsel» etiketi görünmesin)' })),
        file, acts));
  }

  function prepareFile(file) {
    return new Promise(function (res, rej) {
      var url = URL.createObjectURL(file), im = new Image();
      im.onerror = function () { URL.revokeObjectURL(url); rej(new Error('Bu dosya görsel olarak açılamadı. JPG, PNG ya da WebP kullanın (iPhone’da “En Uyumlu” biçimini seçin).')); };
      im.onload = function () {
        var w = im.naturalWidth, hh = im.naturalHeight, big = file.size > 9 * 1024 * 1024 || Math.max(w, hh) > 4600;
        if (!big) { res({ blob: file, url: url, im: im }); return; }
        var sc = Math.min(1, 4000 / Math.max(w, hh)), c = document.createElement('canvas');
        c.width = Math.round(w * sc); c.height = Math.round(hh * sc);
        c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
        c.toBlob(function (b) {
          URL.revokeObjectURL(url);
          if (!b) { rej(new Error('Görsel küçültülemedi.')); return; }
          var u2 = URL.createObjectURL(b), i2 = new Image();
          i2.onload = function () { res({ blob: b, url: u2, im: i2 }); };
          i2.onerror = function () { rej(new Error('Görsel işlenemedi.')); };
          i2.src = u2;
        }, 'image/jpeg', 0.92);
      };
      im.src = url;
    });
  }
  function openCropper(it, file) {
    var tok = S.nav;
    prepareFile(file).then(function (p) {
      var im = p.im, sw = im.naturalWidth, sh = im.naturalHeight, W = it.w, H = it.h;
      var fx = 0.5, fy = 0.5;
      var win = h('div', { class: 'win' });
      var srcBox = h('div', { class: 'src', title: 'Görselin önemli kısmına tıklayın ya da sürükleyin' }, im, win);
      var cv = h('canvas', { width: 640, height: Math.round(640 * H / W), 'aria-label': 'Kırpılmış önizleme' });
      var info = h('p', { class: 'muted' });
      var scale = Math.max(W / sw, H / sh), ww = W / scale, wh = H / scale;
      if (sw < W * 0.75 || sh < H * 0.75) info.textContent = 'Uyarı: görsel önerilen boyuttan küçük (' + W + '×' + H + '); büyük ekranlarda bulanık görünebilir.';
      function draw() {
        var left = Math.min(Math.max(0, fx * sw - ww / 2), sw - ww), top = Math.min(Math.max(0, fy * sh - wh / 2), sh - wh);
        win.style.left = (left / sw * 100) + '%'; win.style.top = (top / sh * 100) + '%';
        win.style.width = (ww / sw * 100) + '%'; win.style.height = (wh / sh * 100) + '%';
        var ctx = cv.getContext('2d'); ctx.clearRect(0, 0, cv.width, cv.height);
        ctx.drawImage(im, left, top, ww, wh, 0, 0, cv.width, cv.height);
      }
      function setFromEvent(e) {
        var r = im.getBoundingClientRect();
        fx = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)); fy = Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)); draw();
      }
      var down = false;
      srcBox.addEventListener('pointerdown', function (e) { down = true; if (srcBox.setPointerCapture) srcBox.setPointerCapture(e.pointerId); setFromEvent(e); e.preventDefault(); });
      srcBox.addEventListener('pointermove', function (e) { if (down) setFromEvent(e); });
      srcBox.addEventListener('pointerup', function () { down = false; });
      srcBox.addEventListener('pointercancel', function () { down = false; });
      var body = h('div', null,
        h('p', { class: 'muted', text: it.label + ' · ' + W + '×' + H + ' px. Aydınlık çerçeve sitede görünecek bölgedir; çerçeveyi taşımak için görsele tıklayın.' }),
        h('div', { class: 'crop' }, srcBox, h('div', null, h('b', { text: 'Sitede böyle görünecek' }), cv)), info);
      var m = modal({
        title: 'Görseli yerleştir', body: body, wide: true, sticky: true,
        buttons: [
          { text: 'Vazgeç', run: function () { URL.revokeObjectURL(p.url); } },
          { text: 'Bu görseli kullan', kind: 'pri', busy: 'Yükleniyor…', run: function () {
            return api('gorsel/' + it.name + '?fx=' + fx.toFixed(4) + '&fy=' + fy.toFixed(4), { method: 'POST', raw: p.blob }).then(function (j) {
              URL.revokeObjectURL(p.url);
              toast('Görsel yüklendi. Sitede görünmesi için «Yayınla» deyin.', 'ok');
              if (j.warning) toast(j.warning, 'bad');
              refreshSoon(); if (S.nav === tok) viewImages();
            });
          } }]
      });
      if (im.complete) draw(); else im.addEventListener('load', draw);
      draw();
    }, function (e) { toast(e.message, 'bad'); });
  }

  /* ------------------------------------------------------------------ projeler */
  function viewProjects() {
    var root = mount(h('div', null, loading())), tok = S.nav;
    api('projeler').then(function (d) {
      if (S.nav !== tok) return;
      var items = d.items.slice();
      var list = h('div', { class: 'pj-list' });
      var info = h('p', { class: 'muted' });
      function persistOrder() {
        return api('projeler/sira', { method: 'POST', body: { order: items.map(function (x) { return x.id; }) } }).then(function () { refreshSoon(); }, function (e) { toast(e.message, 'bad'); if (S.nav === tok) viewProjects(); });
      }
      function move(i, dir) {
        var j = i + dir;
        if (j < 0 || j >= items.length) return;
        var x = items.splice(i, 1)[0]; items.splice(j, 0, x);
        draw(); persistOrder();
      }
      function remove(p) {
        confirmBox('«' + p.title.tr + '» projesi silinsin mi?',
          'Projenin ' + p.photos.length + ' fotoğrafı da silinir ve bu geri alınamaz. Sitede, «Yayınla» dediğinizde kalkar. Yalnızca sitenin ziyaretçiye görünen hâlinden kalkar; eski yayınlara «Yayın geçmişi»nden dönülürse proje geri gelir.',
          'Projeyi sil', 'bad').then(function (ok) {
          if (!ok) return;
          api('proje/' + p.id + '/sil', { method: 'POST', body: {} }).then(function () {
            items = items.filter(function (x) { return x.id !== p.id; });
            toast('Proje silindi. Sitede kalkması için «Yayınla» deyin.', 'ok'); refreshSoon(); draw();
          }, function (e) { toast(e.message, 'bad'); });
        });
      }
      function row(p, i) {
        var cover = h('div', { class: 'pjc' });
        if (p.photos.length) cover.appendChild(h('img', { src: BASE + '/api/proje-foto/' + p.photos[0].f + '?t=1', alt: '', loading: 'lazy', width: p.photos[0].w, height: p.photos[0].h }));
        else cover.appendChild(h('span', { class: 'muted', text: 'Fotoğraf yok' }));
        var st = p.photos.length ? h('span', { class: 'badge ok', text: 'Sitede görünür' }) : h('span', { class: 'badge', text: 'Fotoğraf eklenene kadar sitede görünmez' });
        return h('div', { class: 'pj-row' }, cover,
          h('div', { class: 'bd' }, h('h3', null, h('span', { class: 'pj-n', text: ('0' + (i + 1)).slice(-2) }), p.title.tr),
            h('div', { class: 'sub', text: p.photos.length + ' fotoğraf' }), st),
          h('div', { class: 'acts' },
            h('a', { class: 'btn sm pri', href: '#/projeler/' + p.id, text: 'Aç ve düzenle' }),
            h('button', { type: 'button', class: 'btn sm', 'aria-label': 'Yukarı taşı', title: 'Yukarı taşı', text: '↑', disabled: i === 0 ? true : null, onclick: function () { move(i, -1); } }),
            h('button', { type: 'button', class: 'btn sm', 'aria-label': 'Aşağı taşı', title: 'Aşağı taşı', text: '↓', disabled: i === items.length - 1 ? true : null, onclick: function () { move(i, 1); } }),
            h('button', { type: 'button', class: 'btn sm bad', text: 'Sil', onclick: function () { remove(p); } })));
      }
      function draw() {
        clear(list);
        if (!items.length) list.appendChild(h('div', { class: 'callout', text: 'Henüz proje yok. «Yeni proje» ile ilk projeyi ekleyin; sitede «Projeler» sayfası bu durumda boş görünür.' }));
        items.forEach(function (p, i) { list.appendChild(row(p, i)); });
        var total = items.reduce(function (a, p) { return a + p.photos.length; }, 0);
        info.textContent = items.length + ' / ' + d.limits.projects + ' proje · ' + total + ' / ' + d.limits.total + ' fotoğraf';
      }
      function newProject() {
        var inp = h('input', { type: 'text', id: 'np_t', maxlength: '80', autocomplete: 'off' });
        var m = modal({
          title: 'Yeni proje',
          body: h('div', { class: 'form' }, h('div', null, h('label', { for: 'np_t', text: 'Proje adı (Türkçe)' }), inp,
            h('div', { class: 'help', text: 'Örn. «Cam Balkon ve Giydirme Cephe». Diğer dillerdeki adları projeyi açınca yazabilirsiniz; yazmazsanız her dilde Türkçe ad görünür.' }))),
          buttons: [{ text: 'Vazgeç' }, { text: 'Oluştur', kind: 'pri', busy: 'Oluşturuluyor…', run: function () {
            return api('projeler', { method: 'POST', body: { title: { tr: inp.value } } }).then(function (j) {
              toast('Proje oluşturuldu. Şimdi fotoğraflarını ekleyin.', 'ok'); refreshSoon(); location.hash = '#/projeler/' + j.id;
            }, function (e) {
              var fs = e.data && e.data.fields;
              if (fs && fs.tr) throw new Error(fs.tr);
              throw e;
            });
          } }]
        });
        inp.addEventListener('keydown', function (ev) {
          if (ev.key === 'Enter') { ev.preventDefault(); var b = inp.closest('.modal').querySelector('footer button:last-child'); if (b && !b.disabled) b.click(); }
        });
      }
      clear(root);
      root.appendChild(h('h1', { text: 'Projeler' }));
      root.appendChild(h('p', { class: 'lead', text: 'Sitedeki «Projeler» sayfasında her proje ayrı bir kart olarak görünür; karta tıklayan ziyaretçi o projenin fotoğraflarını görür. Kartlar aşağıdaki sırayla dizilir. Fotoğrafı olmayan proje sitede görünmez. Yaptığınız değişiklikler «Yayınla» deyince sitede görünür.' }));
      root.appendChild(h('div', { class: 'row pj-top' }, h('button', { type: 'button', class: 'btn pri', text: '＋ Yeni proje', onclick: newProject }), info));
      root.appendChild(list);
      draw();
    }, function (e) { clear(root); root.appendChild(h('div', { class: 'callout bad', text: e.message })); });
  }

  function viewProject(id) {
    var root = mount(h('div', null, loading())), tok = S.nav;
    api('projeler').then(function (d) {
      if (S.nav !== tok) return;
      var p = d.items.filter(function (x) { return String(x.id) === String(id); })[0];
      clear(root);
      if (!p) {
        root.appendChild(h('div', { class: 'callout bad', text: 'Bu proje bulunamadı (silinmiş olabilir).' }));
        root.appendChild(h('a', { class: 'btn', href: '#/projeler', text: 'Tüm projelere dön' }));
        return;
      }
      root.appendChild(h('p', null, h('a', { href: '#/projeler', text: '← Tüm projeler' })));
      var title = h('h1', { text: p.title.tr });
      root.appendChild(title);

      /* ad */
      var fields = {};
      var form = h('form', { class: 'form card', novalidate: true }, h('h2', { text: 'Proje adı' }));
      var cnt = h('span', { class: 'muted' });
      var more = h('details', { class: 'pj-langs' }, h('summary', null, 'Diğer dillerdeki adlar (isteğe bağlı) ', cnt));
      function countFilled() {
        var n = 0, tot = 0;
        Object.keys(fields).forEach(function (k) { if (k !== 'tr') { tot++; if (fields[k].el.value.trim()) n++; } });
        cnt.textContent = '· ' + n + ' / ' + tot + ' dolu';
      }
      d.langs.forEach(function (l) {
        var el = h('input', { id: 'pt_' + l.code, type: 'text', maxlength: '80', autocomplete: 'off', lang: l.code, dir: l.code === 'ar' ? 'rtl' : null });
        el.value = p.title[l.code] || '';
        fields[l.code] = { el: el, fe: h('div', { class: 'fe', hidden: true }) };
        var box = h('div', null, h('label', { for: 'pt_' + l.code, text: l.name + (l.code === 'tr' ? ' (zorunlu)' : ' (isteğe bağlı)') }), el, fields[l.code].fe);
        (l.code === 'tr' ? form : more).appendChild(box);
      });
      more.appendChild(h('div', { class: 'help', text: 'Boş bıraktığınız dilde sitede Türkçe ad görünür. Çeviriyi sizin yazmanız gerekmez, ancak yazarsanız o dili okuyan ziyaretçiler için daha doğru olur.' }));
      form.appendChild(more);
      countFilled();
      form.appendChild(h('div', { class: 'row' }, h('button', { class: 'btn pri', type: 'submit', text: 'Adı kaydet' })));
      form.addEventListener('submit', function (ev) {
        ev.preventDefault();
        Object.keys(fields).forEach(function (k) { fields[k].fe.hidden = true; });
        var t = {}; Object.keys(fields).forEach(function (k) { t[k] = fields[k].el.value; });
        api('proje/' + p.id, { method: 'POST', body: { title: t } }).then(function () {
          title.textContent = t.tr.replace(/\s+/g, ' ').trim();
          countFilled();
          toast('Kaydedildi. Sitede görünmesi için «Yayınla» deyin.', 'ok'); refreshSoon();
        }, function (e) {
          var fs = e.data && e.data.fields;
          if (fs && !Array.isArray(fs)) Object.keys(fs).forEach(function (k) {
            if (fields[k]) { fields[k].fe.textContent = fs[k]; fields[k].fe.hidden = false; if (k !== 'tr') more.open = true; }
          });
          toast(e.message, 'bad');
        });
      });
      root.appendChild(form);

      /* fotoğraflar */
      var photos = p.photos.slice(), busy = false, statusEl = h('span', { class: 'muted', role: 'status' });
      var card = h('div', { class: 'card' });
      root.appendChild(card);
      function reorder(from, to) {
        var arr = photos.slice(), x = arr.splice(from, 1)[0];
        arr.splice(to, 0, x);
        api('proje/' + p.id + '/foto-sira', { method: 'POST', body: { order: arr.map(function (q) { return q.f; }) } }).then(function () {
          photos = arr; drawPhotos(); refreshSoon();
        }, function (e) { toast(e.message, 'bad'); });
      }
      function removePhoto(i) {
        var ph = photos[i];
        confirmBox('Fotoğraf silinsin mi?', 'Bu fotoğraf projeden kaldırılır ve geri alınamaz. Sitede, «Yayınla» dediğinizde kalkar.', 'Sil', 'bad').then(function (ok) {
          if (!ok) return;
          api('proje/' + p.id + '/foto/' + ph.f + '/sil', { method: 'POST', body: {} }).then(function () {
            photos = photos.filter(function (q) { return q.f !== ph.f; });
            toast('Fotoğraf silindi. Sitede kalkması için «Yayınla» deyin.', 'ok'); refreshSoon(); drawPhotos();
          }, function (e) { toast(e.message, 'bad'); });
        });
      }
      function upload(files) {
        if (busy) return;
        busy = true; drawPhotos();
        var i = 0, okN = 0;
        (function next() {
          if (i >= files.length || S.nav !== tok) {
            busy = false; statusEl.textContent = '';
            if (S.nav === tok) drawPhotos();
            if (okN) { toast(okN + ' fotoğraf yüklendi. Sitede görünmesi için «Yayınla» deyin.', 'ok'); refreshSoon(); }
            return;
          }
          var f = files[i++];
          statusEl.textContent = 'Yükleniyor… (' + i + '/' + files.length + ')';
          prepareFile(f).then(function (pr) {
            return api('proje/' + p.id + '/foto', { method: 'POST', raw: pr.blob }).then(function (j) {
              URL.revokeObjectURL(pr.url); photos.push(j.photo); okN++;
              if (j.warning) toast(f.name + ': ' + j.warning, 'bad');
            }, function (e) { URL.revokeObjectURL(pr.url); throw e; });
          }).then(next, function (e) {
            toast(f.name + ': ' + e.message, 'bad');
            if (e.status === 409) i = files.length;                      // sınıra ulaşıldı: kalanları deneme
            next();
          });
        })();
      }
      function tile(ph, i) {
        var n = photos.length;
        function mv(label, aria, dis, fn) { return h('button', { type: 'button', class: 'btn sm', text: label, 'aria-label': aria, title: aria, disabled: dis ? true : null, onclick: fn }); }
        return h('div', { class: 'ic pj-ph' },
          h('div', { class: 'pic' }, h('img', { src: BASE + '/api/proje-foto/' + ph.f + '?t=1', alt: (i + 1) + '. fotoğraf', loading: 'lazy', width: ph.w, height: ph.h }),
            i === 0 ? h('span', { class: 'badge ok', text: 'Kapak' }) : null),
          h('div', { class: 'bd' }, h('div', { class: 'sub', text: (i + 1) + '. fotoğraf · ' + ph.w + '×' + ph.h + ' px' }),
            h('div', { class: 'acts' },
              mv('←', 'Öne al', i === 0, function () { reorder(i, i - 1); }),
              mv('→', 'Sona al', i === n - 1, function () { reorder(i, i + 1); }),
              i === 0 ? null : h('button', { type: 'button', class: 'btn sm', text: 'Kapak yap', onclick: function () { reorder(i, 0); } }),
              h('button', { type: 'button', class: 'btn sm bad', text: 'Sil', onclick: function () { removePhoto(i); } }))));
      }
      function drawPhotos() {
        clear(card);
        card.appendChild(h('h2', { text: 'Fotoğraflar (' + photos.length + ')' }));
        card.appendChild(h('p', { class: 'muted', text: 'İlk fotoğraf projenin kartında kapak olarak görünür; ziyaretçi bir fotoğrafa tıklayınca büyütür. Dikey ya da yatay olabilir. En iyi sonuç için uzun kenarı en az 1400 px olan fotoğraflar yükleyin; telefonla çekilmiş orijinal fotoğraflar uygundur. Birden çok fotoğrafı aynı anda seçebilirsiniz; hepsi otomatik küçültülür ve optimize edilir.' }));
        if (!photos.length) card.appendChild(h('div', { class: 'callout', text: 'Bu projede henüz fotoğraf yok; fotoğraf ekleyene kadar sitede görünmez.' }));
        var fid = 'pf' + (++uid);
        var file = h('input', { type: 'file', id: fid, class: 'sr', accept: 'image/jpeg,image/png,image/webp', multiple: true, disabled: busy ? true : null });
        var lab = h('label', { class: 'btn pri', for: fid, tabindex: busy ? '-1' : '0', role: 'button', 'aria-disabled': busy ? 'true' : null, text: busy ? 'Yükleniyor…' : '＋ Fotoğraf ekle…' });
        lab.addEventListener('keydown', function (e) { if ((e.key === 'Enter' || e.key === ' ') && !busy) { e.preventDefault(); file.click(); } });
        file.addEventListener('change', function () { var fl = Array.prototype.slice.call(file.files || []); file.value = ''; if (fl.length) upload(fl); });
        card.appendChild(h('div', { class: 'row pj-top' }, lab, file, statusEl));
        if (photos.length) {
          var grid = h('div', { class: 'imgs pj-grid' });
          photos.forEach(function (ph, i) { grid.appendChild(tile(ph, i)); });
          card.appendChild(grid);
        }
      }
      drawPhotos();
      root.appendChild(h('p', { class: 'muted', text: 'Sitedeki görünümü kontrol etmek için üstteki «Önizle» düğmesini kullanabilirsiniz.' }));
    }, function (e) { clear(root); root.appendChild(h('div', { class: 'callout bad', text: e.message })); });
  }

  /* ------------------------------------------------------------------ ayarlar */
  function viewSettings() {
    var root = mount(h('div', null, loading())), tok = S.nav;
    api('ayarlar').then(function (d) {
      if (S.nav !== tok) return;
      clear(root);
      root.appendChild(h('h1', { text: 'Telefon, adres ve harita' }));
      root.appendChild(h('p', { class: 'lead', text: 'Burada yazdığınız bilgiler sitedeki tüm sayfalarda (üst bilgi, alt bilgi, iletişim sayfası, arama ve WhatsApp düğmeleri) 6 dilde birden güncellenir.' }));
      var fields = {};
      function inp(key, label, val, help, type, tag) {
        var el = tag === 'textarea' ? h('textarea', { id: 's_' + key, rows: 2 }) : h('input', { id: 's_' + key, type: type || 'text' });
        el.value = val || '';
        fields[key] = { el: el, fe: h('div', { class: 'fe', hidden: true }) };
        return h('div', null, h('label', { for: 's_' + key, text: label }), el, help ? h('div', { class: 'help', text: help }) : null, fields[key].fe);
      }
      var form = h('form', { class: 'form card', novalidate: true },
        inp('phone', 'Telefon', d.phone, 'Örn. 0541 264 35 50 ya da +90 541 264 35 50. Uluslararası biçim otomatik üretilir.', 'tel'),
        inp('wa_number', 'WhatsApp numarası', d.wa_number, 'Ülke koduyla, yalnızca rakam (örn. 905412643550). Boş bırakırsanız telefon numarası kullanılır.'),
        inp('address', 'Adres', d.address, 'Sitenin altında ve iletişim sayfasında görünür (dil sonekleri otomatik eklenir).', 'text', 'textarea'),
        inp('maps', 'Google Haritalar bağlantısı', d.maps, 'Google Haritalar’da konumu açıp «Paylaş» ile aldığınız bağlantıyı yapıştırın (https://maps.app.goo.gl/… ya da https://www.google.com/maps/…).', 'url'),
        h('div', { class: 'row' }, h('button', { class: 'btn pri', type: 'submit', text: 'Kaydet' }), h('span', { class: 'muted', id: 'sst' })));
      form.addEventListener('submit', function (ev) {
        ev.preventDefault();
        Object.keys(fields).forEach(function (k) { fields[k].fe.hidden = true; });
        var body = {}; Object.keys(fields).forEach(function (k) { body[k] = fields[k].el.value; });
        api('ayarlar', { method: 'POST', body: body }).then(function (j) {
          fields.phone.el.value = j.phone; fields.wa_number.el.value = j.wa_number;
          toast('Kaydedildi. Sitede görünmesi için «Yayınla» deyin.', 'ok'); refreshSoon();
        }, function (e) {
          var fs = e.data && e.data.fields;
          if (fs && !Array.isArray(fs)) Object.keys(fs).forEach(function (k) { if (fields[k]) { fields[k].fe.textContent = fs[k]; fields[k].fe.hidden = false; } });
          toast(e.message, 'bad');
        });
      });
      root.appendChild(form);
    }, function (e) { clear(root); root.appendChild(h('div', { class: 'callout bad', text: e.message })); });
  }

  /* ------------------------------------------------------------------ yayın geçmişi */
  function viewReleases() {
    var root = mount(h('div', null, loading())), tok = S.nav;
    api('surumler').then(function (d) {
      if (S.nav !== tok) return;
      clear(root);
      root.appendChild(h('h1', { text: 'Yayın geçmişi' }));
      root.appendChild(h('p', { class: 'lead', text: 'Her yayın ayrı bir sürüm olarak saklanır (son 15 sürüm). Bir şey ters giderse önceki sürüme saniyeler içinde dönebilirsiniz.' }));
      var rows = d.items.map(function (r) {
        var what = r.kind === 'baslangic' ? 'İlk kurulum' : (r.note || '—');
        return h('tr', null, h('td', { text: fmtDate(r.at) }), h('td', { text: r.by === 'sistem' ? 'Sistem' : r.by }), h('td', { text: what }), h('td', { text: r.pages + '' }),
          h('td', null, r.current ? h('span', { class: 'badge ok', text: 'Yayında' }) : h('button', { class: 'btn sm', type: 'button', text: 'Bu sürüme dön', onclick: function () { doRollback(r); } })));
      });
      root.appendChild(h('div', { class: 'card' }, h('table', { class: 't' },
        h('thead', null, h('tr', null, ['Tarih', 'Yayınlayan', 'Not', 'Sayfa', ''].map(function (t) { return h('th', { text: t }); }))), h('tbody', null, rows))));
    }, function (e) { clear(root); root.appendChild(h('div', { class: 'callout bad', text: e.message })); });
  }
  function doRollback(r) {
    var dirty = S.sum && S.sum.dirty, tok = S.nav;
    var body = [h('p', { text: fmtDate(r.at) + ' tarihli sürüme dönülecek. Site hemen o hâline geri gelir ve taslağınız da o sürümün içeriğiyle değiştirilir.' })];
    if (dirty) body.push(h('div', { class: 'callout bad', text: 'Yayınlanmamış değişiklikleriniz var; geri dönerseniz bunlar silinir. İsterseniz önce «Hesap ve yedek» sayfasından yedek indirin.' }));
    confirmBox('Önceki sürüme dönülsün mü?', body, 'Bu sürüme dön', 'dark').then(function (ok) {
      if (!ok) return;
      api('geri-al', { method: 'POST', body: { id: r.id } }).then(function () { toast('Önceki sürüme dönüldü.', 'ok'); return refreshMeta(); }).then(function () { if (S.nav === tok) render(); }, function (e) { toast(e.message, 'bad'); });
    });
  }

  /* ------------------------------------------------------------------ hesap ve yedek */
  function viewAccount() {
    var root = mount(h('div', null, h('h1', { text: 'Hesap ve yedek' }), h('p', { class: 'lead', text: 'Giriş yapan: ' + S.user })));
    var f = h('form', { class: 'form card', novalidate: true }, h('h2', { text: 'Parolayı değiştir' }),
      h('div', null, h('label', { for: 'pw0', text: 'Mevcut parola' }), h('input', { id: 'pw0', type: 'password', autocomplete: 'current-password' })),
      h('div', null, h('label', { for: 'pw1', text: 'Yeni parola' }), h('input', { id: 'pw1', type: 'password', autocomplete: 'new-password' }), h('div', { class: 'help', text: 'En az 10 karakter. Diğer cihazlardaki oturumlar kapanır.' })),
      h('div', null, h('label', { for: 'pw2', text: 'Yeni parola (tekrar)' }), h('input', { id: 'pw2', type: 'password', autocomplete: 'new-password' })),
      h('div', { class: 'fe', id: 'pwe', hidden: true }), h('div', null, h('button', { class: 'btn pri', type: 'submit', text: 'Parolayı değiştir' })));
    f.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var e0 = $('#pwe'); e0.hidden = true;
      var a = $('#pw0').value, b = $('#pw1').value, c = $('#pw2').value;
      var bad = !a ? 'Mevcut parolayı yazın.' : (b.length < 10 ? 'Yeni parola en az 10 karakter olmalı.' : (b !== c ? 'Yeni parolalar aynı değil.' : ''));
      if (bad) { e0.textContent = bad; e0.hidden = false; return; }
      api('sifre', { method: 'POST', body: { current: a, new: b } }).then(function () { f.reset(); toast('Parola değiştirildi.', 'ok'); }, function (e) { e0.textContent = e.message; e0.hidden = false; });
    });
    root.appendChild(f);
    root.appendChild(h('div', { class: 'card' }, h('h2', { text: 'Yedek' }),
      h('p', { class: 'muted', text: 'Tüm yazıları, ayarları ve yüklediğiniz görselleri tek bir ZIP dosyası olarak indirin. Büyük bir değişiklikten önce yedek almanız önerilir.' }),
      h('a', { class: 'btn', href: BASE + '/api/yedek', text: 'Yedeği indir (ZIP)' })));
    root.appendChild(h('div', { class: 'card' }, h('h2', { text: 'Oturumlar' }),
      h('p', { class: 'muted', text: 'Başka bir cihazda oturumunuzu açık unuttuysanız tüm oturumları kapatabilirsiniz (siz de yeniden giriş yaparsınız).' }),
      h('button', { class: 'btn bad', type: 'button', text: 'Tüm oturumları kapat', onclick: function () {
        api('cikis-hepsi', { method: 'POST', body: {} }).then(function () { location.href = BASE + '/giris'; }, function (e) { toast(e.message, 'bad'); });
      } })));
    var logBox = h('div');
    root.appendChild(h('div', { class: 'card' }, h('h2', { text: 'Etkinlik günlüğü' }),
      h('p', { class: 'muted', text: 'Panelde kimin ne zaman ne yaptığının kaydı (son 100 işlem).' }),
      h('button', { class: 'btn', type: 'button', text: 'Günlüğü göster', onclick: function (ev) {
        var btn = ev.currentTarget; btn.disabled = true;
        api('gunluk').then(function (d) {
          clear(logBox);
          logBox.appendChild(h('table', { class: 't' }, h('thead', null, h('tr', null, ['Tarih', 'Kullanıcı', 'İşlem', 'Ayrıntı', 'IP'].map(function (t) { return h('th', { text: t }); }))),
            h('tbody', null, d.items.map(function (x) { return h('tr', null, h('td', { text: fmtDate(x.t) }), h('td', { text: x.u }), h('td', { text: x.a }), h('td', { text: x.d }), h('td', { text: x.ip })); }))));
          btn.disabled = false;
        }, function (e) { toast(e.message, 'bad'); btn.disabled = false; });
      } }), logBox));
  }

  /* ------------------------------------------------------------------ önizleme ve yayın */
  function doPreview() {
    var w = null;
    try { w = window.open('', '_blank'); if (w) { w.document.title = 'Önizleme'; w.document.body.textContent = 'Önizleme hazırlanıyor…'; } } catch (e) { w = null; }
    toast('Önizleme hazırlanıyor…');
    whenSaved().then(function () { return api('onizle', { method: 'POST', body: {} }); }).then(function (j) {
      if (w && !w.closed) { w.location.href = j.url; return; }
      modal({ title: 'Önizleme hazır', body: h('p', null, h('a', { href: j.url, target: '_blank', rel: 'noopener', text: 'Önizlemeyi yeni sekmede aç ↗' })), buttons: [{ text: 'Kapat' }] });
    }).catch(function (e) {
      if (w && !w.closed) w.close();
      toast(e.message + (e.data && e.data.problems ? ' ' + e.data.problems.slice(0, 2).join(' ') : ''), 'bad');
    });
  }
  function doPublish() {
    whenSaved().then(function () { return api('ozet'); }).then(function (s) {
      S.sum = s; renderChip();
      var note = h('textarea', { rows: 2, maxlength: 200, placeholder: 'Ne değiştirdiniz? (isteğe bağlı, yalnızca sizin için)', 'aria-label': 'Yayın notu' });
      var body = h('div', null);
      if (!s.dirty) body.appendChild(h('div', { class: 'callout', text: 'Yayınlanmamış bir değişiklik görünmüyor; yine de siteyi yeniden yayınlayabilirsiniz.' }));
      body.appendChild(h('p', { text: 'Taslaktaki değişiklikler siteye hemen yansır (6 dilde, ' + (s.current ? s.current.pages : 186) + ' sayfa). Yayından önce site otomatik denetlenir; sorun çıkarsa mevcut site değişmez.' }));
      var st = Object.keys(s.stale).filter(function (l) { return s.stale[l] > 0; });
      if (st.length) body.appendChild(h('div', { class: 'callout', text: 'Çevirisi güncel olmayan metinler var (' + st.map(function (l) { return SHORT[l] + ' ' + s.stale[l]; }).join(', ') + '). Yine de yayınlayabilirsiniz; o metinler eski çeviriyle görünür.' }));
      body.appendChild(note);
      modal({
        title: 'Siteyi yayınla', body: body, sticky: true,
        buttons: [{ text: 'Vazgeç' }, { text: 'Şimdi yayınla', kind: 'pri', busy: 'Yayınlanıyor…', run: function () {
          return api('yayinla', { method: 'POST', body: { note: note.value } }).then(function (j) {
            toast('Yayınlandı: ' + j.pages + ' sayfa güncellendi.', 'ok');
            return refreshMeta().then(function () { if (S.view === 'ozet' || S.view === 'yayin') render(); });
          });
        } }]
      });
    }).catch(function (e) { toast(e.message, 'bad'); });
  }

  /* ------------------------------------------------------------------ arama */
  function setupSearch() {
    var q = $('#q'), box = $('#results');
    function hide() { box.hidden = true; }
    var run = debounce(function () {
      var v = q.value.trim();
      if (v.length < 2) { hide(); return; }
      api('ara?q=' + encodeURIComponent(v)).then(function (d) {
        if (q.value.trim() !== v) return;                 // geç gelen eski arama sonucu
        clear(box);
        if (!d.hits.length) box.appendChild(h('a', { href: '#', onclick: function (e) { e.preventDefault(); }, text: 'Sonuç yok' }));
        d.hits.forEach(function (x) {
          var i = x.snippet.toLowerCase().indexOf(v.toLowerCase());
          var sn = i < 0 ? [x.snippet] : [x.snippet.slice(0, i), h('mark', { text: x.snippet.slice(i, i + v.length) }), x.snippet.slice(i + v.length)];
          box.appendChild(h('a', { href: '#/metin/' + x.section + '/' + x.lang + '?ptr=' + encodeURIComponent(x.ptr), onclick: function () { hide(); q.value = ''; } },
            h('span', { lang: x.lang, text: '' }, sn), h('small', { text: x.section_title + ' · ' + langName(x.lang) })));
        });
        box.hidden = false;
      }, function () {});
    }, 260);
    q.addEventListener('input', run);
    q.addEventListener('keydown', function (e) { if (e.key === 'Escape') { hide(); q.blur(); } });
    document.addEventListener('click', function (e) { if (!box.contains(e.target) && e.target !== q) hide(); });
  }

  /* ------------------------------------------------------------------ başlangıç */
  function start() {
    fetch(BASE + '/api/oturum', { credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(function (j) {
      if (!j.auth) { location.replace(BASE + '/giris'); return; }
      S.csrf = j.csrf; S.user = j.user; S.langs = j.langs;
      return Promise.all([api('ozet'), api('bolumler')]).then(function (r) {
        S.sum = r[0]; S.menu = r[1].menu; renderChip();
        function doLogout() {
          whenSaved().then(function () { return api('cikis', { method: 'POST', body: {} }); }).then(function () { location.href = BASE + '/giris'; }, function () { location.href = BASE + '/giris'; });
        }
        $('#previewBtn').addEventListener('click', doPreview);
        $('#publishBtn').addEventListener('click', doPublish);
        $('#logoutBtn').addEventListener('click', doLogout);
        $('#previewBtn2').addEventListener('click', function () { document.body.classList.remove('nav-open'); doPreview(); });
        $('#logoutBtn2').addEventListener('click', doLogout);
        $('#menuBtn').addEventListener('click', function () {
          var o = document.body.classList.toggle('nav-open'); $('#menuBtn').setAttribute('aria-expanded', o ? 'true' : 'false');
        });
        $('#scrim').addEventListener('click', function () { document.body.classList.remove('nav-open'); });
        window.addEventListener('hashchange', render);
        window.addEventListener('beforeunload', function (e) { if (unsaved()) { e.preventDefault(); e.returnValue = ''; } });
        setupSearch();
        render();
      });
    }).catch(function () {
      $('#view').appendChild(h('div', { class: 'callout bad', text: 'Panel yüklenemedi. Sayfayı yenileyin.' }));
    });
  }
  start();
})();
