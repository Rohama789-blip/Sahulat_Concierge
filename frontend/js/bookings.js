S.ready(async () => {
  const me = S.profile();
  let rows = [], filter = 'all';
  const icoFor = (n) => (/dent|doctor|health|check|consult|clinic|gp/i.test(n) ? ['heart', 'b'] : ['wrench', '']);
  const say = (t) => 'chat.html?say=' + encodeURIComponent(t);
  function draw() {
    const list = S.$('#list'), v = rows.filter((b) => filter === 'all' || b.status === filter);
    list.innerHTML = v.length ? v.map((b, i) => {
      const [ic, c] = icoFor(b.service_name), open = b.status === 'Confirmed';
      return `<article class="card bk" style="--i:${i}"><div class="ico ${c}">${S.icon(ic)}</div>
        <div><h4>${S.esc(b.service_name)} ${S.badge(b.status)} ${S.badge(b.payment_status || '-')}</h4><div class="mut sm">${S.esc(b.booking_id)} · ${S.esc(b.area)} · ${S.esc(b.scheduled_date)} at ${S.esc(b.slot)} · PKR ${S.esc(b.est_min_pkr)}–${S.esc(b.est_max_pkr)}</div></div>
        <div class="acts">${open ? `<a class="btn sm" href="${say('pay ' + b.booking_id + ' with wallet')}">Pay with wallet</a><a class="btn danger sm" href="${say('cancel booking ' + b.booking_id)}">Cancel</a>` : ''}<a class="btn ghost sm" href="${say('refund policy for ' + b.booking_id)}">Refund help</a></div></article>`;
    }).join('')
      : `<div class="card empty"><div class="big">${S.icon('cal')}</div><h3>No ${filter === 'all' ? '' : filter.toLowerCase() + ' '}bookings yet</h3><p>Ask the concierge to book a service and it will show up here.</p><a class="btn" href="chat.html?new=1">Start a booking</a></div>`;
  }
  const r = await S.api('/api/bookings?customer_id=' + encodeURIComponent(me.cid));
  if (r.error) { S.toast(r.error, 'err'); return; }
  rows = r.bookings || [];
  draw();
  S.$('#tickets').innerHTML = (r.tickets || []).length
    ? r.tickets.map((t) => `<div class="card pad row between"><div><b>${S.esc(t.ticket_id)}</b><div class="mut sm">${S.esc(t.kind)}</div></div>${S.badge(t.status)}</div>`).join('')
    : '<div class="card empty">No tickets. Complaints and refunds you confirm are escalated here.</div>';
  S.$('#seg').onclick = (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    S.$$('#seg button').forEach((x) => x.classList.toggle('on', x === b));
    filter = b.dataset.f;
    draw();
  };
});
