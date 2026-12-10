/* Reading-site behaviour: theme, panels / drawers, course outline, on-this-page with scroll spy,
   reading progress, completion tracking, search, index filter. Data comes from search-index.js. */
(function () {
  const doc = document.documentElement, body = document.body;
  const ROOT = body.dataset.root || './';
  const DATA = window.SITE_DATA || { courses: [] };
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode / file:// restrictions */ } }
  };
  const mobile = () => window.matchMedia('(max-width: 1100px)').matches;
  const course = DATA.courses.find(c => c.id === body.dataset.course);
  const lessonFile = body.dataset.lesson;

  /* ---------- completion ---------- */
  let done;
  try { done = new Set(JSON.parse(store.get('ip-done') || '[]')); } catch (e) { done = new Set(); }
  const key = (c, l) => c.id + '/' + l.file;
  const saveDone = () => store.set('ip-done', JSON.stringify(Array.from(done)));

  /* ---------- theme & layout ---------- */
  const themeBtn = $('sx-btn-theme');
  const paintTheme = () => { if (themeBtn) themeBtn.innerHTML = doc.dataset.theme === 'dark' ? '☀️' : '🌙'; };
  if (themeBtn) themeBtn.onclick = () => { doc.dataset.theme = doc.dataset.theme === 'dark' ? 'light' : 'dark'; store.set('ip-theme', doc.dataset.theme); paintTheme(); };
  paintTheme();
  const layoutBtn = $('sx-btn-layout');
  if (layoutBtn) layoutBtn.onclick = () => {
    const split = doc.dataset.layout !== 'split';
    if (split) doc.dataset.layout = 'split'; else delete doc.dataset.layout;
    store.set('ip-layout', split ? 'split' : 'right');
  };

  /* ---------- panels: collapse on desktop, drawers on tablet / phone ---------- */
  const panels = { topics: $('sx-topics'), toc: $('sx-toc') };
  const backdrop = $('sx-backdrop');
  function closeDrawers() {
    Object.values(panels).forEach(p => p && p.classList.remove('open'));
    if (backdrop) backdrop.classList.remove('show');
  }
  function togglePanel(name) {
    const p = panels[name]; if (!p) return;
    if (mobile()) {
      const open = !p.classList.contains('open');
      closeDrawers();
      if (open) { p.classList.add('open'); backdrop.classList.add('show'); }
    } else {
      const c = !doc.classList.contains(name + '-collapsed');
      doc.classList.toggle(name + '-collapsed', c);
      store.set('ip-' + name + '-collapsed', c ? '1' : '0');
    }
    syncButtons();
  }
  function syncButtons() {
    document.querySelectorAll('.tb-btn[data-panel]').forEach(b => {
      const n = b.dataset.panel;
      b.classList.toggle('on', mobile() ? !!(panels[n] && panels[n].classList.contains('open')) : !doc.classList.contains(n + '-collapsed'));
    });
  }
  document.querySelectorAll('[data-panel]').forEach(b => b.addEventListener('click', () => togglePanel(b.dataset.panel)));
  if (backdrop) backdrop.onclick = closeDrawers;
  window.addEventListener('resize', () => { if (!mobile()) closeDrawers(); syncButtons(); });
  syncButtons();

  /* ---------- course outline ---------- */
  function progressHtml(c) {
    const n = c.lessons.filter(l => done.has(key(c, l))).length;
    return '<div class="prog"><div><b>' + n + '</b> of ' + c.lessons.length + ' lessons complete</div><div class="bar"><i style="width:' + (n / c.lessons.length * 100).toFixed(1) + '%"></i></div></div>';
  }
  const openCh = new Set();
  function renderOutline() {
    const el = $('sx-outline'); if (!el || !course) return;
    const cur = course.lessons.find(l => l.file === lessonFile);
    if (cur && !openCh.size) openCh.add(cur.ch);
    const chs = course.chapters.map((t, ci) => {
      const ls = course.lessons.filter(l => l.ch === ci);
      if (!ls.length) return '';
      const n = ls.filter(l => done.has(key(course, l))).length;
      return '<div class="oc' + (openCh.has(ci) ? ' open' : '') + '" data-ci="' + ci + '"><button class="oc-h" data-ci="' + ci + '"><span class="oc-x">▸</span><span class="oc-t">' + esc(t) + '</span><span class="oc-c' + (n === ls.length ? ' all' : '') + '">' + n + '/' + ls.length + '</span></button>' +
        '<ol class="ol">' + ls.map(l => {
          const d = done.has(key(course, l));
          return '<li><a href="' + ROOT + course.dir + '/' + l.file + '" class="' + (l.file === lessonFile ? 'cur' : '') + (d ? ' done' : '') + '"><span class="num">' + (d ? '✓' : l.n) + '</span><span>' + esc(l.title) + '<small>' + l.mins + ' min</small></span></a></li>';
        }).join('') + '</ol></div>';
    }).join('');
    el.innerHTML = progressHtml(course) + chs +
      (course.upcoming && course.upcoming.length ? '<div class="oc-soon">Coming soon: ' + course.upcoming.map(esc).join(' · ') + '</div>' : '') +
      '<a class="home-link" href="' + ROOT + course.dir + '/index.html">' + course.icon + ' Course overview</a><a class="home-link" href="' + ROOT + 'index.html">⌂ All courses &amp; index</a>';
    el.querySelectorAll('.oc-h').forEach(b => b.onclick = () => { const ci = +b.dataset.ci; if (openCh.has(ci)) openCh.delete(ci); else openCh.add(ci); b.parentNode.classList.toggle('open'); });
    const c = el.querySelector('.cur'), pb = panels.topics;
    if (c && pb) pb.scrollTop = Math.max(0, c.offsetTop - pb.clientHeight / 2);
  }
  renderOutline();
  if (course && lessonFile) store.set('ip-last', course.id + '/' + lessonFile);

  /* ---------- completion buttons ---------- */
  function paintDone() {
    if (!course || !lessonFile) return;
    const d = done.has(course.id + '/' + lessonFile);
    document.querySelectorAll('.sx-done').forEach(b => { b.classList.toggle('is-done', d); b.textContent = d ? '✓ Completed' : 'Mark as complete'; });
  }
  document.querySelectorAll('.sx-done').forEach(b => b.onclick = () => {
    const k = course.id + '/' + lessonFile;
    if (done.has(k)) done.delete(k); else done.add(k);
    saveDone(); paintDone(); renderOutline();
  });
  paintDone();

  /* ---------- on this page + scroll spy ---------- */
  const tocEl = $('sx-toclist'), tocPanel = panels.toc;
  const secs = Array.from(document.querySelectorAll('#sx-content section[id]')).filter(s => s.querySelector('h2'));
  const links = {};
  if (tocEl) {
    tocEl.innerHTML = secs.map(s => '<a href="#' + s.id + '" data-id="' + s.id + '">' + esc(s.querySelector('h2').textContent.replace(/[\s▶🗺🧭]+$/u, '')) + '</a>').join('');
    tocEl.querySelectorAll('a').forEach(a => { links[a.dataset.id] = a; });
    tocEl.addEventListener('click', e => { if (e.target.closest('a') && mobile()) closeDrawers(); });
  }
  let active = null, ticking = false;
  const bar = $('sx-read');
  function onScroll() {
    ticking = false;
    const h = doc.scrollHeight - doc.clientHeight;
    if (bar) bar.style.width = (h > 0 ? Math.min(100, doc.scrollTop / h * 100) : 0) + '%';
    if (!secs.length) return;
    let cur = secs[0];
    for (const s of secs) { if (s.getBoundingClientRect().top < 140) cur = s; else break; }
    if (cur.id !== active) {
      if (active && links[active]) links[active].classList.remove('active');
      active = cur.id;
      const a = links[active];
      if (a) {
        a.classList.add('active');
        if (tocPanel && (a.offsetTop < tocPanel.scrollTop + 50 || a.offsetTop > tocPanel.scrollTop + tocPanel.clientHeight - 60)) tocPanel.scrollTop = a.offsetTop - 120;
      }
    }
  }
  window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();

  /* ---------- links to a collapsed interview question open it ---------- */
  function openHash() {
    const id = decodeURIComponent(location.hash.slice(1)); if (!id) return;
    const t = document.getElementById(id);
    if (t && t.tagName === 'DETAILS') { t.open = true; t.scrollIntoView({ block: 'start' }); }
  }
  window.addEventListener('hashchange', openHash);
  openHash();

  /* ---------- wide tables scroll inside their own box ---------- */
  document.querySelectorAll('#sx-content table').forEach(t => {
    if (t.closest('.tablewrap')) return;
    const w = document.createElement('div'); w.className = 'tablewrap';
    t.parentNode.insertBefore(w, t); w.appendChild(t);
  });

  /* ---------- search ---------- */
  const items = [];
  DATA.courses.forEach(c => c.lessons.forEach(l => {
    if (l.dup) return;   // a lesson shared by several courses is listed once, under the course that owns it
    const base = ROOT + c.dir + '/' + l.file;
    items.push({ t: l.title, sub: c.title + ' · Lesson ' + l.n, u: base, w: 0 });
    l.sections.forEach(([id, t]) => items.push({ t, sub: 'Lesson ' + l.n + ' · ' + l.title, u: base + '#' + id, w: 1 }));
    l.qs.forEach(([id, t]) => items.push({ t, sub: 'Interview Q · Lesson ' + l.n + ' · ' + l.title, u: base + '#' + id, w: 2 }));
  }));
  const q = $('sx-q'), res = $('sx-res'), searchBox = q && q.closest('.search');
  let hits = [], sel = 0;
  const mark = (s, terms) => { let h = esc(s); terms.forEach(t => { if (t.length > 1) h = h.replace(new RegExp('(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'ig'), '<mark>$1</mark>'); }); return h; };
  function search() {
    const terms = q.value.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) { res.classList.remove('show'); return; }
    hits = items.map(it => {
      const hay = (it.t + ' ' + it.sub).toLowerCase(), title = it.t.toLowerCase();
      if (!terms.every(t => hay.includes(t))) return null;
      let s = it.w * 10; terms.forEach(t => { const i = title.indexOf(t); s += i < 0 ? 20 : i === 0 ? 0 : 5; });
      return { it, s };
    }).filter(Boolean).sort((a, b) => a.s - b.s).slice(0, 14).map(x => x.it);
    sel = 0;
    res.innerHTML = hits.length ? hits.map((h, i) => '<a href="' + h.u + '" class="' + (i === 0 ? 'sel' : '') + '">' + mark(h.t, terms) + '<small>' + esc(h.sub) + '</small></a>').join('') : '<div class="empty">No matches. Try "probe", "secret", "ingress"…</div>';
    res.classList.add('show');
  }
  if (q) {
    q.addEventListener('input', search);
    q.addEventListener('focus', () => { if (q.value) search(); });
    q.addEventListener('keydown', e => {
      const as = res.querySelectorAll('a');
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault(); if (!as.length) return;
        as[sel] && as[sel].classList.remove('sel');
        sel = (sel + (e.key === 'ArrowDown' ? 1 : as.length - 1)) % as.length;
        as[sel].classList.add('sel'); as[sel].scrollIntoView({ block: 'nearest' });
      } else if (e.key === 'Enter' && as[sel]) { window.location.href = as[sel].getAttribute('href'); res.classList.remove('show'); }
      else if (e.key === 'Escape') { q.value = ''; res.classList.remove('show'); q.blur(); searchBox.classList.remove('open'); }
    });
    q.addEventListener('blur', () => setTimeout(() => { res.classList.remove('show'); searchBox.classList.remove('open'); }, 180));
    res.addEventListener('click', () => res.classList.remove('show'));
  }
  const sBtn = $('sx-btn-search');
  if (sBtn && searchBox) sBtn.onclick = () => { searchBox.classList.add('open'); q.focus(); };
  document.addEventListener('keydown', e => {
    const tag = (e.target.tagName || '').toLowerCase();
    if (e.key === '/' && q && !['input', 'textarea', 'select'].includes(tag)) { e.preventDefault(); if (searchBox) searchBox.classList.add('open'); q.focus(); }
    if (e.key === 'Escape') closeDrawers();
  });

  /* ---------- home and course pages: progress, continue buttons, chapter status ---------- */
  DATA.courses.forEach(c => {
    const p = document.querySelector('[data-course-progress="' + c.id + '"]');
    if (p) p.innerHTML = progressHtml(c);
    const cta = document.querySelector('[data-course-cta="' + c.id + '"]');
    if (cta) {
      const next = c.lessons.find(l => !done.has(key(c, l)));
      const any = c.lessons.some(l => done.has(key(c, l)));
      if (next) { cta.href = ROOT + c.dir + '/' + next.file; cta.textContent = any ? 'Continue: lesson ' + next.n + ' →' : 'Start learning →'; }
      else { cta.href = ROOT + c.dir + '/' + c.lessons[0].file; cta.textContent = 'Review the course →'; }
    }
    c.chapters.forEach((t, ci) => {
      const el = document.querySelector('[data-chp="' + c.id + ':' + ci + '"]'); if (!el) return;
      const ls = c.lessons.filter(l => l.ch === ci), n = ls.filter(l => done.has(key(c, l))).length;
      if (!ls.length) { el.textContent = ''; return; }
      el.textContent = n === ls.length ? '✓ Done' : n ? n + '/' + ls.length + ' done' : '';
      el.classList.toggle('all', n === ls.length);
    });
  });
  document.querySelectorAll('a[data-k]').forEach(a => a.classList.toggle('done', done.has(a.dataset.k)));
  const coursePage = DATA.courses.find(c => c.id === body.dataset.coursePage);
  if (coursePage) {   // open the chapter that holds the next lesson
    const next = coursePage.lessons.find(l => !done.has(key(coursePage, l)));
    if (next) { const d = document.querySelector('.chap[data-ch="' + next.ch + '"]'); if (d) d.open = true; const a = document.querySelector('a[data-k="' + coursePage.id + '/' + next.file + '"]'); if (a) a.classList.add('up-next'); }
  }
  const exp = $('sx-expand');
  if (exp) exp.onclick = () => {
    const ds = document.querySelectorAll('.chap'), open = exp.textContent === 'Expand all';
    ds.forEach(d => { d.open = open; }); exp.textContent = open ? 'Collapse all' : 'Expand all';
  };
  const cont = $('sx-continue'), last = store.get('ip-last');
  if (cont && last) {
    const [cid, f] = last.split('/'), c = DATA.courses.find(x => x.id === cid), l = c && c.lessons.find(x => x.file === f);
    if (l) cont.innerHTML = '<a class="continue" href="' + c.dir + '/' + l.file + '"><span class="ct-ic">' + l.icon + '</span><span><small>Continue where you left off · ' + esc(c.title) + ' · Lesson ' + l.n + '</small><b>' + esc(l.title) + '</b></span><span class="ct-go">Resume →</span></a>';
  }
  const filter = $('sx-filter');
  if (filter) filter.addEventListener('input', () => {
    const f = filter.value.trim().toLowerCase();
    document.querySelectorAll('.az .grp').forEach(g => {
      let any = false;
      g.querySelectorAll('li').forEach(li => { const ok = !f || li.textContent.toLowerCase().includes(f); li.style.display = ok ? '' : 'none'; any = any || ok; });
      g.style.display = any ? '' : 'none';
    });
    document.querySelectorAll('.qgrp').forEach(g => {
      let any = false;
      g.querySelectorAll('li').forEach(li => { const ok = !f || li.textContent.toLowerCase().includes(f); li.style.display = ok ? '' : 'none'; any = any || ok; });
      g.style.display = any ? '' : 'none';
      if (f) g.open = any;
    });
  });
})();
