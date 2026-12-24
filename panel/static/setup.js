(function () {
  'use strict';
  var BASE = '/yonetim';
  var f = document.getElementById('f'), err = document.getElementById('err'), go = document.getElementById('go'), mt = document.getElementById('mt');
  var token = new URLSearchParams(location.search).get('token') || '';
  if (token) { try { history.replaceState(null, '', BASE + '/kurulum'); } catch (e) {} }   // anahtar adres çubuğunda ve geçmişte kalmasın
  if (!token) { document.getElementById('noTok').hidden = false; go.disabled = true; }
  function show(m) { err.textContent = m; err.hidden = !m; }
  f.password.addEventListener('input', function () {
    var p = f.password.value, s = Math.min(1, p.length / 16);
    mt.style.width = Math.round(s * 100) + '%';
    mt.style.background = p.length < 10 ? '#b42318' : (p.length < 14 ? '#e8701a' : '#0b7a43');
  });
  f.addEventListener('submit', function (ev) {
    ev.preventDefault();
    show('');
    var u = f.username.value.trim().toLowerCase(), p = f.password.value;
    if (p !== f.password2.value) { show('Parolalar aynı değil.'); return; }
    if (p.length < 10) { show('Parola en az 10 karakter olmalı.'); return; }
    go.disabled = true; go.textContent = 'Hesap oluşturuluyor…';
    fetch(BASE + '/api/kurulum', {
      method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-Panel': '1' },
      body: JSON.stringify({ token: token, username: u, password: p })
    }).then(function (r) { return r.json(); }).then(function (j) {
      if (j && j.ok) { location.replace(BASE + '/'); return; }
      show((j && j.error) || 'Hesap oluşturulamadı.');
      go.disabled = false; go.textContent = 'Hesabı oluştur ve gir';
    }).catch(function () {
      show('Sunucuya ulaşılamadı. Tekrar deneyin.');
      go.disabled = false; go.textContent = 'Hesabı oluştur ve gir';
    });
  });
})();
