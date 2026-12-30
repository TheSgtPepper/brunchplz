/* BRUNCH, PLEASE! shared behaviour: mobile drawer, note forms, gallery lightbox, 3D tour facade, merch feed. */
(function () {
  var d = document;
  // mobile drawer
  var bt = d.querySelector('.bpx-burger'), dr = d.getElementById('bpx-drawer');
  function setDr(on) { if (!bt || !dr) return; bt.setAttribute('aria-expanded', on); bt.setAttribute('aria-label', on ? 'Close menu' : 'Open menu'); dr.hidden = !on; d.body.classList.toggle('bpx-lock', on); }
  if (bt) bt.addEventListener('click', function () { setDr(dr.hidden); });
  if (dr) dr.addEventListener('click', function (e) { if (e.target.closest('a')) setDr(false); });
  d.addEventListener('keydown', function (e) { if (e.key === 'Escape') setDr(false); });
  addEventListener('resize', function () { if (innerWidth > 980) setDr(false); });

  // dismissible server hiring card
  var hire = d.getElementById('bpx-hire'), hireKey = 'brunchplzHiringCardDismissed_20261229';
  if (hire) {
    var dismissed = false;
    try { dismissed = localStorage.getItem(hireKey) === '1'; } catch (e) {}
    hire.hidden = dismissed;
    hire.querySelector('.bpx-hire-close').addEventListener('click', function () {
      hire.hidden = true;
      try { localStorage.setItem(hireKey, '1'); } catch (e) {}
      var main = d.getElementById('main');
      if (main) { main.setAttribute('tabindex', '-1'); main.focus({ preventScroll: true }); }
    });
    addEventListener('storage', function (e) {
      if (e.key === hireKey) hire.hidden = e.newValue === '1';
    });
    addEventListener('pageshow', function () {
      try { if (localStorage.getItem(hireKey) === '1') hire.hidden = true; } catch (e) {}
    });
  }

  // Jotform note forms (contact + sponsor): post into a hidden iframe, then show the thank-you
  d.querySelectorAll('.bpx-form').forEach(function (f) {
    f.addEventListener('submit', function (e) {
      if (f.website.value) { e.preventDefault(); return; }
      var pre = f.dataset.prefix, ta = f.querySelector('textarea');
      if (pre && ta.value.indexOf(pre) !== 0) ta.value = pre + ta.value;
      var b = f.querySelector('button'); b.disabled = true; b.textContent = 'Sending...';
      setTimeout(function () { f.querySelectorAll('label,.bpx-r2,button').forEach(function (x) { x.style.display = 'none'; }); f.querySelector('.bpx-ok').hidden = false; }, 1200);
    });
  });

  // gallery lightbox
  var items = [].slice.call(d.querySelectorAll('.bpx-gi')), lb = d.querySelector('.bpx-lb'), cur = 0;
  if (lb && items.length) {
    var im = lb.querySelector('img');
    function show(i) { cur = (i + items.length) % items.length; im.src = items[cur].dataset.full; im.alt = items[cur].querySelector('img').alt; }
    items.forEach(function (a, i) { a.addEventListener('click', function (e) { e.preventDefault(); show(i); lb.hidden = false; d.body.classList.add('bpx-lock'); }); });
    function close() { lb.hidden = true; d.body.classList.remove('bpx-lock'); }
    lb.querySelector('.bpx-lbx').onclick = close;
    lb.querySelector('.bpx-lbp').onclick = function () { show(cur - 1); };
    lb.querySelector('.bpx-lbn').onclick = function () { show(cur + 1); };
    lb.addEventListener('click', function (e) { if (e.target === lb) close(); });
    d.addEventListener('keydown', function (e) { if (lb.hidden) return; if (e.key === 'Escape') close(); if (e.key === 'ArrowLeft') show(cur - 1); if (e.key === 'ArrowRight') show(cur + 1); });
  }

  // Matterport facade: only load the heavy 3D viewer when asked
  d.querySelectorAll('.bpx-mp').forEach(function (w) {
    w.querySelector('.bpx-play').addEventListener('click', function () {
      var f = d.createElement('iframe'); f.src = w.dataset.src; f.title = 'Matterport 3D tour of the party room'; f.allow = 'fullscreen; xr-spatial-tracking'; f.allowFullscreen = true;
      w.innerHTML = ''; w.appendChild(f);
    });
  });

  // merch feed (Ticket Tailor store, picked up at brunch)
  var mg = d.getElementById('bpx-merch'), ov = d.getElementById('bpx-ov');
  function openStore() { if (!ov) return; var f = ov.querySelector('iframe'), s = mg.dataset.store; f.src = s + (s.indexOf('?') > -1 ? '&' : '?') + 'widget=true&bg_fill=true'; ov.hidden = false; d.body.classList.add('bpx-lock'); }
  function closeStore() { ov.hidden = true; ov.querySelector('iframe').src = 'about:blank'; d.body.classList.remove('bpx-lock'); }
  if (ov) { ov.querySelector('.bpx-ovx').onclick = closeStore; ov.addEventListener('click', function (e) { if (e.target === ov) closeStore(); }); d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !ov.hidden) closeStore(); }); }
  d.querySelectorAll('[data-open-store]').forEach(function (b) { b.addEventListener('click', openStore); });
  if (mg) {
    var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); };
    fetch(mg.dataset.feed + '?h=' + Math.floor(Date.now() / 6e5), { cache: 'no-store' }).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) {
      var tidy = function (t) { t = String(t || ''); if (t.length > 60 && !/[.!?)]$/.test(t)) { var k = Math.max(t.lastIndexOf('. '), t.lastIndexOf('! '), t.lastIndexOf('? ')); if (k > 20) t = t.slice(0, k + 1); } return t; };
      var it = (j.items || []).filter(function (x) { return x.avail !== 'hidden'; });
      if (!it.length) throw 0;
      mg.innerHTML = it.map(function (x) {
        var soon = x.avail && x.avail !== 'on_sale';
        var op = (x.opts && x.opts.length ? x.opts.join(' · ') : '') + (x.sizes && x.sizes.length ? (x.opts && x.opts.length ? ' — ' : '') + 'Sizes ' + x.sizes[0] + '–' + x.sizes[x.sizes.length - 1] : '');
        return '<article class="bpx-mi"><div class="ph">' + (x.img ? '<img src="' + esc(x.img) + '" alt="' + esc(x.name) + '" loading="lazy">' : '') + '</div><div class="bd"><h3>' + esc(x.name) + '</h3>' +
          (x.price != null ? '<span class="pr">$' + (Math.round(x.price * 100) % 100 ? x.price.toFixed(2) : Math.round(x.price)) + '</span>' : '') +
          (x.line ? '<p>' + esc(tidy(x.line)) + '</p>' : '') + (op ? '<p class="op">' + esc(op) + '</p>' : '') +
          '<button class="bpx-pill" type="button" data-open-store' + (soon ? ' disabled' : '') + '>' + (soon ? 'Coming soon' : 'Buy now') + '</button></div></article>';
      }).join('');
      mg.querySelectorAll('[data-open-store]').forEach(function (b) { b.addEventListener('click', openStore); });
    }).catch(function () { mg.innerHTML = '<p class="bpx-loading">Merch is loading slowly. <button type="button" class="bpx-linkbtn" data-open-store>Open the merch store →</button></p>'; mg.querySelector('[data-open-store]').addEventListener('click', openStore); });
  }
})();
