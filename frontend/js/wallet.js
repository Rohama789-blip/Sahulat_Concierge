S.ready(async () => {
  const me = S.profile(), sid = S.getSid() || '';
  const r = await S.api(`/api/wallet?customer_id=${encodeURIComponent(me.cid)}&session_id=${encodeURIComponent(sid)}`);
  if (r.error) { S.toast(r.error, 'err'); return; }
  S.countTo(S.$('#bal'), r.balance);
  S.countTo(S.$('#spent'), r.spent);
  S.countTo(S.$('#lim'), r.limit);
  const pct = Math.min(100, (r.spent / r.limit) * 100);
  S.$('#pct').textContent = Math.round(pct) + '% used';
  const m = S.$('#meter');
  m.classList.toggle('hot', pct > 80);
  requestAnimationFrame(() => { m.firstElementChild.style.width = pct + '%'; });
  const mem = Object.entries(r.memory || {});
  S.$('#mem').innerHTML = mem.length
    ? mem.map(([k, v]) => `<span><em>${S.esc(k)}</em>${S.esc(v)}</span>`).join('')
    : '<span class="mut" style="background:none">Nothing yet. Chat with the concierge and it will remember your area and language.</span>';
  S.$('#charges').innerHTML = r.charges.length
    ? r.charges.map((c) => `<tr><td>${S.esc(c.charge_id)}</td><td>${S.esc(c.booking_id || '-')}</td><td><b>PKR ${S.esc(c.amount_pkr)}</b></td><td>${S.esc(c.method)}</td></tr>`).join('')
    : '<tr><td colspan="4" class="mut" style="text-align:center;padding:28px">No wallet charges yet.</td></tr>';
});
