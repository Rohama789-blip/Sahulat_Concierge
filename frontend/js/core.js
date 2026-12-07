/* Shared front-end core: API client, profile/session storage, theme and the shared top navbar + footer.
   Every dynamic string is escaped with S.esc before it reaches innerHTML. */
(() => {
  const API = (window.SAHULAT_API_BASE || '').replace(/\/$/, '');
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const P = {
    home: '<path d="M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    chat: '<path d="M21 12a8 8 0 0 1-11.5 7.2L3 21l1.8-5.5A8 8 0 1 1 21 12z"/>',
    cal: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M8 3v4M16 3v4M4 10h16"/>',
    wallet: '<path d="M3 7a2 2 0 0 1 2-2h13v4"/><path d="M3 7v11a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-9a1 1 0 0 0-1-1H5a2 2 0 0 1-2-2"/><circle cx="16.5" cy="14.5" r="1.2"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17h.01"/>',
    pulse: '<path d="M3 12h4l3-8 4 16 3-8h4"/>', info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    more: '<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>',
    moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>', user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    out: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>', send: '<path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7z"/>',
    plus: '<path d="M12 5v14M5 12h14"/>', arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>', wrench: '<path d="M14.7 6.3a4 4 0 0 0-5 5L3 18l3 3 6.7-6.7a4 4 0 0 0 5-5l-2.5 2.5-2.2-.5-.5-2.2z"/>',
    heart: '<path d="M20.8 5.6a5.5 5.5 0 0 0-7.8 0L12 6.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 22l8.8-8.6a5.5 5.5 0 0 0 0-7.8z"/>',
    shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="m9 12 2 2 4-4"/>', book: '<path d="M4 4h10a4 4 0 0 1 4 4v12H8a4 4 0 0 1-4-4z"/><path d="M8 20a4 4 0 0 1-4-4"/>',
  };
  const icon = (n, cls = '') => `<svg class="i ${cls}" viewBox="0 0 24 24" aria-hidden="true">${P[n] || ''}</svg>`;
  const LOGO = (c = '') => `<svg class="${c}" viewBox="0 0 40 40" aria-hidden="true"><defs><linearGradient id="slg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f9d58"/><stop offset="1" stop-color="#2f6bff"/></linearGradient></defs><rect width="40" height="40" rx="11" fill="url(#slg)"/><path d="M9.5 25.5a10.5 10.5 0 0 1 21 0z" fill="#fff"/><rect x="7" y="27" width="26" height="3.4" rx="1.7" fill="#fff"/><rect x="18.4" y="10.6" width="3.2" height="3.6" rx="1.6" fill="#fff"/><path d="M14.5 21.5a6 6 0 0 1 4-5" stroke="#2f6bff" stroke-opacity=".35" stroke-width="1.8" fill="none" stroke-linecap="round"/><path d="M31.5 7.5l.9 2.2 2.2.9-2.2.9-.9 2.2-.9-2.2-2.2-.9 2.2-.9z" fill="#fff"/></svg>`;


  /* ---------- people: display names + a female avatar (the demo customer is Rohama Kulsoom) ---------- */
  const FIRST = ['Rohama', 'Ayesha', 'Fatima', 'Hira', 'Sana', 'Maryam', 'Zainab', 'Iqra', 'Noor', 'Amna', 'Laiba', 'Khadija', 'Mahnoor', 'Sidra', 'Anam', 'Rabia', 'Hafsa', 'Mehwish', 'Areeba', 'Dua',
    'Aiza', 'Bushra', 'Komal', 'Sumaiya', 'Nimra', 'Tooba', 'Alishba', 'Saima', 'Farah', 'Huma', 'Kiran', 'Minahil', 'Rimsha', 'Shazia', 'Uzma', 'Wajiha', 'Yumna', 'Zara', 'Eman', 'Javeria'];
  const LAST = ['Kulsoom', 'Siddiqui', 'Noor', 'Malik', 'Iqbal', 'Aslam', 'Raza', 'Hassan', 'Farooq', 'Ahmed', 'Rauf', 'Ali', 'Naeem', 'Tariq', 'Shah', 'Javed', 'Khan', 'Saleem', 'Imran', 'Butt',
    'Chaudhry', 'Qureshi', 'Mirza', 'Memon', 'Sheikh', 'Ansari', 'Hashmi', 'Baig', 'Rizvi', 'Zaidi', 'Khattak', 'Lodhi', 'Abbasi', 'Niazi', 'Bhatti', 'Gill', 'Rana', 'Sultan', 'Mansoor', 'Latif'];
  const num = (cid) => parseInt(String(cid).replace(/\D/g, ''), 10) || 1;
  /* every customer gets a unique name (40 x 40 combinations); C00001 is Rohama Kulsoom */
  const nameOf = (cid = '') => { const n = num(cid) - 1; return `${FIRST[n % 40]} ${LAST[(Math.floor(n / 40) + n) % 40]}`; };
  const firstName = (cid) => nameOf(cid).split(' ')[0];
  /* a distinct female avatar per customer: skin, hair, outfit, background and style (open hair, bob or hijab) are picked from the id */
  const AVATAR = (cid = 'C00001') => {
    const n = num(cid) - 1, pick = (a, k) => a[Math.floor((n * 2654435761 + k * 40503) >>> 0) % a.length];
    const own = n === 0;
    const skin = own ? '#f1bf9f' : pick(['#f6d0b5', '#f1bf9f', '#e5a982', '#d39266', '#b9744a'], 1);
    const hair = own ? '#2a1a18' : pick(['#2a1a18', '#3b2417', '#1d1d24', '#5a3420', '#6b2d2a'], 2);
    const top = own ? '#0f9d58' : pick(['#0f9d58', '#2f6bff', '#d94f6b', '#7c4dff', '#e08a1e', '#0e9aa7', '#c2410c', '#475569'], 3);
    const bg = own ? '#e6defc' : pick(['#e6defc', '#dbeafe', '#fde2e4', '#d9f2e6', '#fdf0c8', '#e0f2fe', '#fce7f3', '#e5e7eb'], 4);
    const style = own ? 0 : [0, 1, 2, 0, 1, 2, 2][(n * 7 + 3) % 7];   // 0 long hair, 1 bob, 2 hijab
    const face = `<rect x="28" y="38" width="8" height="11" rx="3.5" fill="${skin}"/><ellipse cx="32" cy="29" rx="11.5" ry="13.5" fill="${skin}"/>`;
    const feat = `<circle cx="27.5" cy="30" r="1.4" fill="#2a1a18"/><circle cx="36.5" cy="30" r="1.4" fill="#2a1a18"/><path d="M28.5 36c2.2 2 4.8 2 7 0" stroke="#b5503f" stroke-width="1.6" fill="none" stroke-linecap="round"/><circle cx="24.5" cy="34" r="2.2" fill="#f08c82" opacity=".35"/><circle cx="39.5" cy="34" r="2.2" fill="#f08c82" opacity=".35"/>`;
    let back = '', front = '', body = `<path d="M8 64c2-12 11-18 24-18s22 6 24 18z" fill="${top}"/>`;
    if (style === 0) { back = `<path d="M13 33c0-16 8-24 19-24s19 8 19 24v19H13z" fill="${hair}"/>`; front = `<path d="M19.5 29C19.5 17 26 13 32.5 13S45 18 44.5 29c-3-3-7-8-9-12-2.5 5-8 9-16 12z" fill="${hair}"/>`; }
    if (style === 1) { back = `<path d="M16 36c-2-15 6-26 16-26s18 11 16 26c0 4-2 6-4 6H20c-2 0-4-2-4-6z" fill="${hair}"/>`; front = `<path d="M20 27c1-9 6-13 12.500-13S44 18 44 27c-5-1-9-4-11-8-2 4-7 7-13 8z" fill="${hair}"/>`; }
    if (style === 2) { back = `<path d="M12 60c0-26 8-50 20-50s20 24 20 50z" fill="${top}"/><path d="M12 60c0-26 8-50 20-50s20 24 20 50z" fill="#fff" opacity=".14"/>`; face; front = `<path d="M18.5 28c0-11 6-17 13.500-17S45.500 17 45.500 28c-3-4-8-7-13.500-7s-10 3-13.500 7z" fill="${top}"/><path d="M18.500 28c0-11 6-17 13.500-17S45.500 17 45.500 28c-3-4-8-7-13.500-7s-10 3-13.500 7z" fill="#000" opacity=".12"/>`; body = `<path d="M8 64c2-12 11-18 24-18s22 6 24 18z" fill="${top}"/>`; }
    const neck = style === 2 ? '' : `<path d="M22 52c3 4 7 6 10 6s7-2 10-6l-3-5H25z" fill="#f6f1e3" opacity=".9"/>`;
    const bindi = style === 2 ? '' : `<circle cx="32" cy="24.5" r="1" fill="#d94f6b"/>`;
    return `<svg viewBox="0 0 64 64" aria-hidden="true"><rect width="64" height="64" fill="${bg}"/>${back}${body}${neck}${face}${front}${feat}${bindi}</svg>`;
  };

  /* ---------- api + storage ---------- */
  async function api(url, body) {
    try {
      const r = await fetch(API + url, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : undefined);
      return await r.json();
    } catch (e) { offline(); return { error: 'Cannot reach the server. Is the backend running?' }; }
  }
  function offline() {
    if (document.getElementById('offline')) return;
    const b = document.createElement('div'); b.id = 'offline'; b.className = 'offline';
    b.innerHTML = `<b>Backend not reachable.</b> Start it with <code>cd backend &amp;&amp; python app.py</code>${API ? ` (expected at ${esc(API)})` : ''}, then <a href="" onclick="location.reload();return false">reload</a>.`;
    (document.getElementById('mount') || document.body).prepend(b);
  }
  const profile = () => { try { return JSON.parse(localStorage.getItem('sahulat.profile')); } catch { return null; } };
  const setProfile = (p) => localStorage.setItem('sahulat.profile', JSON.stringify(p));
  const sidKey = () => 'sahulat.sid.' + (profile()?.cid || '');
  const getSid = () => localStorage.getItem(sidKey());
  const setSid = (s) => s ? localStorage.setItem(sidKey(), s) : localStorage.removeItem(sidKey());
  const initials = (cid = '') => 'C' + String(cid).slice(-2);
  function logout() { localStorage.removeItem('sahulat.profile'); location.href = 'login.html'; }
  function toast(msg, kind = '') {
    let box = $('#toasts'); if (!box) { box = document.createElement('div'); box.id = 'toasts'; box.className = 'toasts'; document.body.appendChild(box); }
    const t = document.createElement('div'); t.className = 'toast ' + kind; t.textContent = msg; box.appendChild(t); setTimeout(() => t.remove(), 4200);
  }
  function countTo(el, to, ms = 800) {
    if (!el) return; const from = Number(el.dataset.v || 0), t0 = performance.now(); el.dataset.v = to;
    const step = (t) => { const p = Math.min(1, (t - t0) / ms); el.textContent = Math.round(from + (to - from) * (1 - Math.pow(1 - p, 3))).toLocaleString(); if (p < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }
  const badge = (s) => { const c = /unpaid|pending|await/i.test(s) ? 'wait' : /cancel|fail|refus|no.?show/i.test(s) ? 'bad' : /confirm|paid|resolved|open|completed|success|pass/i.test(s) ? 'ok' : ''; return `<span class="badge ${c}">${esc(s)}</span>`; };

  /* ---------- theme (light by default; only an explicit choice switches to dark) ---------- */
  const root = document.documentElement;
  root.dataset.theme = localStorage.getItem('sahulat.theme') === 'dark' ? 'dark' : 'light';
  const toggleTheme = () => { root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'; localStorage.setItem('sahulat.theme', root.dataset.theme); };

  /* ---------- shell: one top navbar + footer shared by every page ---------- */
  const PUBLIC = [['index', 'Home', 'index.html'], ['services', 'Services', 'services.html'], ['how', 'How it works', 'how-it-works.html'], ['agents', 'Agents', 'agents.html'], ['safety', 'Safety', 'safety.html'], ['help', 'Help', 'help.html'], ['about', 'About', 'about.html']];
  const APP = [['chat', 'Concierge', 'chat.html', 'chat'], ['bookings', 'Bookings', 'bookings.html', 'cal'], ['wallet', 'Wallet', 'wallet.html', 'wallet'], ['insights', 'Insights', 'insights.html', 'pulse']];
  function buildShell() {
    const page = document.body.dataset.page;
    const me = profile();
    if (document.body.dataset.auth === '1' && !me) { location.replace('login.html?next=' + encodeURIComponent(location.pathname.split('/').pop() + location.search)); return false; }
    const isApp = APP.some(([k]) => k === page);
    document.body.classList.toggle('has-apptabs', isApp);
    const bar = document.createElement('div'); bar.className = 'progress'; bar.id = 'progress'; bar.setAttribute('aria-hidden', 'true');
    const nav = document.createElement('header'); nav.className = 'lnav'; nav.id = 'nav';
    const cur = (k) => (k === page ? ' aria-current="page"' : '');
    nav.innerHTML = `<div class="nav-in"><a class="brand" href="index.html" aria-label="Sahulat Concierge home">${LOGO()}<span>Sahulat <b>Concierge</b></span></a>
      <nav class="links" id="links" aria-label="Primary">${PUBLIC.map(([k, l, h]) => `<a href="${h}" class="${k === page ? 'on' : ''}"${cur(k)}>${l}</a>`).join('')}
        <span class="m-sep"></span><span class="m-h">Your account</span>${APP.map(([k, l, h]) => `<a class="m-only ${k === page ? 'on' : ''}" href="${h}">${l}</a>`).join('')}
        <button class="m-only" id="mTheme" type="button">Toggle dark mode</button>${me ? '<button class="m-only" id="mOut" type="button">Sign out</button>' : '<a class="m-only" href="login.html">Sign in</a>'}</nav>
      <div class="nav-cta"><button class="theme" id="themeBtn" type="button" aria-label="Toggle dark mode">${icon('moon')}</button>
        ${me ? `<div class="profile" id="profile" tabindex="0" role="button" aria-haspopup="true" aria-label="Account menu"><span class="avatar">${AVATAR(me.cid)}</span><span class="who"><b>${esc(nameOf(me.cid))}</b><small>${esc(me.area)}</small></span></div>`
             : `<a class="btn ghost sm hide-s" href="login.html">Sign in</a><a class="btn primary sm" href="chat.html">Open concierge</a>`}
        <button class="burger" id="burger" type="button" aria-label="Menu" aria-expanded="false" aria-controls="links"><span></span><span></span><span></span></button></div></div>
      ${isApp ? `<nav class="apptabs" aria-label="Your account">${APP.map(([k, l, h, ic]) => `<a href="${h}" class="${k === page ? 'on' : ''}"${cur(k)}>${icon(ic)}${l}</a>`).join('')}</nav>` : ''}`;
    const foot = document.createElement('footer'); foot.className = 'foot-l';
    foot.innerHTML = `<div class="foot-in"><div class="foot-brand"><a class="brand" href="index.html">${LOGO()}<span>Sahulat <b>Concierge</b></span></a><p>A multi-agent AI concierge that books home services and doctor visits, answers policy questions and takes payments from your wallet. Always after your explicit confirmation.</p>
        <div class="foot-badges"><span>Orchestrator + 3 agents</span><span>Spend limit enforced</span><span>PII redacted</span></div></div>
      <div><h4>Explore</h4><a href="services.html">Services</a><a href="how-it-works.html">How it works</a><a href="agents.html">Agents</a><a href="safety.html">Safety</a></div>
      <div><h4>Your account</h4><a href="chat.html">Concierge</a><a href="bookings.html">My bookings</a><a href="wallet.html">Wallet &amp; memory</a><a href="insights.html">Insights</a></div>
      <div><h4>Support</h4><a href="help.html">Help centre</a><a href="help.html#faq">Policy FAQ</a><a href="about.html">About the project</a><a href="login.html">${me ? 'Switch profile' : 'Sign in'}</a></div></div>
      <div class="foot-end"><span>© 2026 Sahulat Concierge · Built for FemHack 2026 × Sahulat</span><span class="foot-end-r"><a href="about.html">About</a><a href="help.html">Help</a><a href="#" id="toTop">Back to top ↑</a></span></div>`;
    document.body.prepend(bar, nav);
    if (page !== 'chat') document.body.appendChild(foot);
    $('#toTop')?.addEventListener('click', (e) => { e.preventDefault(); scrollTo({ top: 0, behavior: 'smooth' }); });
    const links = $('#links'), burger = $('#burger');
    const setMenu = (o) => { links.classList.toggle('open', o); burger.setAttribute('aria-expanded', String(o)); document.body.classList.toggle('menu-open', o); };
    burger.onclick = (e) => { e.stopPropagation(); setMenu(!links.classList.contains('open')); };
    links.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
    document.addEventListener('click', (e) => { if (!e.target.closest('#nav')) setMenu(false); });
    addEventListener('resize', () => { if (innerWidth > 1100) setMenu(false); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { setMenu(false); closeMenus(); } });
    $('#themeBtn').onclick = toggleTheme;
    $('#mTheme').onclick = () => { toggleTheme(); setMenu(false); };
    $('#mOut')?.addEventListener('click', logout);
    $('#profile')?.addEventListener('click', (e) => { e.stopPropagation(); openProfileMenu(); });
    $('#profile')?.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.stopPropagation(); openProfileMenu(); } });
    document.addEventListener('click', closeMenus);
    let tick = false;
    const onScroll = () => {
      if (tick) return; tick = true;
      requestAnimationFrame(() => {
        const max = document.documentElement.scrollHeight - innerHeight;
        bar.style.transform = `scaleX(${max > 0 ? Math.min(1, scrollY / max) : 0})`; nav.classList.toggle('scrolled', scrollY > 12); tick = false;
      });
    };
    addEventListener('scroll', onScroll, { passive: true }); onScroll();
    return true;
  }
  function closeMenus() { $$('.menu').forEach((m) => m.remove()); }
  function openProfileMenu() {
    if ($('.menu')) return closeMenus();
    const me = profile(), m = document.createElement('div'); m.className = 'menu';
    m.innerHTML = `<div style="padding:8px 12px"><b>${esc(nameOf(me.cid))}</b><div class="sm mut">${esc(me.cid)} · ${esc(me.area)} · ${esc(me.lang)}</div></div><a href="chat.html">${icon('chat')}Concierge</a><a href="bookings.html">${icon('cal')}My bookings</a><a href="wallet.html">${icon('wallet')}Wallet</a><a href="login.html">${icon('user')}Switch profile</a><button id="outBtn" type="button">${icon('out')}Sign out</button>`;
    $('#profile').appendChild(m); $('#outBtn').onclick = logout;
  }
  function reveal() {
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: 0.12 });
    $$('.reveal').forEach((el) => io.observe(el));
  }
  const ready = (fn) => { if (!buildShell()) return; reveal(); fn?.(); };
  window.S = { nameOf, firstName, AVATAR, toggleTheme, API, $, $$, esc, api, icon, LOGO, profile, setProfile, getSid, setSid, initials, logout, toast, countTo, badge, ready, reveal };
})();
