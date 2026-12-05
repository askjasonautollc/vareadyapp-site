/*
  Light/dark switch for vareadyapp.com.

  The page head already set <html data-theme> before anything painted: the
  visitor's saved choice if there is one, otherwise their device setting. This
  file adds the switch button to the top bar, saves a click, and keeps following
  the device setting until the visitor picks a mode themselves.
*/
(function () {
  var root = document.documentElement;
  var KEY = 'theme';
  var SUN = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>';
  var MOON = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5a8.5 8.5 0 1 0 10.7 10.7z"/></svg>';

  function saved() { try { var t = localStorage.getItem(KEY); return t === 'light' || t === 'dark' ? t : null; } catch (e) { return null; } }
  var mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: light)') : null;
  function system() { return mq && mq.matches ? 'light' : 'dark'; }
  function current() { return root.getAttribute('data-theme') === 'light' ? 'light' : 'dark'; }

  var btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'theme-toggle';

  function label() {
    var light = current() === 'light';
    // The icon shows the mode a click switches to.
    btn.innerHTML = light ? MOON : SUN;
    btn.setAttribute('aria-label', light ? 'Switch to dark mode' : 'Switch to light mode');
    btn.title = light ? 'Dark mode' : 'Light mode';
  }

  function apply(t) {
    root.setAttribute('data-theme', t);
    // Browser bar color follows the page, whichever mode is showing.
    var bg = getComputedStyle(document.body).backgroundColor;
    var metas = document.querySelectorAll('meta[name="theme-color"]');
    for (var i = 0; i < metas.length; i++) metas[i].setAttribute('content', bg);
    label();
  }

  btn.addEventListener('click', function () {
    var next = current() === 'light' ? 'dark' : 'light';
    try { localStorage.setItem(KEY, next); } catch (e) {}
    apply(next);
  });

  // Until the visitor picks a mode, follow the device when it changes.
  if (mq) {
    var onChange = function () { if (!saved()) apply(system()); };
    if (mq.addEventListener) mq.addEventListener('change', onChange); else if (mq.addListener) mq.addListener(onChange);
  }

  var nav = document.querySelector('nav');
  if (!nav) return;
  // Sit just left of the menu button; on pages without one, at the end of the bar.
  var burger = nav.querySelector('.nav-burger, .nv-burger');
  var cb = burger && burger.getAttribute('for') ? document.getElementById(burger.getAttribute('for')) : null;
  var before = cb && cb.parentNode === nav ? cb : (burger && burger.parentNode === nav ? burger : null);
  if (before) nav.insertBefore(btn, before); else nav.appendChild(btn);
  apply(current());
})();
