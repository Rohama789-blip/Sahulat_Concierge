S.ready(async () => {
  const list = S.$('#list'), q = S.$('#q');
  const next = new URLSearchParams(location.search).get('next') || 'chat.html';
  const safeNext = /^[a-z]+\.html(\?[^\s]*)?$/i.test(next) ? next : 'chat.html';   // never redirect to another site
  const cs = await S.api('/api/customers');
  if (!Array.isArray(cs)) {
    list.innerHTML = '<div class="empty card" style="grid-column:1/-1"><h3>Backend not reachable</h3><p>Start the API (python app.py) and reload.</p></div>';
    return;
  }
  const me = S.profile();
  const draw = () => {
    const t = q.value.trim().toLowerCase();
    const rows = cs.filter((c) => !t || `${S.nameOf(c.id)} ${c.id} ${c.area} ${c.lang}`.toLowerCase().includes(t));
    list.innerHTML = rows.length ? rows.map((c, i) => `<button class="pcard" style="animation:pageIn .4s both;animation-delay:${Math.min(i, 12) * 30}ms" data-id="${S.esc(c.id)}"><div class="row"><span class="avatar" style="width:48px;height:48px">${S.AVATAR(c.id)}</span><span class="grow"><b>${S.esc(S.nameOf(c.id))}${me && me.cid === c.id ? ' ' + S.badge('current') : ''}</b><span class="mut sm">${S.esc(c.id)} · ${S.esc(c.area)}</span><br><span class="badge vio">${S.esc(c.lang)}</span></span></div></button>`).join('')
      : '<div class="empty" style="grid-column:1/-1"><h3>No profile matches</h3></div>';
  };
  draw();
  q.oninput = draw;
  list.onclick = (e) => {
    const b = e.target.closest('.pcard');
    if (!b) return;
    const c = cs.find((x) => x.id === b.dataset.id);
    S.setProfile({ cid: c.id, area: c.area, lang: c.lang });
    location.href = safeNext;
  };
});
