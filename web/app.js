const MONTHS = 90;
const BIG = 1024 ** 3;
let data = null;
let filter = 'all';
let sort = 'size';
let query = '';
const picked = new Set();

const days = a => Math.floor((Date.now() / 1000 - a.used) / 86400);

function visible() {
  const q = query.trim().toLowerCase();
  const list = data.apps.filter(a => (!q || `${a.name} ${a.publisher}`.toLowerCase().includes(q))
    && (filter === 'all' || (filter === 'big' ? a.size >= BIG : a.used && days(a) >= MONTHS)));
  const by = { size: (a, b) => b.size - a.size, used: (a, b) => (a.used || Infinity) - (b.used || Infinity), name: () => 0 }[sort];
  return list.sort((a, b) => by(a, b) || a.name.localeCompare(b.name));
}

function appRow(a) {
  const t = T();
  const box = el('input', { type: 'checkbox', class: 'check', checked: picked.has(a.id) });
  box.addEventListener('change', () => { box.checked ? picked.add(a.id) : picked.delete(a.id); renderFoot(); });
  return el('label', { class: 'item mid-row' }, box,
    el('div', { class: 'info' }, el('b', {}, el('bdi', { textContent: a.name })),
      el('p', {}, el('bdi', { textContent: a.publisher }), a.publisher ? ' · ' : '', a.used ? t.used(days(a)) : t.unknown)),
    el('div', { class: 'right' },
      a.used && days(a) >= MONTHS ? el('span', { class: 'tag warn', textContent: t.stale }) : null,
      el('b', { textContent: a.size ? size(a.size) : '—' })));
}

function renderFoot() {
  const foot = $('foot');
  if (!foot) return;
  const t = T();
  const chosen = data.apps.filter(a => picked.has(a.id));
  foot.classList.toggle('hidden', !chosen.length);
  foot.replaceChildren(el('b', { class: 'grow', textContent: t.picked(chosen.length, size(chosen.reduce((n, a) => n + a.size, 0))) }),
    button(t.clear, () => { picked.clear(); render(); }), button(t.remove, () => ask(chosen), 'danger', 'trash'));
}

function renderList() {
  const list = $('list');
  const shown = visible();
  keepScroll(list, data.loading && !data.apps.length ? el('p', { class: 'empty', textContent: T().loading })
    : shown.length ? el('div', { class: 'list' }, ...shown.map(appRow)) : el('p', { class: 'empty', textContent: T().empty }));
  $('total').textContent = T().count(shown.length, size(shown.reduce((n, a) => n + a.size, 0)));
}

function ask(chosen) {
  const t = T();
  openModal(t.ask.title(chosen.length), [para(t.ask.text), el('div', { class: 'picks' }, ...chosen.map(a => el('div', { class: 'pick' }, el('bdi', { textContent: a.name }))))],
    [button(C().cancel, closeModal), button(t.ask.go, async () => {
      closeModal();
      if (await api().uninstall(chosen.map(a => a.id))) picked.clear();
      else toast(C().failed);
      poll(true);
    }, 'danger')]);
}

function renderBrowse(view) {
  const t = T();
  const search = el('input', { class: 'field grow', placeholder: t.search, value: query });
  search.addEventListener('input', () => { query = search.value; renderList(); });
  const seg = el('div', { class: 'seg' }, ...['all', 'unused', 'big'].map(f => el('button', { class: f === filter ? 'on' : '', textContent: t[f], on: () => { filter = f; render(); } })));
  const order = el('select', { class: 'field' }, ...Object.entries(t.sort).map(([v, name]) => el('option', { value: v, textContent: name })));
  order.value = sort;
  order.addEventListener('change', () => { sort = order.value; renderList(); });
  view.replaceChildren(
    el('div', { class: 'head row' }, el('div', {}, el('h1', { textContent: t.title }), el('p', { class: 'muted', id: 'total' }))),
    ...(data.admin ? [] : [el('div', { class: 'notice' }, para(t.admin), button(t.adminGo, async () => { if (!await api().run_as_admin()) toast(C().failed); }, 'small'))]),
    el('div', { class: 'tools' }, search, seg, order),
    el('div', { class: 'scroll', id: 'list' }), el('div', { class: 'foot-bar hidden', id: 'foot' }));
  renderList();
  renderFoot();
}

