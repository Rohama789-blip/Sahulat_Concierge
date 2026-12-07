S.ready(async () => {
  const r = await S.api('/api/policies'), box = S.$('#faq'), q = S.$('#q');
  if (!r.sections) {
    box.innerHTML = '<div class="card empty"><h3>Could not load policies</h3><p>Is the backend running?</p></div>';
    return;
  }
  const rx = (k) => new RegExp('(' + k.replace(/[^\w\s]/g, '\\$&') + ')', 'ig');
  const hl = (t, k) => (k ? S.esc(t).replace(rx(S.esc(k)), '<mark>$1</mark>') : S.esc(t));
  const draw = () => {
    const k = q.value.trim();
    let any = false;
    box.innerHTML = r.sections.map((s, n) => {
      const items = s.items.filter((i) => !k || (i + ' ' + s.title).toLowerCase().includes(k.toLowerCase()));
      if (!items.length) return '';
      any = true;
      return `<details class="card faq" ${k || n === 0 ? 'open' : ''}><summary>${S.esc(s.title)} <span class="badge">${items.length}</span></summary><ul>${items.map((i) => `<li><span>${hl(i, k)}</span><a class="btn ghost sm" href="chat.html?say=${encodeURIComponent(i)}">Ask AI</a></li>`).join('')}</ul></details>`;
    }).join('');
    if (!any) box.innerHTML = `<div class="card empty"><h3>No results for "${S.esc(k)}"</h3><p>Try another word, or ask the assistant.</p><a class="btn" href="chat.html?say=${encodeURIComponent(k)}">Ask the assistant</a></div>`;
  };
  draw();
  q.oninput = draw;
});
