S.ready(async () => {
  const { $, esc } = S;
  let tab = 'trace';

  async function trace() {
    const sid = S.getSid();
    if (!sid) return `<div class="card empty"><div class="big">${S.icon('pulse')}</div><h3>No conversation yet</h3><p>Chat with the concierge, then come back to see every agent step and tool call.</p><a class="btn" href="chat.html">Open concierge</a></div>`;
    const r = await S.api('/api/trace?session_id=' + encodeURIComponent(sid));
    const ev = r.events || [];
    if (!ev.length) return '<div class="card empty"><h3>No trace events yet</h3><p>Send a message in the concierge first.</p></div>';
    const turns = [];
    ev.forEach((e) => {
      if (e.kind === 'message' && e.name === 'user_message') turns.push({ text: e.detail && e.detail.text, items: [] });
      if (!turns.length) turns.push({ text: '', items: [] });
      turns[turns.length - 1].items.push(e);
    });
    const tools = ev.filter((e) => e.kind === 'tool').length, ms = ev.reduce((a, e) => a + (e.latency_ms || 0), 0);
    return `<div class="row wrap" style="margin-bottom:6px"><span class="badge">${ev.length} events</span><span class="badge ok">${tools} tool calls</span><span class="badge vio">${turns.length} turns</span><span class="badge wait">${Math.round(ms)} ms in tools and replies</span></div>`
      + turns.map((t, n) => `<div class="turn-h">Turn ${n + 1}${t.text ? ' · “' + esc(String(t.text).slice(0, 80)) + '”' : ''}</div><div class="tl">${t.items.map((e, i) => `<div class="ev ${esc(e.kind)}" style="--i:${i}"><div class="row wrap"><span class="k">${esc(e.kind)}</span><b>${esc(e.name)}</b><span class="mut sm">${esc(e.agent || '')}</span><span class="grow"></span>${e.latency_ms != null ? `<span class="mut sm">${esc(e.latency_ms)} ms</span>` : ''}</div><code>${esc(JSON.stringify(e.detail))}</code></div>`).join('')}</div>`).join('');
  }

  async function evaluation() {
    const r = (await S.api('/api/eval')).results || [];
    if (!r.length) return '<div class="card empty"><h3>No evaluation results</h3><p>Run <code>python -m eval.run_eval</code> in the backend.</p></div>';
    const pass = r.filter((x) => x.passed).length, checks = r.reduce((a, x) => a + x.checks, 0), failed = r.reduce((a, x) => a + x.failures.length, 0);
    const avg = r.reduce((a, x) => a + x.avg_turn_ms, 0) / r.length, max = Math.max(...r.map((x) => x.avg_turn_ms));
    return `<div class="grid g4" style="margin-bottom:18px">
      <div class="card pad row"><div class="ring" style="--p:${(pass / r.length) * 100}"><b>${pass}/${r.length}</b></div><div><b>Scenarios passed</b><div class="mut sm">${Math.round((pass / r.length) * 100)}% pass rate</div></div></div>
      <div class="card pad"><span class="mut sm">Assertions</span><div class="big-num">${checks - failed}/${checks}</div></div>
      <div class="card pad"><span class="mut sm">Avg latency per turn</span><div class="big-num">${avg.toFixed(1)}<small class="mut" style="font-size:16px"> ms</small></div></div>
      <div class="card pad"><span class="mut sm">LLM cost in this run</span><div class="big-num">$${r.reduce((a, x) => a + x.cost_usd, 0).toFixed(4)}</div><span class="mut sm">rules path, LLM off</span></div></div>
      <div class="card tw"><table><thead><tr><th>ID</th><th>Scenario</th><th>Turns</th><th>Tools</th><th>Latency</th><th>Result</th></tr></thead><tbody>${r.map((x) => `<tr><td><b>${esc(x.id)}</b></td><td>${esc(x.category)}<div class="mut sm">${esc(x.title)}</div></td><td>${x.turns}</td><td>${x.tool_calls}</td><td><div class="lat" title="${x.avg_turn_ms} ms/turn"><i style="width:${Math.max(6, (x.avg_turn_ms / max) * 100)}%"></i></div><span class="mut sm">${x.avg_turn_ms} ms</span></td><td>${S.badge(x.passed ? 'PASS' : 'FAIL')}</td></tr>`).join('')}</tbody></table></div>`;
  }

  async function logs() {
    const r = await S.api('/api/logs');
    return `<div class="row between" style="margin-bottom:10px"><span class="mut sm">Last ${(r.lines || []).length} log lines · phone, e-mail and CNIC are redacted</span><button class="btn ghost sm" id="refresh" type="button">Refresh</button></div><div class="term">${esc((r.lines || []).join('\n')) || 'No log lines yet.'}</div>`;
  }

  async function render() {
    const v = $('#view');
    v.innerHTML = '<div class="skeleton" style="height:120px"></div>';
    v.innerHTML = await ({ trace, eval: evaluation, logs }[tab])();
    v.style.animation = 'none'; void v.offsetWidth; v.style.animation = '';
    $('#refresh')?.addEventListener('click', render);
  }
  $('#seg').onclick = (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    S.$$('#seg button').forEach((x) => x.classList.toggle('on', x === b));
    tab = b.dataset.t;
    render();
  };
  const q = new URLSearchParams(location.search).get('tab');
  if (['trace', 'eval', 'logs'].includes(q)) { tab = q; S.$$('#seg button').forEach((x) => x.classList.toggle('on', x.dataset.t === q)); }
  render();
});
