/* Landing page behaviour: menu, sign-in aware buttons, live stats, and the motion layer
   (headline reveal, live chat demo, count-up, scroll reveal, spotlight, tilt, progress bar).
   Everything is progressive: if anything here fails, the static page is still complete. */
S.ready(async () => {
  const { $, $$ } = S;
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const hoverable = matchMedia('(hover: hover)').matches;
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const splash = !document.documentElement.classList.contains('nosplash');

  /* ----- signed-in state ----- */
  const me = S.profile();
  if (me) {
    $('#heroCta').firstChild.textContent = 'Open the concierge '; $('#heroCta').href = 'chat.html';
    $('#finalCta').href = 'chat.html';
  }

  /* ----- hero: stagger children, split headline words ----- */
  $$('.hero-text > *').forEach((el, i) => el.style.setProperty('--i', i));
  const h1 = $('.hero-l h1');
  if (h1 && !still) {
    let n = 0;
    [...h1.childNodes].forEach((node) => {
      if (node.nodeType === 3) {
        const frag = document.createDocumentFragment();
        node.textContent.split(/(\s+)/).forEach((t) => {
          if (!t.trim()) { frag.append(t); return; }
          const w = document.createElement('span');
          w.className = 'w'; w.style.setProperty('--w', n++); w.textContent = t;
          frag.append(w);
        });
        node.replaceWith(frag);
      } else if (node.tagName === 'EM') { node.classList.add('w'); node.style.setProperty('--w', n++); }
    });
  }

  /* ----- scroll reveal with stagger + spotlight cards ----- */
  $$('.sec-h, .final, .marquee').forEach((el) => el.classList.add('reveal'));
  ['.stats', '.explore'].forEach((g) => $$(`${g} > *`).forEach((el, i) => {
    el.classList.add('reveal');
    el.style.setProperty('--d', `${i * 90}ms`);
  }));
  const io = new IntersectionObserver((es) => es.forEach((e) => {
    if (!e.isIntersecting) return;
    e.target.classList.add('in');
    io.unobserve(e.target);
    if (e.target.parentElement && e.target.parentElement.matches('.stats')) countUp();
  }), { threshold: 0.15 });
  $$('.reveal').forEach((el) => io.observe(el));
  $$('.explore a').forEach((c) => {
    c.classList.add('spot');
    c.addEventListener('pointermove', (e) => {
      const r = c.getBoundingClientRect();
      c.style.setProperty('--mx', `${e.clientX - r.left}px`);
      c.style.setProperty('--my', `${e.clientY - r.top}px`);
    });
  });

  /* ----- phone tilt following the pointer ----- */
  const hero = $('.hero-l'), phone = $('.phone');
  if (hoverable && !still && hero && phone) {
    hero.addEventListener('pointermove', (e) => {
      const r = phone.getBoundingClientRect();
      const x = (e.clientX - (r.left + r.width / 2)) / innerWidth, y = (e.clientY - (r.top + r.height / 2)) / innerHeight;
      phone.style.transform = `perspective(900px) rotateY(${x * 14}deg) rotateX(${-y * 12}deg)`;
    });
    hero.addEventListener('pointerleave', () => { phone.style.transform = ''; });
  }

  /* ----- live stats (API optional) + count-up ----- */
  const targets = { sAgents: 4, sEval: 10, sLimit: 15000, sZero: 0 };
  let evalTotal = 10, counted = false;
  const st = $('.stats');
  function countUp() {
    if (counted) return;
    counted = true;
    const set = (id, v, suffix = '') => {
      const el = $('#' + id);
      if (!el) return;
      if (still) { el.textContent = v.toLocaleString() + suffix; return; }
      S.countTo(el, v, 1400);
      if (suffix) setTimeout(() => { el.textContent = v.toLocaleString() + suffix; }, 1500);
    };
    set('sAgents', targets.sAgents); set('sEval', targets.sEval, `/${evalTotal}`); set('sLimit', targets.sLimit); set('sZero', targets.sZero);
  }
  if (!still) $$('.stats b').forEach((b) => { b.dataset.v = 0; b.textContent = '0'; });
  const [ev, cfg] = await Promise.all([S.api('/api/eval'), S.api('/api/config')]);
  const r = ev.results || [];
  if (r.length) { targets.sEval = r.filter((x) => x.passed).length; evalTotal = r.length; }
  if (cfg.spend_limit_pkr) targets.sLimit = cfg.spend_limit_pkr;
  document.getElementById('offline')?.remove();       // the landing page is informational: no backend banner
  if (still || (st && st.classList.contains('in'))) countUp();
  // safety net: numbers must never stay at 0 if the observer did not fire
  setTimeout(() => { if (!counted && st && st.getBoundingClientRect().top < innerHeight) countUp(); }, 2500);

  /* ----- live chat demo: three scenes, typed and looped ----- */
  const demo = $('#demo'), agentEl = $('#demoAgent');
  if (!demo || still) return;
  const opts = (a) => a.map((t, i) => `<div class="opt"><i>${i + 1}</i> ${t}</div>`).join('');
  const yn = '<div class="yn"><span class="y">Yes, confirm</span><span class="n">No</span></div>';
  const scenes = [
    { agent: 'Home Services', steps: [['u', 'I need an electrician in DHA tomorrow'], ['a', 'Electrician in DHA, Mon 7 Dec:' + opts(['Amna Farooqui · ★ 4.89 · Verified', 'Faisal Memon · ★ 3.68 · Verified'])], ['u', '1'], ['a', 'Please confirm: Electrician, Mon 7 Dec at 17:00.' + yn], ['u', 'yes'], ['a', 'Booked! Your booking ID is SB000001.<br><span class="done">✓ Saved to your bookings</span>']] },
    { agent: 'Health Visits', steps: [['u', 'mujhe kal subah dentist chahiye'], ['a', 'Dental Check-up, Tue 8 Dec (behtareen rating pehle):' + opts(['Asad Khan · ★ 4.81 · Verified', 'Laiba Mirza · ★ 3.87 · Verified'])], ['u', '1'], ['a', 'Please confirm: Dental Check-up, Tue 8 Dec at 09:00.' + yn]] },
    { agent: 'Policy & Support', steps: [['u', "What if the provider doesn't show up?"], ['a', 'Full refund if the provider does not arrive within 60 minutes of the booked slot.<br><span class="done">✓ Quoted from the Sahulat policy</span>']] },
  ];
  const bubble = (cls, html) => { const d = document.createElement('div'); d.className = `b ${cls} pop`; d.innerHTML = html; demo.appendChild(d); return d; };
  async function typeUser(text) {
    const b = bubble('u', '');
    b.classList.add('caret');
    for (const ch of text) { b.textContent += ch; await sleep(26 + Math.random() * 30); }
    b.classList.remove('caret');
  }
  async function agentSay(who, html) {
    const t = bubble('a', '<span class="typing-dots"><i></i><i></i><i></i></span>');
    await sleep(850);
    t.innerHTML = `<span class="who">${who}</span>${html}`;
  }
  const visible = async () => { while (document.hidden) await sleep(400); };
  await sleep(splash ? 2300 : 900);
  for (let n = 0; ; n = (n + 1) % scenes.length) {
    const sc = scenes[n];
    demo.innerHTML = '';
    agentEl.textContent = `${sc.agent} agent`;
    for (const [who, text] of sc.steps) {
      await visible();
      if (who === 'u') await typeUser(text); else await agentSay(sc.agent, text);
      await sleep(650);
    }
    await sleep(2600);
    demo.classList.add('fade-out');
    await sleep(500);
    demo.classList.remove('fade-out');
  }
});
