(function () {
  'use strict';
  var BASE = '/yonetim';
  var f = document.getElementById('f'), err = document.getElementById('err'), go = document.getElementById('go');
  function show(m) { err.textContent = m; err.hidden = !m; }
  fetch(BASE + '/api/oturum', { credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(function (j) {
    if (j.auth) { location.replace(BASE + '/'); return; }
    if (j.needs_setup) document.getElementById('setupMsg').hidden = false;
  }).catch(function () {});
  f.addEventListener('submit', function (ev) {
    ev.preventDefault();
    show('');
    var u = f.username.value.trim(), p = f.password.value;
    if (!u || !p) { show('Kullanıcı adı ve parolayı yazın.'); return; }
    go.disabled = true; go.textContent = 'Giriş yapılıyor…';
    fetch(BASE + '/api/giris', {
      method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-Panel': '1' },
      body: JSON.stringify({ username: u, password: p })
    }).then(function (r) { return r.json().then(function (j) { return { s: r.status, j: j }; }); })
      .then(function (x) {
        if (x.j && x.j.ok) { location.replace(BASE + '/'); return; }
        show((x.j && x.j.error) || 'Giriş yapılamadı.');
        go.disabled = false; go.textContent = 'Giriş yap';
        f.password.value = ''; f.password.focus();
      }).catch(function () {
        show('Sunucuya ulaşılamadı. İnternet bağlantınızı kontrol edip tekrar deneyin.');
        go.disabled = false; go.textContent = 'Giriş yap';
      });
  });
})();
