/* Çizgi Yapı — site davranışları (bağımlılık yok) */
(function () {
  'use strict';
  var d = document, w = window;
  var reduce = w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* üst menü: kaydırınca gölge */
  var hdr = d.querySelector('.hdr');
  if (hdr) {
    var onScroll = function () { hdr.classList.toggle('is-scrolled', (w.scrollY || 0) > 8); };
    onScroll(); w.addEventListener('scroll', onScroll, { passive: true });
  }

  /* mobil menü */
  var burger = d.querySelector('.burger');
  function closeNav() { d.body.classList.remove('nav-open'); if (burger) burger.setAttribute('aria-expanded', 'false'); }
  if (burger) {
    burger.addEventListener('click', function () {
      var open = d.body.classList.toggle('nav-open');
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    d.querySelectorAll('.drawer a').forEach(function (a) { a.addEventListener('click', closeNav); });
    w.addEventListener('resize', function () { if (burger.offsetParent === null) closeNav(); });
  }
  d.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      closeNav();
      var hm = d.querySelector('.has-mega'); if (hm && hm.contains(d.activeElement)) d.activeElement.blur();
    }
  });

  /* üst menü sığma denetimi: uzun dil metinleri ya da farklı yazı tipi yüzünden sığmazsa önce telefon gizlenir, hâlâ sığmazsa mobil menüye geçilir */
  var hin = d.querySelector('.hdr .in');
  if (hin) {
    var root = d.documentElement;
    /* içerik kutusuna sığıyor mu? (taşan öğe kenar boşluğuna girse bile sığmıyor sayılır) */
    var fits = function () {
      var cs = w.getComputedStyle(hin), box = hin.getBoundingClientRect();
      var right = box.right - parseFloat(cs.paddingRight), left = box.left + parseFloat(cs.paddingLeft);
      for (var k = 0; k < hin.children.length; k++) {
        var c = hin.children[k];
        if (!c.getClientRects().length) continue;
        var r = c.getBoundingClientRect();
        if (r.right > right + 1 || r.left < left - 1) return false;
      }
      return true;
    };
    var fit = function () {
      root.classList.remove('hdr-tight', 'hdr-compact');
      if (w.innerWidth < 1100) return;
      if (!fits()) {
        root.classList.add('hdr-tight');
        if (!fits()) root.classList.add('hdr-compact');
      }
    };
    fit();
    w.addEventListener('resize', fit);
    w.addEventListener('load', fit);
    if (d.fonts && d.fonts.ready) d.fonts.ready.then(fit);
  }

  /* dil seçici: dışarı tıklayınca ya da Esc ile kapanır */
  var langs = [].slice.call(d.querySelectorAll('details.lang'));
  if (langs.length) {
    d.addEventListener('click', function (e) { langs.forEach(function (l) { if (l.open && !l.contains(e.target)) l.open = false; }); });
    d.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      langs.forEach(function (l) { if (l.open) { l.open = false; var sm = l.querySelector('summary'); if (sm) sm.focus(); } });
    });
  }

  /* öne çıkan sistemler kaydırıcısı */
  var hero = d.querySelector('.hero[data-slider]');
  if (hero) {
    var slides = [].slice.call(hero.querySelectorAll('.slide'));
    var n = slides.length, i = 0, timer = 0, dur = 6500, paused = false;
    var playing = !reduce && n > 1;
    var cnt = hero.querySelector('.hcount b'), tot = hero.querySelector('.hcount span');
    var nm = hero.querySelector('.hname a span'), ln = hero.querySelector('.hname a');
    hero.style.setProperty('--dur', dur + 'ms');
    var dots = [].slice.call(hero.querySelectorAll('.hdots button'));
    var prevB = hero.querySelector('[data-dir="-1"]'), nextB = hero.querySelector('[data-dir="1"]');
    var restart = function () {
      hero.classList.remove('is-play'); clearTimeout(timer);
      if (playing && !paused) {
        void hero.offsetWidth; hero.classList.add('is-play');
        timer = setTimeout(function () { go(i + 1); }, dur);
      }
    };
    var go = function (k) {
      i = (k + n) % n;
      slides.forEach(function (s, j) {
        var on = j === i; s.classList.toggle('is-active', on); s.setAttribute('aria-hidden', on ? 'false' : 'true');
      });
      dots.forEach(function (b, j) { b.classList.toggle('is-on', j === i); b.setAttribute('aria-current', j === i ? 'true' : 'false'); });
      var cur = slides[i];
      if (cnt) cnt.textContent = (i + 1 < 10 ? '0' : '') + (i + 1);
      if (nm) nm.textContent = cur.getAttribute('data-name');
      if (ln) ln.setAttribute('href', cur.getAttribute('data-href'));
      restart();
    };
    if (tot) tot.textContent = ' / ' + (n < 10 ? '0' : '') + n;
    dots.forEach(function (b, j) { b.addEventListener('click', function () { go(j); }); });
    if (prevB) prevB.addEventListener('click', function () { go(i - 1); });
    if (nextB) nextB.addEventListener('click', function () { go(i + 1); });
    var pause = function () { paused = true; hero.classList.add('is-paused'); clearTimeout(timer); };
    var resume = function () { paused = false; hero.classList.remove('is-paused'); restart(); };
    hero.addEventListener('mouseenter', pause); hero.addEventListener('mouseleave', resume);
    hero.addEventListener('focusin', pause); hero.addEventListener('focusout', resume);
    d.addEventListener('visibilitychange', function () { d.hidden ? pause() : resume(); });
    var sx = null;
    hero.addEventListener('touchstart', function (e) { sx = e.touches[0].clientX; }, { passive: true });
    hero.addEventListener('touchend', function (e) {
      if (sx === null) return; var dx = e.changedTouches[0].clientX - sx; sx = null;
      if (Math.abs(dx) > 44) go(i + (dx < 0 ? 1 : -1));
    }, { passive: true });
    hero.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') go(i - 1); else if (e.key === 'ArrowRight') go(i + 1);
    });
    go(0);
    if (!playing) hero.classList.remove('is-play');
  }

  /* ürün grubu süzgeci */
  d.querySelectorAll('[data-filter]').forEach(function (box) {
    var grid = d.querySelector(box.getAttribute('data-filter'));
    var chips = [].slice.call(box.querySelectorAll('.chip'));
    if (!grid) return;
    function apply(c) {
      chips.forEach(function (x) { x.setAttribute('aria-pressed', x === c ? 'true' : 'false'); });
      var g = c.getAttribute('data-group');
      grid.querySelectorAll('.pcard').forEach(function (card) {
        card.hidden = g !== 'all' && card.getAttribute('data-group') !== g;
      });
    }
    chips.forEach(function (c) {
      c.addEventListener('click', function () {
        apply(c);
        try { history.replaceState(null, '', c.getAttribute('data-group') === 'all' ? location.pathname + location.search : '#' + c.getAttribute('data-group')); } catch (err) {}
      });
    });
    /* ürün sayfasındaki grup bağlantısı (urunler.html#teras) ilgili süzgeci açar */
    var want = (location.hash || '').replace('#', '');
    if (want) chips.forEach(function (c) { if (c.getAttribute('data-group') === want) apply(c); });
  });

  /* teklif formu → WhatsApp mesajı */
  /* ölçü okuma: Arapça rakam, virgül ve "1.200" biçimi; 20'den küçük değer metre sayılır (6 → 600 cm) */
  function cm(v) {
    v = String(v || '').replace(/[٠-٩]/g, function (c) { return c.charCodeAt(0) - 1632; }).replace(/٫/g, '.').replace(/[^\d.,]/g, '');
    if (v.indexOf(',') > -1) v = v.replace(/\./g, '').replace(',', '.');
    else if (/^\d{1,3}\.\d{3}$/.test(v)) v = v.replace('.', '');
    var n = parseFloat(v) || 0;
    return Math.round((n < 20 ? n * 100 : n) * 10) / 10;
  }
  function num(n) { n = String(Math.round(n * 100) / 100); return d.documentElement.lang === 'en' ? n : n.replace('.', ','); }
  function area(a) {
    var g = function (k) { return a.querySelector('[name="' + k + '"]'); };
    var o = { sys: g('fsystem').value, w: cm(g('fwidth').value), h: cm(g('fheight').value) };
    o.q = Math.max(1, parseInt(g('fqty').value.replace(/[٠-٩]/g, function (c) { return c.charCodeAt(0) - 1632; }), 10) || 1);
    o.m2 = o.w * o.h * o.q / 10000;
    return o;
  }
  d.querySelectorAll('form[data-wa]').forEach(function (f) {
    var box = f.querySelector('[data-areas]'), add = f.querySelector('[data-add]'), MAX = 6, uid = 1;
    var tpl = box.querySelector('[data-area]').cloneNode(true);
    var list = function () { return [].slice.call(box.querySelectorAll('[data-area]')); };
    var show = function (a) {
      var o = area(a), p = a.querySelector('[data-m2]');
      p.hidden = !(o.w && o.h);
      p.textContent = p.hidden ? '' : num(o.w / 100) + ' m × ' + num(o.h / 100) + ' m' + (o.q > 1 ? ' × ' + o.q : '') + ' = ' + num(o.m2) + ' m²';
    };
    var sync = function () {
      var l = list();
      l.forEach(function (a, i) { a.querySelector('[data-no]').textContent = i + 1; a.querySelector('[data-del]').hidden = l.length < 2; });
      add.hidden = l.length >= MAX;
    };
    box.addEventListener('input', function (e) { show(e.target.closest('[data-area]')); });
    box.addEventListener('click', function (e) {
      if (!e.target.closest('[data-del]')) return;
      e.target.closest('[data-area]').remove(); sync(); add.focus();
    });
    add.addEventListener('click', function () {
      var a = tpl.cloneNode(true); uid++;
      a.querySelectorAll('[id]').forEach(function (x) { a.querySelector('label[for="' + x.id + '"]').htmlFor = x.id + uid; x.id += uid; });
      box.appendChild(a); sync(); a.querySelector('select').focus();
    });
    /* ürün sayfasından gelindiyse o sistem seçili gelir: iletisim.html?sistem=kis-bahcesi */
    var want = (/[?&]sistem=([a-z0-9-]+)/.exec(location.search) || [])[1];
    var opt = want && box.querySelector('option[data-slug="' + want + '"]');
    if (opt) opt.selected = true;
    list().forEach(show);
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var name = f.elements.fname.value.trim(), phone = f.elements.fphone.value.trim();
      var okName = name.length > 1, okPhone = phone.replace(/\D/g, '').length >= (parseInt(f.dataset.min, 10) || 10);
      f.querySelector('[data-fld="name"]').classList.toggle('bad', !okName);
      f.querySelector('[data-fld="phone"]').classList.toggle('bad', !okPhone);
      if (!okName) { f.elements.fname.focus(); return; }
      if (!okPhone) { f.elements.fphone.focus(); return; }
      var items = list().map(area), place = f.elements.fplace.value.trim();
      var msg = f.elements.fmsg ? f.elements.fmsg.value.trim() : '';
      var lines = [f.dataset.intro, '', f.dataset.lName + ': ' + name, f.dataset.lPhone + ': ' + phone];
      if (place) lines.push(f.dataset.lPlace + ': ' + place);
      if (items.length === 1 && !items[0].w && !items[0].h && items[0].q === 1) {
        if (items[0].sys) lines.push(f.dataset.lSystem + ': ' + items[0].sys);
      } else {
        /* satır biçimi teklif formundaki "Talebi yapıştır" tarafından okunur; değiştirilirse orası da güncellenmeli */
        lines.push('', f.dataset.lItems + ':');
        items.forEach(function (o, i) {
          lines.push((i + 1) + ') ' + [o.sys || f.dataset.lUnsure,
            o.w || o.h ? (num(o.w) === '0' ? '?' : num(o.w)) + ' × ' + (num(o.h) === '0' ? '?' : num(o.h)) + ' cm' : f.dataset.lNosize,
            o.q + ' ' + f.dataset.lQty].concat(o.m2 ? [num(o.m2) + ' m²'] : []).join(' | '));
        });
        if (msg) lines.push('');
      }
      if (msg) lines.push(f.dataset.lMsg + ': ' + msg);
      var url = 'https://wa.me/' + f.dataset.num + '?text=' + encodeURIComponent(lines.join('\n'));
      /* 'noopener' özelliği verilirse open() her zaman null döner ve sayfa da WhatsApp'a gider; bağ bu yüzden elle koparılır */
      var win = w.open(url, '_blank');
      if (win) { try { win.opener = null; } catch (err) {} } else w.location.href = url;
    });
  });

  /* proje galerisi: fotoğrafa tıklayınca büyütme penceresi (<dialog>). JS ya da <dialog> desteği yoksa bağlantı görseli doğrudan açar */
  var lbTpl = d.getElementById('lb-tpl');
  if (lbTpl && lbTpl.content && typeof w.HTMLDialogElement === 'function') {
    var dlg = lbTpl.content.firstElementChild.cloneNode(true);
    d.body.appendChild(dlg);
    var lbImg = dlg.querySelector('img'), lbT = dlg.querySelector('[data-lb-t]'), lbC = dlg.querySelector('[data-lb-c]');
    var shots = [], cur = 0, rtl = d.documentElement.dir === 'rtl';
    /* görsel, pencereye sığar; kaynak çözünürlüğü düşük olduğundan en fazla 1,5 kat büyütülür */
    var fitImg = function () {
      var a = shots[cur]; if (!a) return;
      var iw = +a.getAttribute('data-w'), ih = +a.getAttribute('data-h');
      var s = Math.min(w.innerWidth * 0.94 / iw, w.innerHeight * (w.innerWidth < 640 ? 0.66 : 0.78) / ih, 1.5);
      lbImg.style.width = Math.round(iw * s) + 'px'; lbImg.style.height = Math.round(ih * s) + 'px';
    };
    lbImg.addEventListener('load', fitImg);
    var show = function (k) {
      cur = (k + shots.length) % shots.length;
      var a = shots[cur], im = a.querySelector('img'), url = a.getAttribute('href');
      if (lbImg.getAttribute('src') !== url) lbImg.src = url;
      lbImg.alt = im ? im.alt : '';
      lbC.textContent = (cur + 1) + ' / ' + shots.length;
      fitImg();
      [1, -1].forEach(function (o) { new Image().src = shots[(cur + o + shots.length) % shots.length].getAttribute('href'); });
    };
    d.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a[data-lb]');
      if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      var gal = a.closest('[data-gal]');
      if (!gal) return;
      e.preventDefault();
      shots = [].slice.call(gal.querySelectorAll('a[data-lb]'));
      lbT.textContent = gal.getAttribute('data-t') || '';
      dlg.setAttribute('aria-label', lbT.textContent);
      show(shots.indexOf(a));
      d.documentElement.classList.add('lb-open');
      dlg.showModal();
    });
    dlg.addEventListener('close', function () { d.documentElement.classList.remove('lb-open'); });
    dlg.addEventListener('click', function (e) {
      var t = e.target;
      if (t === dlg || t.closest('[data-lb-x]')) dlg.close();
      else if (t.closest('[data-lb-p]')) show(cur - 1);
      else if (t.closest('[data-lb-n]')) show(cur + 1);
    });
    /* oklar yazı yönüne göre: sağdan sola dillerde sol ok "sonraki"dir */
    dlg.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      e.preventDefault(); show(cur + ((e.key === 'ArrowRight') !== rtl ? 1 : -1));
    });
    var px = null, py = 0;
    dlg.addEventListener('pointerdown', function (e) { if (e.pointerType !== 'mouse') { px = e.clientX; py = e.clientY; } });
    dlg.addEventListener('pointercancel', function () { px = null; });
    dlg.addEventListener('pointerup', function (e) {
      if (px === null) return;
      var dx = e.clientX - px, dy = e.clientY - py; px = null;
      if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.4) show(cur + ((dx < 0) !== rtl ? 1 : -1));
    });
    w.addEventListener('resize', function () { if (dlg.open) fitImg(); });
  }

  /* yazdır */
  d.querySelectorAll('[data-print]').forEach(function (b) { b.addEventListener('click', function () { w.print(); }); });

  /* görününce belirme */
  var rv = [].slice.call(d.querySelectorAll('.rv'));
  if (rv.length) {
    if (reduce || !('IntersectionObserver' in w)) { rv.forEach(function (el) { el.classList.add('vis'); }); }
    else {
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('vis'); io.unobserve(en.target); } });
      }, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
      rv.forEach(function (el) { io.observe(el); });
      /* yazdırma / görüntü alma için güvenlik ağı */
      w.addEventListener('beforeprint', function () { rv.forEach(function (el) { el.classList.add('vis'); }); });
    }
  }
})();
