(function () {
  const fn = SCENES[SLUG];
  if (!fn) { window.__done = 'noscene:' + SLUG; return; }
  try { fn(); finish(); } catch (e) { window.__err = String(e && e.stack || e); window.__done = 'error'; }
})();
