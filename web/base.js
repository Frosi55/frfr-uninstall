const COMMON = {
  en: {
    dir: 'ltr', langSwitch: 'العربية', settings: 'Settings', accounts: 'My accounts', cancel: 'Cancel', close: 'Close', failed: 'That did not work',
    theme: { light: 'Light', auto: 'Match system', dark: 'Dark' }, setTheme: 'Theme', setLang: 'Language',
    acc: { sub: 'Follow me for new tools and updates.', open: 'Open', instagram: 'Instagram', github: 'GitHub' }
  },
  ar: {
    dir: 'rtl', langSwitch: 'English', settings: 'الإعدادات', accounts: 'حساباتي', cancel: 'إلغاء', close: 'إغلاق', failed: 'ما ضبطت',
    theme: { light: 'فاتح', auto: 'حسب النظام', dark: 'داكن' }, setTheme: 'المظهر', setLang: 'اللغة',
    acc: { sub: 'تابعني عشان توصلك الأدوات الجديدة والتحديثات.', open: 'فتح', instagram: 'انستقرام', github: 'GitHub' }
  }
};

const svg = name => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ''}</svg>`;
const $ = id => document.getElementById(id);
const api = () => window.pywebview.api;
const media = window.matchMedia('(prefers-color-scheme: dark)');

let S = null;
let theme = 'auto';
let lang = 'en';
let toastTimer = null;

const T = () => TEXT[lang];
const C = () => COMMON[lang];
const get = path => path.split('.').reduce((o, k) => (o ? o[k] : undefined), T()) ?? path.split('.').reduce((o, k) => (o ? o[k] : undefined), C());
const ltr = s => `\u2066${s}\u2069`;

/* Names of apps and files come from the PC, so text is always set as text and never as HTML. */
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === 'icon') node.innerHTML = svg(value);
    else if (key === 'on') node.addEventListener('click', value);
    else if (key === 'class') node.className = value;
    else node[key] = value;
  }
  node.append(...children.filter(c => c !== null && c !== undefined && c !== false));
  return node;
}

const button = (label, on, cls = '', icon = null) =>
  el('button', { class: `btn ${cls}`, on }, icon && el('i', { icon }), el('span', { textContent: label }));

function toggle(value, on, label, disabled = false) {
  const node = el('button', { class: `switch${value ? ' on' : ''}`, disabled, on: () => on(!value) });
  node.setAttribute('role', 'switch');
  node.setAttribute('aria-checked', String(!!value));
  node.setAttribute('aria-label', label);
  return node;
}

function size(bytes) {
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let i = 0;
  let n = Number(bytes) || 0;
  while (n >= 1024 && i < 4) { n /= 1024; i++; }
  return ltr(`${n.toLocaleString('en-US', { maximumFractionDigits: n < 10 && i > 1 ? 1 : 0 })} ${units[i]}`);
}

function toast(text) {
  $('toast').textContent = text;
  $('toast').classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $('toast').classList.add('hidden'), 2600);
}

function closeModal() {
  $('modal').replaceChildren();
}

function openModal(title, body, foot, wide = false) {
  const box = el('div', { class: `modal${wide ? ' wide' : ''}` }, el('h3', { textContent: title }), ...body, el('div', { class: 'foot' }, ...foot));
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-modal', 'true');
  $('modal').replaceChildren(el('div', { class: 'back' }, box));
  foot[0].focus();
}

const para = text => el('p', { textContent: text });

function keepScroll(box, ...nodes) {
  const top = box.scrollTop;
  box.replaceChildren(...nodes.filter(Boolean));
  box.scrollTop = top;
}

function setRow(title, text, control) {
  return el('div', { class: 'set-row' }, el('div', {}, el('b', { textContent: title }), text ? el('p', { class: 'muted small', textContent: text }) : null), control);
}

function applyTheme(next) {
  theme = next;
  const dark = theme === 'dark' || (theme === 'auto' && media.matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  document.querySelectorAll('button[data-theme]').forEach(b => b.classList.toggle('on', b.dataset.theme === theme));
}

function applyLang(next) {
  lang = TEXT[next] ? next : 'en';
  document.documentElement.lang = lang;
  document.documentElement.dir = C().dir;
  document.querySelectorAll('[data-t]').forEach(n => { n.textContent = get(n.dataset.t); });
  document.querySelectorAll('[data-tt]').forEach(n => { n.title = get(n.dataset.tt); });
  document.querySelectorAll('[data-lang]').forEach(b => b.classList.toggle('on', b.dataset.lang === lang));
  $('lang').textContent = C().langSwitch;
  $('version').textContent = `${document.title} ${S.version}`;
  const c = C();
  $('accountList').replaceChildren(...S.links.map(link => el('div', { class: 'account' },
    el('div', { class: `acc-icon ${link.id}`, icon: link.id }),
    el('div', { class: 'info' }, el('b', { textContent: c.acc[link.id] }), el('div', { class: 'muted small' }, el('bdi', { textContent: link.handle }))),
    button(c.acc.open, () => api().open_link(link.id), 'small'))));
  render();
}

function setLang(next) {
  applyLang(next);
  api().set_lang(next);
}

function show(name) {
  document.querySelectorAll('#nav button').forEach(b => b.classList.toggle('on', b.dataset.view === name));
  document.querySelectorAll('.view').forEach(v => v.classList.toggle('hidden', v.id !== `v-${name}`));
}

async function init() {
  document.querySelectorAll('[data-icon]').forEach(n => { n.innerHTML = svg(n.dataset.icon); });
  S = await api().state();
  applyTheme(S.theme);
  applyLang(S.lang);
  media.addEventListener('change', () => applyTheme(theme));
  document.querySelectorAll('button[data-theme]').forEach(b => b.addEventListener('click', () => { applyTheme(b.dataset.theme); api().set_theme(theme); }));
  document.querySelectorAll('[data-lang]').forEach(b => b.addEventListener('click', () => setLang(b.dataset.lang)));
  $('lang').addEventListener('click', () => setLang(lang === 'ar' ? 'en' : 'ar'));
  document.querySelectorAll('#nav button').forEach(b => b.addEventListener('click', () => show(b.dataset.view)));
  ready();
}

const begin = () => (window.pywebview && window.pywebview.api ? init() : window.addEventListener('pywebviewready', init, { once: true }));
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', begin);
else begin();
