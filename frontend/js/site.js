/* Sub-page motion: staggered reveal + card spotlight. Progressive: the pages are complete without it. */
S.ready(() => {
  const { $$ } = S;
  ['.cards4', '.cards2', '.steps3', '.explore', '.flow'].forEach((g) => $$(`${g} > *`).forEach((el, i) => { el.classList.add('reveal'); el.style.setProperty('--d', `${i * 80}ms`); }));
  $$('.p-hero > *, .sec-h, .tcard, .archcard, .phone').forEach((el) => el.classList.add('reveal'));
  S.reveal();
  $$('.svc-card, .ag, .sf, .steps3 li').forEach((c) => {
    c.classList.add('spot');
    c.addEventListener('pointermove', (e) => { const r = c.getBoundingClientRect(); c.style.setProperty('--mx', `${e.clientX - r.left}px`); c.style.setProperty('--my', `${e.clientY - r.top}px`); });
  });
});
