/* The walk: scrolling moves you along the table and works the object in front of you.
   Every object is a short strip of frames, once by day and once by night.
   Nothing is drawn while nothing moves. */
(() => {
  const root = document.documentElement;
  const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
  const ART = '/art/1/';
  const night = () => root.dataset.lights === 'off';
  const store = v => { try { localStorage.setItem('lights', v); } catch (e) {} };

  /* the address, for people without a mail program */
  const copy = $('#copy');
  if (copy) {
    copy.hidden = false;
    copy.onclick = async () => {
      const text = $('.mail a').textContent, said = $('#copied');
      let ok = false;
      try { await navigator.clipboard.writeText(text); ok = true; } catch (e) {
        const r = document.createRange(), s = getSelection();
        r.selectNodeContents($('.mail a')); s.removeAllRanges(); s.addRange(r);
        try { ok = document.execCommand('copy'); } catch (e) {}
      }
      said.textContent = ok ? 'Copied' : 'Please copy it by hand';
      setTimeout(() => { said.textContent = ''; }, 2500);
    };
  }

  const btn = $('#lights'), bars = $$('meta[name=theme-color]');
  const onLights = [];
  const say = () => {
    if (btn) btn.textContent = night() ? 'Lights on' : 'Lights off';
    bars.forEach(m => { m.content = night() ? '#111314' : '#cfd2d1'; });
  };
  if (btn) {
    btn.hidden = false;
    btn.onclick = () => { root.dataset.lights = night() ? 'on' : 'off'; store(root.dataset.lights); say(); onLights.forEach(f => f()); };
  }
  say();

  /* ---------- the plain catalogue ---------- */
  const still = () => $$('picture').forEach(p => {
    const img = $('img', p), name = img.getAttribute('src').split('/').pop();
    $$('source', p).forEach(s => s.remove());
    img.src = `${ART}${night() ? 'night' : 'day'}/${innerWidth > 760 ? 'l' : 's'}/${name}`;
  });
  if (!root.classList.contains('walk') || !$('.path')) {
    $$('noscript').forEach(n => { const d = document.createElement('div'); d.innerHTML = n.textContent; n.replaceWith(...d.childNodes); });
    const media = matchMedia('(prefers-color-scheme: dark)').matches;
    if (media !== night()) still();
    onLights.push(still);
    return;
  }

  /* ---------- frames ---------- */
  /*box*/const BOX = {"l":{"hero":{"n":17,"W":1920,"H":860,"x":0,"y":289},"beads":{"n":44,"W":840,"H":840,"x":135,"y":137},"sandglass":{"n":44,"W":840,"H":840,"x":212,"y":140},"tin":{"n":44,"W":840,"H":840,"x":91,"y":161},"specimen":{"n":44,"W":840,"H":840,"x":83,"y":178},"lamp":{"n":44,"W":840,"H":840,"x":100,"y":166},"rooms":{"n":44,"W":840,"H":840,"x":74,"y":198},"year":{"n":32,"W":840,"H":840,"x":65,"y":255}},"s":{"hero":{"n":17,"W":1200,"H":538,"x":0,"y":179},"beads":{"n":44,"W":600,"H":600,"x":96,"y":96},"sandglass":{"n":29,"W":600,"H":600,"x":149,"y":98},"tin":{"n":29,"W":600,"H":600,"x":63,"y":114},"specimen":{"n":29,"W":600,"H":600,"x":58,"y":126},"lamp":{"n":29,"W":600,"H":600,"x":70,"y":117},"rooms":{"n":29,"W":600,"H":600,"x":51,"y":139},"year":{"n":21,"W":600,"H":600,"x":44,"y":182}}};/*end*/
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const ease = x => x * x * (3 - 2 * x);
  const small = innerWidth <= 760 || (innerWidth <= 1100 && innerHeight <= 620);
  const SET = small ? 's' : 'l';
  const light = navigator.connection && navigator.connection.saveData;

  const queue = new Set();
  let busy = 0;
  /* the object in front of you first, then the next one; coarse frames before fine ones */
  function pump() {
    while (busy < 6 && queue.size) {
      let best = null, bs = 1e9;
      for (const s of queue) { const t = s.next(); if (!t) { queue.delete(s); continue; } if (t.score < bs) { bs = t.score; best = [s, t]; } }
      if (!best) return;
      const [s, t] = best;
      s.asked.add(t.i); busy++;
      s.fetch(t.i).finally(() => { busy--; pump(); });
    }
  }

  class Strip {
    constructor(name, dark) {
      this.name = name; this.box = BOX[SET][name]; this.n = this.box.n;
      this.dir = `${ART}${dark ? 'night' : 'day'}/${SET}/${name}/`;
      this.f = []; this.asked = new Set(); this.rank = 9; this.live = false;
      const seen = new Set(); this.order = [];
      for (const [level, step] of [[0, this.n - 1], [1, 8], [2, 4], [3, 2], [4, 1]]) {
        for (let i = 0; i < this.n; i += step) if (!seen.has(i)) { seen.add(i); this.order.push({ i, level }); }
      }
      if (light) this.order = this.order.filter(o => o.level < 4);
    }
    /* rank 0: in front of you. 1: next to it, every second frame is enough. 2: a first look only */
    want(rank) {
      this.rank = rank; this.live = true;
      if (this.next()) { queue.add(this); pump(); }
    }
    next() {
      if (!this.live) return null;
      const max = [4, 3, 1][this.rank];
      const o = this.order.find(o => !this.asked.has(o.i) && o.level <= max);
      return o && { i: o.i, score: o.level + [0, 2.5, 5.5][this.rank] };
    }
    async fetch(i) {
      const im = new Image();
      im.decoding = 'async'; im.src = this.dir + String(i).padStart(2, '0') + '.avif';
      try {
        await im.decode();
        const b = await createImageBitmap(im);
        if (!this.live) { b.close(); return; }
        this.f[i] = b; kick(true);
      } catch (e) {
        // a dropped line: ask again a little later
        if (!this.live) return;
        await new Promise(r => setTimeout(r, 1500));
        this.asked.delete(i); if (this.live) queue.add(this);
      }
    }
    drop() {
      if (!this.live) return;
      this.live = false; queue.delete(this); this.asked.clear();
      this.f.forEach(b => b && b.close()); this.f = [];
    }
    /* the two frames around x, with their share */
    pair(x) {
      let a = -1, b = -1;
      const k = Math.floor(x + 1e-4);
      for (let i = k; i >= 0; i--) if (this.f[i]) { a = i; break; }
      for (let i = k + (a === k ? 1 : 0); i < this.n; i++) if (this.f[i]) { b = i; break; }
      if (a < 0 && b < 0) return null;
      if (a < 0) return [b, b, 0]; if (b < 0) return [a, a, 0];
      return [a, b, clamp((x - a) / (b - a))];
    }
  }

  /* a picture on the page: shows a strip at a place, and fades between day and night */
  class View {
    constructor(name, canvas) {
      this.name = name; this.c = canvas; this.g = canvas.getContext('2d'); this.last = '';
      const b = BOX[SET][name];
      canvas.width = b.W; canvas.height = b.H;
      this.s = new Strip(name, night()); this.old = null; this.fade = 1;
      if (canvas.parentNode.dataset.art) canvas.parentNode.classList.add('blank');
    }
    want(rank) { this.s.want(rank); }
    drop() { this.s.drop(); if (this.old) { this.old.drop(); this.old = null; } this.last = ''; }
    relight(seen) {
      const was = this.s, rank = was.rank, live = was.live;
      if (this.old) this.old.drop();
      this.s = new Strip(this.name, night()); this.old = null; this.fade = 1; this.last = '';
      if (seen && live) { this.old = was; this.fade = 0; } else {
        was.drop();                               // out of sight: wipe it, the first glimpse in the new light takes its place
        if (this.name !== 'hero') { this.g.clearRect(0, 0, this.c.width, this.c.height); this.c.parentNode.classList.add('blank'); }
      }
      if (live) this.s.want(rank);
    }
    /* returns true while a fade is running */
    draw(x, dt, settled) {
      const p = this.s.pair(x), o = this.old && this.old.pair(x);
      if (this.old && p && this.s.f.filter(Boolean).length > 2) this.fade = Math.min(1, this.fade + dt / 420);
      if (this.old && this.fade >= 1) { this.old.drop(); this.old = null; }
      if (!p && !o) return false;
      const w = this.old ? ease(this.fade) : 1;
      const parts = [];
      const put = (s, q, share) => {
        if (!q || share <= .004) return;
        let [a, b, t] = q;
        t = settled ? Math.round(t) : clamp((t - .5) * 2.2 + .5);   // a short blend while moving, one clean frame at rest
        if (t < .995) parts.push([s, a, share * (1 - t)]);
        if (t > .005) parts.push([s, b, share * t]);
      };
      put(this.s, p, this.old ? w : 1); if (this.old) put(this.old, o, p ? 1 - w : 1);
      const key = parts.map(([s, i, k]) => (s === this.s ? 'n' : 'o') + i + ':' + k.toFixed(2)).join();
      if (key !== this.last) {
        this.last = key;
        const g = this.g;
        g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
        g.clearRect(0, 0, this.c.width, this.c.height);
        g.globalCompositeOperation = 'lighter';
        for (const [s, i, k] of parts) { g.globalAlpha = k; g.drawImage(s.f[i], s.box.x, s.box.y); }
        this.c.parentNode.classList.add('drawn'); this.c.parentNode.classList.remove('blank');
      }
      return !!this.old && !!p;
    }
  }

  /* ---------- the room ---------- */
  const path = $('.path'), room = $('.room'), stops = $$('.stop'), N = stops.length, rail = $$('.rail a');
  const table = $('.table'), hero = new View('hero', $('canvas', table));
  const objs = $$('.obj').map(a => {
    const thing = $('.thing', a);
    return { a, thing, label: $('.label', a), text: $('.text', a), over: 0, at: -1, v: new View(thing.dataset.art, $('canvas', thing)) };
  });
  const yearBox = $('.year .thing'), year = new View('year', $('canvas', yearBox));

  /* lengths in screens */
  let HERO = .35;
  const GO = .85, WORK = 1.45;
  const at = i => i === 0 ? 0 : HERO + GO + (i - 1) * (GO + WORK);   // where stop i has arrived
  let W = 1, U = 1, pan = 0;
  const wideRow = () => matchMedia('(max-width: 760px) and (orientation: portrait)').matches;
  let y = null, sun = .12, sunTo = .30, running = false, prev = 0, pointed = false, stale = true;

  function size() {
    W = innerWidth; U = stops[0].offsetHeight || innerHeight;     // a small phone bar coming and going changes nothing
    pan = wideRow() ? Math.max(0, table.offsetWidth - W) : 0;
    HERO = pan ? 1.25 : .35;                                      // the row is wider than a phone: walk along it first
    path.style.setProperty('--len', HERO + (N - 1) * (GO + WORK) - .1);
    root.classList.remove('tight');
    if (!pan && $('.words').offsetHeight + $('.words').offsetTop > U - table.offsetHeight * .70) root.classList.add('tight');
    objs.forEach(o => {
      o.label.classList.remove('long');
      const need = o.text.scrollHeight > o.label.clientHeight + 1;
      o.label.classList.toggle('long', need);
      o.over = need ? Math.max(0, o.text.offsetHeight - o.label.clientHeight) : 0;
      if (!need) o.text.style.transform = '';
    });
    stale = true; kick(true);
  }

  let lastHere = -1;
  function paint(dt, settled) {
    let s = 0, fading = false;
    for (let i = 1; i < N; i++) s += ease(clamp((y - (at(i) - GO)) / GO));
    stops.forEach((el, i) => {
      const d = clamp(i - s, -1.1, 1.1);
      if (el._d === d && !stale) return;
      el._d = d;
      el.style.transform = d ? `translate3d(${(d * W).toFixed(1)}px,0,0)` : 'none';
      if (i) objs[i - 1].label.style.transform = d ? `translate3d(${(d * W * .22).toFixed(1)}px,0,0)` : 'none';
    });
    const px = pan ? `translate3d(${(-pan * clamp(y / HERO)).toFixed(1)}px,0,0)` : '';
    if (table._p !== px) { table._p = px; table.style.transform = px; }

    const here = Math.round(s), ready = hero.s.f.filter(Boolean).length > (small ? 2 : 4) || s > .2;
    objs.forEach((o, k) => {
      const i = k + 1, dist = Math.abs(i - s), u = clamp((y - at(i) + .30) / (WORK + .16));
      if (ready) {
        if (dist < .75) o.v.want(0);
        else if (y > .02 && i - s > 0 && i - s < 1.6 || dist < 1.2 && y > .02) o.v.want(1);
        else if (i - s > 0 && i - s < (y > .02 ? 2.3 : 1.5)) o.v.want(2);
        else if (dist > 1.7 || i < s) o.v.drop();
      }
      if (dist < 1.05) {
        fading = o.v.draw(u * (o.v.s.n - 1), dt, settled) || fading;
        if (o.over) o.text.style.transform = `translate3d(0,${(-o.over * clamp((u - .24) / .52)).toFixed(1)}px,0)`;
      }
    });
    if (s < 1.05) { hero.want(0); fading = hero.draw(sun * (hero.s.n - 1), dt, settled) || fading; } else if (s > 1.6) hero.drop();
    if (here !== lastHere) {
      lastHere = here;
      root.classList.toggle('past', here > 0);
      rail.forEach((a, i) => i + 1 === here ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    }
    const end = path.offsetHeight - scrollY;                    // what is left of the walk
    root.classList.toggle('after', end < 40);
    if (end < innerHeight * 2.4) {
      const r = yearBox.getBoundingClientRect();
      if (r.bottom > -innerHeight) year.want(r.top < innerHeight * 1.1 ? 0 : 1); else year.drop();
      if (r.top < innerHeight && r.bottom > 0) fading = year.draw(clamp((innerHeight * .8 - r.top) / (innerHeight * .72)) * (year.s.n - 1), dt, settled) || fading;
    }
    stale = false;
    return fading;
  }

  function tick(t) {
    const dt = Math.min(120, Math.max(1, t - prev)); prev = t;
    const goal = clamp(scrollY / U, 0, at(N - 1) + WORK + .2);
    y += (goal - y) * (1 - Math.exp(-dt / 80));
    if (Math.abs(goal - y) < .0007) y = goal;
    sun += (sunTo - sun) * (1 - Math.exp(-dt / 220));
    if (Math.abs(sunTo - sun) < .002) sun = sunTo;
    const settled = y === goal && sun === sunTo;
    const more = paint(dt, settled);
    if (!settled || more) requestAnimationFrame(tick); else running = false;
  }
  function kick() {
    if (y === null) y = scrollY / U || 0;
    if (!running) { running = true; prev = performance.now(); requestAnimationFrame(tick); }
  }

  addEventListener('scroll', () => {
    if (!pointed) sunTo = clamp(.30 + scrollY / U * (pan ? .45 : .5));
    kick();
  }, { passive: true });
  addEventListener('resize', size);
  stops[0].addEventListener('pointermove', e => {
    if (e.pointerType === 'touch') return;
    pointed = true; sunTo = clamp(e.clientX / W); kick();
  });
  onLights.push(() => {
    const s = lastHere;
    hero.relight(s < 1); objs.forEach((o, k) => o.v.relight(Math.abs(k + 1 - s) < 1));
    year.relight(path.offsetHeight - scrollY < innerHeight); kick();
  });

  /* drag an object sideways to work it */
  objs.forEach(({ thing }) => {
    let x = null;
    thing.addEventListener('pointerdown', e => { if (e.button) return; x = e.clientX; thing.setPointerCapture(e.pointerId); thing.classList.add('held'); });
    thing.addEventListener('pointermove', e => { if (x === null) return; scrollBy(0, (x - e.clientX) * 1.9); x = e.clientX; });
    const up = () => { x = null; thing.classList.remove('held'); };
    thing.addEventListener('pointerup', up); thing.addEventListener('pointercancel', up);
    thing.addEventListener('dragstart', e => e.preventDefault());
  });

  /* links, keys and focus all walk to the same places */
  const place = i => i === 0 ? 0 : at(i) + .1;
  function goTo(i, more = 0) {
    const to = place(i) + more, now = scrollY / U;
    scrollTo(0, Math.round(to * U));
    if (Math.abs(to - now) > 2.6) y = to + (to > now ? -1 : 1);   // a long way: skip the middle
    kick();
  }
  const index = h => h === '#top' ? 0 : stops.findIndex(s => s.id && '#' + s.id === h);
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#"]'); if (!a) return;
    const i = index(a.hash);
    if (i < 0) return;
    e.preventDefault(); goTo(i); history.replaceState(null, '', i ? a.hash : location.pathname);
    if (i && a.closest('.table')) { const h = $('h2', stops[i]); h.tabIndex = -1; h.style.outline = 'none'; h.focus({ preventScroll: true }); }
  });
  const nearest = () => { let c = 0; for (let i = 1; i < N; i++) if (scrollY / U >= at(i) - GO / 2) c = i; return c; };
  addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || !/^Arrow(Left|Right)$/.test(e.key)) return;
    if (scrollY > at(N - 1) * U + WORK * U) return;
    goTo(clamp(nearest() + (e.key === 'ArrowRight' ? 1 : -1), 0, N - 1)); e.preventDefault();
  });
  room.addEventListener('focusin', e => {
    const i = stops.findIndex(s => s.contains(e.target));
    if (i < 0) return;
    room.scrollLeft = 0; room.scrollTop = 0;
    const o = i && objs[i - 1], deep = o && o.over && e.target.closest('.go');
    if (i !== nearest() || deep) goTo(i, deep ? 1.15 : 0);
    else if (pan && i === 0 && e.target.closest('.table')) {
      const r = e.target.offsetParent.offsetLeft / table.offsetWidth; scrollTo(0, clamp((r * table.offsetWidth - W / 2) / pan) * HERO * U);
    }
  });

  size();
  if (window.ResizeObserver && btn) new ResizeObserver(size).observe(btn);   // letters made larger by the visitor
  hero.want(0);
  if (index(location.hash) > 0) requestAnimationFrame(() => goTo(index(location.hash)));
  if (document.fonts) document.fonts.ready.then(size);
})();
