/* Sets <html data-theme> before the page paints: the visitor's saved choice from
   the top-bar switch, otherwise their phone or computer setting. theme.css reads it. */
(function () {
  var t;
  try { t = localStorage.getItem('theme'); } catch (e) {}
  if (t !== 'light' && t !== 'dark') t = window.matchMedia && matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', t);
})();
