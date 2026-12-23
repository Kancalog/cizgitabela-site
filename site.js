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
  d.querySelectorAll('form[data-wa]').forEach(function (f) {
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var name = f.elements.fname.value.trim(), phone = f.elements.fphone.value.trim();
      var okName = name.length > 1, okPhone = phone.replace(/\D/g, '').length >= (parseInt(f.dataset.min, 10) || 10);
      f.querySelector('[data-fld="name"]').classList.toggle('bad', !okName);
      f.querySelector('[data-fld="phone"]').classList.toggle('bad', !okPhone);
      if (!okName) { f.elements.fname.focus(); return; }
      if (!okPhone) { f.elements.fphone.focus(); return; }
      var sys = f.elements.fsystem ? f.elements.fsystem.value : '';
      var msg = f.elements.fmsg ? f.elements.fmsg.value.trim() : '';
      var lines = [f.dataset.intro, '', f.dataset.lName + ': ' + name, f.dataset.lPhone + ': ' + phone];
      if (sys) lines.push(f.dataset.lSystem + ': ' + sys);
      if (msg) lines.push(f.dataset.lMsg + ': ' + msg);
      var url = 'https://wa.me/' + f.dataset.num + '?text=' + encodeURIComponent(lines.join('\n'));
      var win = w.open(url, '_blank', 'noopener');
      if (!win) w.location.href = url;
    });
  });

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