function renderJob(view) {
  const t = T();
  const job = data.job;
  const cls = { removed: 'ok', kept: 'warn', broken: 'bad' };
  const apps = el('div', { class: 'list' }, ...job.apps.map(a => el('div', { class: 'item plain' },
    el('div', { class: 'info' }, el('b', {}, el('bdi', { textContent: a.name })), el('span', { class: `tag ${cls[a.status] || ''}`, textContent: t.status[a.status] })))));
  const chosen = job.items.filter(i => i.selected);
  const buttons = [];
  const body = [apps];
  const close = async () => { await api().close_job(); poll(true); };
  if (job.phase === 'running') {
    body.unshift(el('div', { class: 'notice' }, para(t.hint), button(t.skip, () => api().skip(), 'small')));
    if (job.apps.some(a => a.status === 'waiting')) buttons.push(button(t.stop, () => api().stop()));
  }
  if (job.phase === 'review') {
    body.push(el('h2', { class: 'section-title', textContent: job.items.length ? t.found : t.clean }));
    if (job.items.length) {
      body.push(el('div', { class: 'list' }, ...job.items.map((item, i) => {
        const box = el('input', { type: 'checkbox', class: 'check', checked: item.selected, disabled: !item.selectable });
        box.addEventListener('change', async () => { await api().select(i, box.checked); poll(true); });
        return el('label', { class: 'item mid-row' }, box,
          el('div', { class: 'info' }, el('bdi', { class: 'small', textContent: item.path }), para(`${t.kind[item.kind]} · ${item.app}`)),
          el('div', { class: 'right' }, item.selectable ? null : el('span', { class: 'tag warn', textContent: t.needAdmin }), item.kind === 'registry' ? null : el('b', { textContent: size(item.size) })));
      })));
    }
    buttons.push(button(t.finish, close, job.items.length ? '' : 'primary'));
    if (chosen.length) buttons.push(button(t.removeLeft(chosen.length), () => openModal(t.sure.title, [para(t.sure.text)],
      [button(C().cancel, closeModal), button(t.sure.go, async () => { closeModal(); await api().remove(); poll(true); }, 'danger')]), 'danger', 'trash'));
  }
  if (job.phase === 'done') {
    const r = job.result;
    body.unshift(el('div', { class: 'summary' }, el('div', { class: 'words' }, el('h2', { textContent: t.result({ ...r, size: size(r.freed) }) }), r.skipped ? para(t.skipped(r.skipped)) : null)));
    if (r.backup) buttons.push(button(t.backups, () => api().open_backups()));
    buttons.push(button(t.finish, close, 'primary'));
  }
  const old = view.querySelector('#jobBody');
  const top = old ? old.scrollTop : 0;
  const box = el('div', { class: 'scroll', id: 'jobBody' }, ...body);
  view.replaceChildren(el('div', { class: 'head row' }, el('h1', { textContent: t.job[job.phase] }), el('div', { class: 'head-btns' }, ...buttons)), box);
  box.scrollTop = top;
}

function render() {
  if (!data) return;
  const view = $('v-apps');
  data.job ? renderJob(view) : renderBrowse(view);
}

async function poll(force) {
  const next = await api().read();
  const before = data;
  if (!force && JSON.stringify(next) === JSON.stringify(before)) return;
  data = next;
  if (force || !before || next.job || before.job || next.admin !== before.admin) render();
  else { renderList(); renderFoot(); }
}

function ready() {
  poll(true);
  setInterval(() => poll(false), 800);
}
