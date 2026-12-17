import { controlPanel, reviewPanel } from './control-ui.js';
import { apiGet } from '#app/data/api-client.js';
import { el, svg } from '#app/lib/dom.js';
import { formatMoney } from '#app/lib/format.js';
import { known, numeric, percent, hours, plain, periodParams, partialSuffix, mergeAccounts, projectFigures, historyRange, accountProjects, visibleAccounts, catalogAccount } from './model.js?v=20261216-project-scope';

const root = document.getElementById('profitability');
const { level, account, project, today } = root.dataset;
const content = document.getElementById('profit-content');
const status = document.getElementById('profit-status');
const form = document.getElementById('profit-period');
const month = document.getElementById('profit-month');
const year = document.getElementById('profit-year');
const dialog = document.getElementById('profit-source-dialog');
const note = document.getElementById('profit-period-note');
let selection = {};
let sequence = 0;
let lifecycle = null;
let clockifyFrom = null;
let revenueFrom = null;
let dataIssues = [];
let clientCatalog = null;
let workforceSource = null;
let operationalSource = null;
let commercialSource = null;
let controlReport = null;
let projectCatalog = null;
// Lifecycle = months with both registered hours and revenue, for every project, active or closed.
const cycleRange = () => clockifyFrom && revenueFrom ? historyRange(today, clockifyFrom > revenueFrom ? clockifyFrom : revenueFrom) : null;
const money = value => known(value) ? formatMoney(Number(value)) : 'Pendiente';
const value = (v, kind = 'money', partial = false) => (kind === 'percent' ? percent(v) : kind === 'hours' ? hours(v) : money(v)) + partialSuffix(v, partial);
const paths = {
  chart: 'M4 20V4m0 16h17M8 16v-5m5 5V7m5 9V3',
  account: 'M4 21V5l8-2v18m0-12h8v12M7 8h2m-2 4h2m-2 4h2m6-3h2m-2 4h2',
  cost: 'M4 6c0-4 16-4 16 0s-16 4-16 0Zm0 0v12c0 4 16 4 16 0V6M4 12c0 4 16 4 16 0',
  margin: 'M6 18 18 6M8 6a2 2 0 1 0-4 0 2 2 0 0 0 4 0m12 12a2 2 0 1 0-4 0 2 2 0 0 0 4 0',
  clock: 'M12 7v5l4 2M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0',
  file: 'M14 3H5v18h14V8l-5-5Zm0 0v5h5M8 12h8m-8 4h6',
};
const icon = name => svg('svg', { viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': 1.7, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' }, svg('path', { d: paths[name] || paths.file }));
root.querySelector('[data-profit-icon]').append(icon('chart'));

function href(kind, extra = {}) {
  const url = new URL(root.dataset[`${kind}Url`], location.origin);
  const query = { ...selection, modo: form.querySelector('input[name="mode"]:checked')?.value || 'annual', ...extra };
  for (const [key, v] of Object.entries(query)) if (v !== '' && v != null) url.searchParams.set(key, v);
  return url.pathname + url.search;
}
function navigation() {
  const crumbs = document.getElementById('profit-breadcrumbs');
  crumbs.replaceChildren(el('a', { href: '/operativa/', text: 'Operativa' }), el('span', { text: '/' }), el('a', { href: href('portfolio'), text: 'Portafolio' }));
  if (account) crumbs.append(el('span', { text: '/' }), el(level === 'account' ? 'span' : 'a', { href: level === 'project' ? href('account', { nombre: account }) : null, text: account, 'aria-current': level === 'account' ? 'page' : null }));
  if (project) crumbs.append(el('span', { text: '/' }), el('span', { text: project, 'aria-current': 'page' }));
  document.getElementById('profit-title').textContent = level === 'portfolio' ? 'Portafolio de cuentas' : level === 'account' ? account : project;
  document.getElementById('profit-tabs').replaceChildren(...[
    ['portfolio', 'Portafolio'], ['account', 'Estado de la cuenta'], ['project', 'Estado del proyecto'],
  ].map(([kind, label]) => {
    const enabled = kind === 'portfolio' || kind === 'account' && account || kind === 'project' && project;
    return el(enabled ? 'a' : 'span', { href: enabled ? href(kind, { nombre: kind !== 'portfolio' ? account : '', id: kind === 'project' ? project : '' }) : null, 'aria-current': kind === level ? 'page' : null, 'aria-disabled': !enabled ? 'true' : null, text: label });
  }));
}
function card(label, amount, kind, explanation, name = 'chart', partial = false, tone = '') {
  const info = help(label, explanation);
  return el('article', { class: `profit-metric ${tone ? `profit-tone-${tone}` : ''}` },
    el('span', { class: 'profit-metric-icon' }, icon(name)), el('div', {}, el('span', { class: 'profit-metric-label', text: label }), el('strong', { text: value(amount, kind, partial) })), info);
}
let helpSequence = 0;
function help(label, text) {
  const id = `profit-help-${++helpSequence}`;
  const button = el('button', { type: 'button', 'aria-label': `Información de ${label}`, 'aria-expanded': 'false', 'aria-describedby': id, text: 'i' });
  const tip = el('span', { class: 'profit-help-content', id, role: 'tooltip', hidden: true, text });
  const box = el('span', { class: 'profit-help' }, button, tip);
  let pinned = false, focused = false, hovered = false;
  const show = () => { const open = pinned || focused || hovered; tip.hidden = !open; button.setAttribute('aria-expanded', String(open)); };
  box.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') { hovered = true; show(); } });
  box.addEventListener('pointerleave', () => { hovered = false; show(); });
  button.addEventListener('focus', () => { focused = true; show(); });
  button.addEventListener('blur', () => { focused = false; pinned = false; show(); });
  button.addEventListener('click', () => { pinned = !pinned; if (!pinned) focused = hovered = false; show(); });
  button.addEventListener('keydown', e => { if (e.key === 'Escape') { pinned = focused = hovered = false; show(); e.preventDefault(); } });
  return box;
}
function panel(title, children, action = null) {
  const notes = [], badges = [];
  const body = children.filter(child => {
    if (!child?.classList?.contains('profit-footnote') && !child?.classList?.contains('profit-statement-foot')) return true;
    notes.push(child.querySelector('span')?.textContent || child.textContent);
    if (child.classList.contains('profit-statement-foot')) badges.push(...child.querySelectorAll('.profit-badge'));
    return false;
  });
  return el('section', { class: 'profit-panel' }, el('header', { class: 'profit-panel-heading' }, el('div', { class: 'profit-panel-title' }, el('h2', { text: title }), ...(notes.length ? [help(title, notes.join(' '))] : [])), el('div', { class: 'profit-panel-actions' }, ...badges, ...(action ? [action] : []))), ...body);
}
function table(headings, rows, name = '') {
  const table = el('table', { class: 'profit-table' }, el('thead', {}, el('tr', {}, ...headings.map((h, i) => el('th', { scope: 'col', class: i ? 'profit-number' : '', text: h })))), el('tbody', {}, ...rows));
  return el('div', { class: 'profit-table-scroll', role: 'region', tabindex: '0', 'aria-label': name || headings[0] }, table);
}
const pending = text => el('span', { class: 'profit-pending', title: text || 'Fuente pendiente de integrar', text: 'Pendiente' });
function cell(v, kind = 'money', partial = false) {
  return el('td', { class: `profit-number${!known(v) ? ' profit-cell-pending' : ''}`, text: value(v, kind, partial) });
}
const badge = (partial, missing = false) => el('span', { class: `profit-badge ${partial || missing ? 'profit-badge-warning' : ''}`, text: missing ? 'Sin datos' : partial ? 'Parcial' : 'Disponible' });
function detailsLink(label, path) { return el('a', { class: 'profit-text-link', href: path, text: label }); }

function sourceDialog(selected = '', projectFilter = '') {
  const sources = [
    ['Clientes', clientCatalog?.error || !clientCatalog ? 'Por importar' : 'Disponible', 'Catálogo propio de Rentabilidad. Los nombres no sustituyen los IDs oficiales ni confirman su relación con proyectos.', clientCatalog?.error || !clientCatalog ? 'pending' : 'available'],
    ['Planilla Máster', workforceSource?.available && !workforceSource.error ? 'Importada' : 'Pendiente', 'Altas, bajas, reingresos y banda vigente en la fecha de cada registro. Las contradicciones y la falta de histórico quedan pendientes.', workforceSource?.available && !workforceSource.error ? 'available' : 'pending'],
    ['Tarifas estándar anuales', workforceSource?.rate_years?.length ? `Ejercicios: ${workforceSource.rate_years.join(', ')}` : 'Por importar', 'Master rates conservado por año y revisión. La estimación operativa no incluye ajustes contables; una tarifa de otro ejercicio nunca sustituye a la faltante.', workforceSource?.rate_years?.length ? 'available' : 'pending'],
    ['DataRevenue', commercialSource?.available ? 'Referencia comercial importada' : 'Referencia comercial pendiente', 'Oportunidades, Project IDs, horas y margen reportados en la fuente. Precio original, costo comercial, descuentos, IDs oficiales y granularidad de horas siguen por confirmar.', commercialSource?.available ? 'available' : 'pending'],
    ['Clockify y tarifas históricas', 'Disponible con pendientes', 'Horas registradas y costo calculado con CrossMargen y bandas históricas. Los vínculos o tarifas faltantes conservan su marca de parcial.', 'available'],
    ['EVA / Azure', 'Disponible con pendientes', 'Plan de horas, avance, fechas y estado operativo. El presupuesto vigente no acredita por sí solo el KO original.', 'available'],
    ['Calculadora comercial', 'Por integrar', 'Venta aprobada, descuentos, horas, costos y margen de la versión original.', 'pending'],
    ['SOW / ODC', 'Por integrar', 'Contrato, entregables, vigencia y anexos autorizados.', 'pending'],
    ['KO inicial y cambios de alcance', 'Por integrar', 'Documento de KO original y cambios de alcance aprobados.', 'pending'],
    ['Calculadora operativa', operationalSource?.available ? 'Concentrado importado' : 'Por importar', 'Budget, Burn, saldo e inversiones del concentrado. Conserva revisiones y pendientes; el presupuesto original aprobado y el detalle por recurso siguen por confirmar.', operationalSource?.available ? 'available' : 'pending'],
    ['Acumulado del proyecto', 'Disponible con pendientes', 'Todas las horas registradas en Clockify y el revenue de DataRevenue del proyecto, desde el inicio de la cobertura local hasta fin de año. Incluye proyectos cerrados.', 'available'],
    ['Otros costos e inversiones', 'Por completar', 'Licencias, bonos y otros costos. Separación autorizada de inversión comercial y operativa; .000 se muestra sin repartir.', 'pending'],
  ];
  document.getElementById('profit-source-title').textContent = selected || 'Fuentes y pendientes';
  const review = controlReport?.available ? reviewPanel(controlReport, { filter: projectFilter, openProject: row => href('project', { nombre: row.account || account, id: row.id }) }) : null;
  const sourceColumn = el('section', { class: 'profit-source-column', 'aria-labelledby': 'profit-source-list-title' },
    el('h3', { id: 'profit-source-list-title', text: 'Fuentes de información' }),
    el('div', { class: 'profit-source-cards' }, ...sources.map(([title, state, explanation, availability]) => el('details', { class: 'profit-source' }, el('summary', {}, el('span', { class: 'profit-source-icon' }, icon('file')), el('h3', { text: title }), el('span', { class: `profit-badge ${availability === 'pending' ? 'profit-badge-warning' : ''}`, text: state })), el('p', { text: explanation })))));
  document.getElementById('profit-source-content').replaceChildren(
    ...(dataIssues.length ? [el('div', { class: 'profit-notice' }, ...dataIssues.map(text => el('p', { text })))] : []),
    el('div', { class: `profit-source-layout${review ? '' : ' profit-source-layout-only'}` }, ...(review ? [review] : []), sourceColumn),
  );
  dialog.showModal();
}
document.getElementById('profit-sources-open').addEventListener('click', () => sourceDialog());
document.getElementById('profit-sources-close').addEventListener('click', () => dialog.close());
dialog.addEventListener('keydown', event => { if (event.key === 'Escape') { dialog.close(); event.preventDefault(); } });
dialog.addEventListener('click', event => { if (event.target === dialog) { const r = dialog.getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close(); } });

function statement(entity) {
  const sourceButton = el('button', { type: 'button', class: 'profit-text-link', text: 'Consultar origen', onclick: () => sourceDialog('Origen del estado de resultados') });
  const fields = [
    ['Revenue publicado', entity.revenue, 'money', 'real'],
    ['Horas registradas', entity.hours, 'hours', 'real'],
    ['Costo de personal disponible', entity.cost, 'money', 'real'],
    ['Licencias', null, 'money', 'real'], ['Otros costos', null, 'money', 'real'],
    ['Utilidad bruta disponible', entity.gross_profit, 'money', 'total'],
    ['Margen bruto disponible', entity.margin, 'percent', 'total'],
    ['Inversión comercial', null, 'money', 'real'], ['Inversión operativa', null, 'money', 'real'],
    ['Contribución neta', null, 'money', 'total'],
  ];
  const headings = ['Concepto', 'Vendido', 'KO inicial', 'Real', 'Proyección'];
  const realIndex = 2;
  const rows = fields.map(([label, amount, kind, rowKind]) => el('tr', { class: rowKind === 'total' ? 'profit-statement-total' : '' },
    el('th', { scope: 'row', text: label }), ...Array.from({ length: headings.length - 1 }, (_, i) => i === realIndex ? cell(amount, kind, entity.partial && known(amount) && (rowKind === 'total' || label === 'Costo de personal disponible')) : el('td', { class: 'profit-number' }, pending()))));
  return panel('Estado de resultados', [table(headings, rows, 'Comparación del estado de resultados'), el('div', { class: 'profit-statement-foot' }, el('span', { text: '* Costos y resultados parciales. Licencias y otros costos pendientes de integrar.' }), badge(entity.partial))], sourceButton);
}
function columnsControl(wrapper) {
  const labels = ['Cuenta', 'Proyectos', 'Revenue', 'Costo', 'Utilidad bruta', 'Margen vendido', 'Margen real', 'Margen proyectado', 'Inv. comercial', 'Inv. operativa', 'Detalle'];
  const menu = el('details', { class: 'profit-columns' }, el('summary', { text: 'Columnas' }));
  const choices = el('div', { class: 'profit-column-choices' });
  labels.slice(1, -1).forEach((label, position) => {
    const index = position + 1;
    const input = el('input', { type: 'checkbox', checked: true });
    input.addEventListener('change', () => { for (const row of wrapper.querySelectorAll('tr')) if (row.children[index]) row.children[index].hidden = !input.checked; });
    choices.append(el('label', {}, input, label));
  });
  menu.append(choices);
  menu.addEventListener('keydown', event => { if (event.key === 'Escape') { menu.open = false; menu.querySelector('summary').focus(); } });
  return menu;
}

function renderPortfolio(accounts, report, margins) {
  const matched = mergeAccounts(accounts, margins.accounts || []);
  const totalRevenue = numeric(report?.revenue?.revenue ?? report?.revenue?.total);
  const costs = report?.costs;
  const hasCost = costs && (costs.complete || Number(costs.deduplicated_entries) > 0 || costs.projects?.some(p => known(p.cost) && Number(p.cost) !== 0));
  const profit = hasCost && totalRevenue != null ? totalRevenue - Number(costs.cost) : null;
  const margin = profit != null && totalRevenue > 0 ? profit / totalRevenue * 100 : null;
  const cards = el('div', { class: 'profit-metrics' },
    card('Revenue del periodo', totalRevenue, 'money', 'Mismo revenue publicado en el resumen ejecutivo. No equivale a una línea base comercial aprobada.'),
    card('Utilidad bruta disponible', profit, 'money', 'Revenue menos costo disponible, como en el dashboard actual. Otros costos por integrar.', 'cost', hasCost && !costs.complete),
    card('Margen bruto disponible', margin, 'percent', 'Misma fórmula del resumen ejecutivo; no es el margen proyectado al cierre.', 'margin', hasCost && !costs.complete));
  const bodyRows = [];
  const groups = [];
  const makeRow = (row, child = false) => {
    const partial = Boolean(row.pending);
    const missing = !known(row.cost) || !known(row.revenue);
    return el('tr', { class: child ? 'profit-country-row' : '', dataset: { search: plain([row.name, ...(row.rows || []).map(c => c.name)].join(' ')), state: partial || missing ? 'partial' : 'available' } },
      el('td', {}, el(row.is_group ? 'div' : 'a', { class: 'profit-account-link', href: row.is_group ? null : href('account', { nombre: row.name }) }, el('span', { class: 'profit-account-avatar', 'aria-hidden': 'true', text: row.name.trim().split(/\s+/).slice(0, 2).map(w => w[0]).join('') }), el('span', {}, el('strong', { text: row.name }), badge(partial, missing)))),
      el('td', { class: 'profit-number', text: row.projects == null ? 'Pendiente' : String(row.projects) }), cell(row.revenue), cell(row.cost, 'money', partial), cell(row.gross_profit, 'money', partial), cell(row.sold_margin, 'percent', row.sold_partial), cell(row.margin, 'percent', partial), cell(null, 'percent'), cell(null), cell(null),
      el('td', {}, row.is_group ? el('button', { type: 'button', class: 'profit-text-link', 'aria-expanded': 'false', text: 'Ver países' }) : detailsLink('Ver cuenta', href('account', { nombre: row.name }))));
  };
  for (const row of matched) {
    const parent = makeRow(row);
    bodyRows.push(parent);
    if (row.is_group) {
      const children = (row.rows || []).map(child => makeRow(child, true));
      children.forEach(child => { child.hidden = true; });
      const button = parent.querySelector('button');
      button.addEventListener('click', () => {
        const open = button.getAttribute('aria-expanded') !== 'true';
        button.setAttribute('aria-expanded', String(open)); button.textContent = open ? 'Ocultar países' : 'Ver países';
        parent.classList.toggle('profit-group-open', open);
        children.forEach(child => { child.hidden = !open; });
      });
      groups.push({ parent, children, button });
      bodyRows.push(...children);
    }
  }
  const grid = table(['Cuenta', 'Proyectos', 'Revenue', 'Costo', 'Utilidad bruta', 'Margen vendido', 'Margen real', 'Margen proyectado', 'Inv. comercial', 'Inv. operativa', 'Detalle'], bodyRows, 'Portafolio financiero de cuentas');
  const search = el('input', { type: 'search', placeholder: 'Buscar cuenta…', 'aria-label': 'Buscar cuenta' });
  const filter = el('select', { 'aria-label': 'Filtrar cobertura' }, el('option', { value: '', text: 'Toda la cobertura' }), el('option', { value: 'partial', text: 'Costos parciales' }), el('option', { value: 'available', text: 'Costos disponibles' }));
  const empty = el('p', { class: 'profit-empty', hidden: true, text: 'No hay cuentas para estos filtros.' });
  const draw = () => { let visible = 0; for (const row of bodyRows.filter(row => !row.classList.contains('profit-country-row'))) { row.hidden = !row.dataset.search.includes(plain(search.value).trim()) || Boolean(filter.value && filter.value !== row.dataset.state); if (!row.hidden) visible++; } for (const {parent, children, button} of groups) children.forEach(child => {child.hidden = parent.hidden || button.getAttribute('aria-expanded') !== 'true';}); empty.hidden = visible > 0; };
  search.addEventListener('input', draw); filter.addEventListener('change', draw);
  const toolbar = el('div', { class: 'profit-table-toolbar' }, search, filter, columnsControl(grid));
  const result = panel('Cuentas', [toolbar, grid, empty]);
  content.replaceChildren(cards, result);
  draw();
}

function projectTable(projects, operational = []) {
  return table(['Proyecto', 'Servicio', 'Revenue', 'Costo', 'Margen vendido', 'Margen real', 'Proyección', 'Cobertura', 'Detalle'], projects.map(projectFigures).map(p => {
    const op = operational.find(o => plain(o.id) === plain(p.id));
    return el('tr', {}, el('td', {}, el('a', { class: 'profit-project-link', href: href('project', { nombre: account, id: p.id }) }, el('strong', { text: p.id }), el('span', { text: p.name || op?.name || 'Nombre por confirmar' }))), el('td', { text: p.service || op?.service || '—' }),
      cell(p.revenue), cell(p.cost, 'money', !p.complete), cell(p.sold_margin, 'percent', p.sold_partial), cell(p.margin, 'percent', !p.complete), cell(null, 'percent'), el('td', {}, badge(!p.complete, !known(p.cost))), el('td', {}, detailsLink('Ver proyecto', href('project', { nombre: account, id: p.id }))));
  }), 'Proyectos y servicios de la cuenta');
}
function accountProjectList(financial, operational) {
  const own = projectCatalog?.available ? catalogAccount(projectCatalog, account) || { projects: [], pending_projects: [] } : null;
  const projects = accountProjects(financial, own);
  const search = el('input', { type: 'search', placeholder: 'Buscar proyecto o servicio…', 'aria-label': 'Buscar proyecto de la cuenta' });
  const filter = el('select', { 'aria-label': 'Actividad de los proyectos' }, el('option', { value: 'eligible', text: 'Con actividad desde 2026' }), el('option', { value: 'pending', text: 'Por confirmar fechas' }));
  const output = el('div');
  const draw = () => {
    const selected = projects.filter(row => row.scope_state === filter.value && plain([row.id, row.name, row.service].join(' ')).includes(plain(search.value).trim()));
    output.replaceChildren(selected.length ? projectTable(selected, operational) : el('p', { class: 'profit-empty', text: filter.value === 'pending' ? 'No hay proyectos con fechas por confirmar para estos filtros.' : 'No hay proyectos con actividad desde 2026 para estos filtros.' }));
  };
  search.addEventListener('input', draw); filter.addEventListener('change', draw);
  draw();
  return el('div', {}, el('div', { class: 'profit-table-toolbar' }, search, filter), output);
}
function renderAccount(row, costs, margins, operations, estimates, commercial) {
  const sold = (margins.accounts || []).find(a => plain(a.account) === plain(account));
  const entity = { ...row, partial: Boolean(row.pending) };
  const summaries = el('div', { class: 'profit-metrics profit-metrics-four' }, card('Revenue publicado', row.revenue, 'money', 'DataRevenue del periodo seleccionado.'), card('Costo disponible', row.cost, 'money', 'Costo deduplicado de la cuenta; no se obtiene sumando porcentajes ni filas de proyectos.', 'cost', entity.partial), card('Margen vendido', sold?.sold_margin, 'percent', 'Referencia de DataRevenue. Pendiente de conciliar con la calculadora comercial aprobada.', 'margin', sold?.sold_partial), card('Margen proyectado', null, 'percent', 'Falta la estimación vigente del trabajo y costo por terminar.', 'clock'));
  const legacy = new URL(row.url || `/cuenta/${plain(account).replace(/[^a-z0-9]+/g, '-')}/?nombre=${encodeURIComponent(account)}`, location.origin);
  const monthly = new URL(legacy); monthly.pathname = monthly.pathname.replace(/\/$/, '/horas/');
  const links = el('div', { class: 'profit-related' }, detailsLink('Operación de la cuenta', legacy.pathname + legacy.search), detailsLink('Horas por mes', monthly.pathname + monthly.search));
  const investment = known(row.investment_cost) ? panel('Inversión identificada', [el('div', { class: 'profit-investment' }, el('span', { class: 'profit-evidence-icon' }, icon('cost')), el('strong', { text: money(row.investment_cost) }), el('span', { class: 'profit-currency', text: 'USD' }), el('span', { class: 'profit-badge profit-badge-warning', text: 'Clasificación pendiente' })), el('p', { class: 'profit-footnote', text: 'IDs .000: ya incluida en el costo disponible. Clasificación comercial / operativa pendiente. No se agrega otra vez al costo.' })]) : null;
  if (investment) investment.classList.add('profit-investment-panel');
  content.replaceChildren(summaries, statement(entity), panel('Proyectos y servicios', [accountProjectList(costs.projects || [], operations.projects || []), el('p', { class: 'profit-footnote', text: 'Proyectos con ingresos, horas o fechas de ejecución desde el 01/01/2026, incluidos los iniciados antes. Las cifras conservan el periodo seleccionado; sin importe publicado se muestra Pendiente. Los proyectos sin fecha acreditada se consultan en Por confirmar fechas. No se ha vinculado ningún SOW automáticamente.' })], links), ...(investment ? [investment] : []), operationalPanel(estimates), commercialPanel(commercial));
}

function operationalPanel(report) {
  const rows = (report?.projects || []).map(p => {
    const v = p.values || {};
    const origins = p.rows || [];
    const issues = origins.flatMap(r => r.issues || []);
    const labels = { 'Actual Start': 'inicio real', 'Actual Finish': 'fin real', 'Plan Start': 'inicio planeado', 'Plan Finish': 'fin planeado', Tecnologia: 'tecnología' };
    const review = [...new Set(issues.map(i => labels[i.field] || i.field))].join(', ');
    const origin = el('td', { class: 'profit-origin-cell' }, el('span', { text: `Fila${origins.length === 1 ? '' : 's'} ${origins.map(r => r.row).join(', ')} · revisión ${p.revision}` }));
    if (p.reason || review) origin.append(el('div', { class: 'profit-badge profit-badge-warning', text: p.reason || `Revisar: ${review}` }));
    return el('tr', {}, el('td', {}, el('strong', { text: p.id }), el('div', { text: v.name || 'Fila oficial por confirmar' })), ...['budget_hours', 'burn_hours', 'balance_hours', 'investment_ops_hours', 'investment_commercial_hours', 'investment_product_hours'].map(k => cell(v[k], 'hours')), origin);
  });
  const children = rows.length ? [table(['Proyecto', 'Presupuesto (h)', 'Burn de fuente (h)', 'ETC de fuente (h)', 'Inv. operativa (h)', 'Inv. comercial (h)', 'Inv. producto (h)', 'Origen y pendientes'], rows, 'Presupuesto e inversiones del concentrado operativo')] : [referenceEmpty('Vínculo operativo pendiente', report?.source?.error || 'Sin coincidencia única de cuenta y Project ID en el concentrado operativo.')];
  children.push(el('p', { class: 'profit-footnote', text: 'Horas totales del proyecto, sin prorrateo por periodo. Burn y ETC se conservan como vienen de la hoja; no representan una proyección al cierre. Presupuesto original aprobado por confirmar.' }));
  const section = panel('Estimación operativa', children, report?.source?.url ? el('a', { class: 'profit-text-link', href: report.source.url, target: '_blank', rel: 'noopener noreferrer', text: 'Abrir hoja de origen' }) : null);
  section.classList.add('profit-operative-reference');
  return section;
}

function referenceEmpty(label, reason) {
  return el('div', { class: 'profit-reference-empty' }, el('span', { class: 'profit-evidence-icon is-pending' }, icon('file')), el('div', {}, el('strong', { text: label }), el('details', { class: 'profit-reference-disclosure' }, el('summary', { text: 'Ver qué falta' }), el('p', { text: reason }))));
}

function commercialPanel(report) {
  const entries = report?.opportunities || [];
  const rows = entries.map((op, index) => {
    const origins = op.rows || [];
    const rawHours = op.reported_hours_values || [];
    const id = `profit-commercial-origin-${index}`;
    const toggle = el('button', { type: 'button', class: 'profit-reference-toggle', text: 'Ver origen y pendientes', 'aria-expanded': 'false', 'aria-controls': id });
    const traceBody = el('div', { class: 'profit-reference-trace' }, el('div', {}, el('span', { class: 'profit-origin-stamp', text: `Revisión ${report?.source?.revision || '—'} · ${op.row_count} ${op.row_count === 1 ? 'fila' : 'filas'}` }), ...(op.reasons || []).map(reason => el('p', { text: reason }))), el('div', {}, ...(rawHours.length > 1 ? [el('strong', { text: 'Horas reportadas en la fuente' }), el('div', { class: 'profit-reference-tags' }, ...rawHours.map(h => el('span', { text: hours(h) })))] : []), el('p', { text: `Filas de DataRevenue: ${origins.map(r => r.row).join(', ')}` })));
    const traceRow = el('tr', { class: 'profit-commercial-trace-row', id }, el('td', { colspan: 5 }, traceBody));
    const row = el('tr', {}, el('td', { class: 'profit-opportunity-name', text: op.name || 'Oportunidad sin identificar' }), el('td', {}, el('div', { class: 'profit-reference-tags' }, ...(op.project_ids?.length ? op.project_ids.map(pid => el('span', { text: pid })) : [el('span', { text: 'Sin asignación' })]))), cell(op.reported_margin, 'percent'), el('td', { class: 'profit-number', text: rawHours.length === 1 ? hours(rawHours[0]) : rawHours.length ? `${rawHours.length} valores por confirmar` : 'Pendiente' }), el('td', { class: 'profit-origin-cell' }, toggle));
    toggle.addEventListener('click', () => {
      const open = !traceRow.isConnected;
      if (open) row.after(traceRow); else traceRow.remove();
      toggle.setAttribute('aria-expanded', String(open));
      toggle.textContent = open ? 'Ocultar origen y pendientes' : 'Ver origen y pendientes';
    });
    return row;
  });
  const headings = ['Oportunidad', 'Proyectos vinculados', 'Margen reportado', 'Horas en fuente', 'Origen'];
  rows.forEach(row => [...row.children].forEach((td, i) => { td.dataset.label = headings[i]; }));
  const grid = rows.length ? table(headings, [], 'Referencia comercial desde DataRevenue') : null;
  const children = [];
  if (grid) {
    const search = el('input', { type: 'search', class: 'profit-reference-search', placeholder: 'Buscar oportunidad o proyecto', 'aria-label': 'Buscar referencia comercial' });
    const previous = el('button', { type: 'button', class: 'profit-button', text: 'Anterior', 'aria-label': 'Página anterior de referencias' });
    const next = el('button', { type: 'button', class: 'profit-button', text: 'Siguiente', 'aria-label': 'Página siguiente de referencias' });
    const pageLabel = el('span', { role: 'status', 'aria-live': 'polite' });
    const pager = el('div', { class: 'profit-reference-pager' }, previous, pageLabel, next);
    const empty = referenceEmpty('Sin resultados', 'Prueba con el nombre de una oportunidad o con su Project ID.');
    let page = 0;
    const draw = () => {
      const query = plain(search.value);
      const filtered = rows.filter((row, i) => plain([entries[i].name, ...(entries[i].project_ids || [])].join(' ')).includes(query));
      const pages = Math.max(1, Math.ceil(filtered.length / 8));
      page = Math.min(page, pages - 1);
      rows.forEach(row => { const toggle = row.querySelector('.profit-reference-toggle'); toggle.setAttribute('aria-expanded', 'false'); toggle.textContent = 'Ver origen y pendientes'; });
      grid.querySelector('tbody').replaceChildren(...filtered.slice(page * 8, (page + 1) * 8));
      previous.disabled = page === 0; next.disabled = page === pages - 1;
      pageLabel.textContent = `Página ${page + 1} de ${pages}`;
      pager.hidden = filtered.length <= 8; grid.hidden = !filtered.length; empty.hidden = Boolean(filtered.length);
    };
    search.addEventListener('input', () => { page = 0; draw(); });
    const turn = delta => { page += delta; draw(); grid.scrollIntoView({ block: 'nearest' }); };
    previous.addEventListener('click', () => turn(-1)); next.addEventListener('click', () => turn(1));
    grid.classList.add('profit-commercial-grid');
    children.push(el('div', { class: 'profit-reference-toolbar' }, search), grid, empty, pager);
    draw();
  } else children.push(referenceEmpty('Referencia comercial pendiente', report?.source?.error || 'Sin vínculo exacto entre esta cuenta, Project ID y oportunidad en DataRevenue.'));
  children.push(el('p', { class: 'profit-footnote', text: 'Referencia desde 2026. Las horas repetidas no se suman; falta confirmar si son totales o mensuales. El revenue mensual no se toma como precio original de venta. Costo comercial, descuentos y línea base aprobada pendientes.' }));
  const section = panel('Referencia comercial', children, report?.source?.url ? el('a', { class: 'profit-text-link', href: report.source.url, target: '_blank', rel: 'noopener noreferrer', text: 'Abrir DataRevenue' }) : null);
  section.classList.add('profit-commercial-reference');
  return section;
}

function projectStatement(p, total, totalNote, since, commercial) {
  const fields = [['Revenue', 'revenue', 'money'], ['Horas', 'hours', 'hours'], ['Costo financiero disponible', 'cost', 'money'], ['Utilidad bruta', 'gross_profit', 'money', true], ['Margen bruto', 'margin', 'percent', true], ['Contribución neta', '', 'money', true]];
  const columns = [[commercial?.comparison || null, 'Dato comercial ausente o sin alcance confirmado'], [p, 'Sin dato en el periodo seleccionado'], [total, totalNote]];
  const rows = fields.map(([label, key, kind, sum]) => el('tr', { class: sum ? 'profit-statement-total' : '' }, el('th', { scope: 'row', text: label }),
    ...columns.map(([source, why]) => {
      const amount = key && source ? source[key] : null;
      if (known(amount)) return cell(amount, kind, !source.complete && key !== 'revenue' && key !== 'hours');
      return el('td', { class: 'profit-number' }, pending(key ? why : 'Requiere inversiones y otros costos'));
    })));
  const foot = el('div', { class: 'profit-statement-foot' }, el('span', { text: `Referencia financiera acumulada desde ${since || 'que hay revenue registrado'}. Conserva las fuentes financieras actuales. La estimación operativa por Planilla se muestra por separado.` }), badge(!p.complete || (total && !total.complete)));
  return panel('Estado de resultados', [table(['Concepto', 'Vendido (DataRevenue)', 'Real (periodo)', since ? `Acumulado desde ${since}` : 'Acumulado'], rows, 'Estado de resultados del proyecto'), foot], el('button', { type: 'button', class: 'profit-text-link', text: 'Consultar origen', onclick: () => sourceDialog('Origen del estado de resultados') }));
}
function renderProject(p, op, detail, life, estimates, commercial) {
  document.getElementById('profit-title').textContent = `${p.id}${p.name || op?.name ? ` · ${p.name || op.name}` : ''}`;
  const total = life.row || null, margin = life.margin || null;
  const since = life.marginRange?.desde;
  const totalNote = life.preparing ? 'El acumulado se está preparando; vuelve a consultar en unos minutos' : !clockifyFrom ? 'Falta sincronizar Clockify local' : !revenueFrom ? 'DataRevenue no tiene revenue registrado' : `Sin horas ni revenue desde ${since}`;
  const summaries = el('div', { class: 'profit-metrics' },
    card('Horas registradas', detail?.hours, 'hours', 'Horas del proyecto desde 2026 consideradas para la estimación operativa, con el corte de la consulta.', 'clock'),
    card('Costo operativo estimado', detail?.cost, 'money', 'Horas desde 2026 × tarifa anual de la banda documentada en Planilla Máster para cada fecha. Se conservan pendientes y no se usa la banda actual para completar el pasado.', 'cost', detail?.available && !detail.complete),
    card('GM financiero acumulado', margin?.margin, 'percent', `Referencia financiera: revenue menos costo desde ${since || 'que hay revenue en DataRevenue'}. ${known(margin?.margin) ? margin.complete ? '' : 'Parcial: quedan costos por revisar.' : totalNote + '.'}`, 'margin', margin && !margin.complete, known(margin?.margin) ? (margin.margin < 0 ? 'bad' : margin.complete ? 'good' : '') : ''));
  // A missing HR band or yearly rate remains visible, never as a zero cost.
  const people = [...(detail?.people || [])].sort((x, y) => Number(Boolean(y.missing)) - Number(Boolean(x.missing)) || (numeric(y.cost) || 0) - (numeric(x.cost) || 0));
  const lacking = people.filter(person => person.missing);
  const peopleRows = people.flatMap(person => {
    const entries = (detail?.entries || []).filter(e => person.entry_ids ? person.entry_ids.includes(e.entry_id) : e.person === person.name && e.band === person.band && (!person.month || e.date?.startsWith(person.month)) && e.rate_year === person.rate_year && e.rate_revision === person.rate_revision && Boolean(e.reason) === Boolean(person.missing));
    const expanded = el('tr', { class: 'profit-trace-row', hidden: true });
    const trigger = el('button', { type: 'button', class: 'profit-trace-toggle', 'aria-expanded': 'false', 'aria-label': `Ver registros de ${person.name}`, text: 'Ver registros' });
    trigger.addEventListener('click', () => { expanded.hidden = !expanded.hidden; trigger.setAttribute('aria-expanded', String(!expanded.hidden)); trigger.textContent = expanded.hidden ? 'Ver registros' : 'Ocultar registros'; });
    const main = el('tr', {}, el('td', {}, el('span', { text: person.name || 'Sin identificar' }), ...(entries.length ? [trigger] : [])), el('td', { text: person.band || 'Pendiente' }), el('td', { text: person.month || 'Pendiente' }), el('td', { text: person.rate_year ? `${person.rate_year} · v${person.rate_revision || '—'}` : 'Pendiente' }), cell(person.hours, 'hours'), cell(person.rate), cell(person.cost), el('td', {}, el('span', { text: person.missing ? person.reason || 'Banda o tarifa pendiente' : `Planilla · ${person.source_sheet}, fila ${person.source_row}` })));
    if (!entries.length) return [main];
    const duration = amount => { const mins = Math.round(Number(amount) * 60), h = Math.floor(mins / 60), m = mins % 60; return [h ? `${h} h` : '', m ? `${m} min` : ''].filter(Boolean).join(' ') || '0 min'; };
    const trace = entries.map(e => el('tr', {}, el('td', { text: e.date || 'Pendiente' }), el('td', { text: e.entry_id }), el('td', { text: e.task || 'Sin tarea' }), el('td', { class: 'profit-number', text: duration(e.hours) }), cell(e.cost), el('td', { text: e.rate_source_row ? `Master rates · fila ${e.rate_source_row}` : 'Tarifa pendiente' })));
    expanded.append(el('td', { colspan: 8 }, table(['Fecha', 'Registro Clockify', 'Tarea', 'Tiempo', 'Costo USD', 'Origen de tarifa'], trace, `Registros de ${person.name} ${person.month || ''}`)));
    return [main, expanded];
  });
  const warning = [];
  if (detail?.error) warning.push(el('div', { class: 'profit-notice', role: 'status', text: detail.error }));
  if (lacking.length) warning.push(el('div', { class: 'profit-notice', role: 'status', text: `${hours(detail.missing_hours)} pendientes de valorar. Revisa los motivos del desglose; no se incluyen como costo cero.` }));
  if (detail?.source?.error) warning.push(el('div', { class: 'profit-notice', role: 'status', text: detail.source.error }));
  if (detail?.allocation_pending) warning.push(el('div', { class: 'profit-notice', role: 'status', text: 'Hay registros pendientes de asignación al proyecto o país. La estimación es parcial.' }));
  const resources = panel('Costo estimado por persona', [...warning, peopleRows.length ? table(['Persona', 'Banda', 'Mes registrado', 'Tarifa anual', 'Horas', 'Tarifa USD/h', 'Costo USD', 'Origen o pendiente'], peopleRows, 'Costo estimado por persona en el proyecto') : el('p', { class: 'profit-empty', text: detail?.preparing || life.preparing ? 'El periodo se está preparando; vuelve a consultar en unos minutos.' : detail?.available ? 'Sin horas registradas para este proyecto en el periodo.' : 'Estimación pendiente. Consulta Fuentes y pendientes para revisar la disponibilidad de Planilla y tarifas.' }), el('p', { class: 'profit-footnote', text: 'Estimación desde 2026 con Planilla Máster y tarifa estándar del ejercicio. El estado de resultados conserva la referencia financiera publicada.' })]);
  const documents = [['Calculadora comercial', 'Por integrar'], ['SOW / ODC', 'Por integrar'], ['Calculadora operativa', estimates?.projects?.length ? 'Concentrado importado' : 'Por importar'], ['KO inicial', 'Por integrar'], ['Planilla Máster', 'Banda vigente por fecha'], ['Tarifas estándar anuales', 'Master rates por ejercicio y revisión'], ['CrossMargen', 'Referencia financiera mensual cuando existe']];
  const provenance = panel('Documentos y fuentes', [el('div', { class: 'profit-source-grid' }, ...documents.map(([name, state]) => el('button', { type: 'button', class: 'profit-document', onclick: () => sourceDialog(name) }, icon('file'), el('span', {}, el('strong', { text: name }), el('small', { text: state })), el('span', { 'aria-hidden': 'true', text: '›' }))))]);
  content.replaceChildren(summaries, projectStatement(p, margin, totalNote, since, commercial), operationalPanel(estimates), commercialPanel(commercial), resources, provenance);
}

async function optional(path, params, errors, label) {
  try { const response = await apiGet(path, params); return { ...response.data, preparing: response.data.preparing || response.meta?.preparing }; }
  catch (error) { errors.push(`${label}: ${error.message || 'No disponible'}`); return {}; }
}
async function load(attempt = 0) {
  const current = ++sequence;
  content.setAttribute('aria-busy', 'true');
  content.replaceChildren(el('div', { class: 'profit-loading', text: 'Consultando la rentabilidad…' }));
  status.replaceChildren();
  dataIssues = [];
  navigation();
  const errors = [];
  let preparing = false;
  try {
    const response = await apiGet('profitability/portfolio/', selection);
    preparing = Boolean(response.meta?.preparing || response.data.preparing);
    if (current !== sequence) return;
    clientCatalog = response.data.client_catalog || null;
    workforceSource = response.data.workforce_source || null;
    operationalSource = response.data.operational_source || null;
    commercialSource = response.data.commercial_source || null;
    projectCatalog = response.data.project_catalog || null;
    clockifyFrom = response.data.clockify_from || null;
    revenueFrom = response.data.revenue_from || null;
    if (clientCatalog?.error) errors.push(`Clientes: ${clientCatalog.error}`);
    const accounts = visibleAccounts(response.data.accounts || [], projectCatalog);
    const flattened = accounts.flatMap(row => row.is_group ? row.rows || [] : [row]);
    const selected = flattened.find(a => plain(a.name) === plain(account));
    const params = { ...selection, ...(account ? { nombre: account } : {}) };
    const [margins, costs, operations, estimates, commercial, controls] = await Promise.all([
      optional('screens/margenes/', params, errors, 'Margen vendido'),
      level !== 'portfolio' ? optional('costs/summary/', params, errors, 'Costos por proyecto') : Promise.resolve({}),
      level !== 'portfolio' ? optional('screens/cuenta/', { nombre: account }, errors, 'Información operativa') : Promise.resolve({}),
      level !== 'portfolio' ? optional('profitability/operational-estimates/', { nombre: account, ...(project ? { id: project } : {}) }, errors, 'Concentrado operativo') : Promise.resolve({}),
      level !== 'portfolio' ? optional('profitability/commercial/', { nombre: account, ...(project ? { id: project } : {}) }, errors, 'Referencia comercial') : Promise.resolve({}),
      optional('profitability/control/', { ...(account ? { nombre: account } : {}), ...(project ? { id: project } : {}) }, errors, 'Presupuesto y fuentes'),
    ]);
    if (current !== sequence) return;
    const own = catalogAccount(projectCatalog, account);
    const ownAccount = own && (own.projects.length || own.pending_projects.length) || controls.available && controls.rows?.length || estimates.available && estimates.projects?.length || commercial.available && commercial.opportunities?.length;
    if (level !== 'portfolio' && !selected && !ownAccount) throw new Error('Esta cuenta no tiene información disponible en las fuentes del periodo seleccionado.');
    controlReport = controls;
    const sourcesButton = document.getElementById('profit-sources-open');
    sourcesButton.setAttribute('aria-label', 'Fuentes y pendientes');
    sourcesButton.replaceChildren(el('span', { text: 'Fuentes y pendientes' }), ...((controls.issues || []).length ? [el('span', { class: 'profit-count', 'aria-hidden': 'true', text: String(controls.issues.length) })] : []));
    if (level === 'portfolio') renderPortfolio(accounts, response.data.totals, margins);
    else if (level === 'account') renderAccount(selected || { name: account, pending: 1 }, costs, margins, operations, estimates, commercial);
    else {
      // Accumulated = every hour registered, so closed projects count too.
      const range = historyRange(today, clockifyFrom);
      // Margin only where both costs and revenue exist (DataRevenue starts later than Clockify).
      const marginRange = cycleRange();
      const sameRange = range && selection.periodo === 'rango' && selection.desde === range.desde && selection.hasta === range.hasta;
      const sameMargin = marginRange && selection.periodo === 'rango' && selection.desde === marginRange.desde && selection.hasta === marginRange.hasta;
      const periodRow = (costs.projects || []).find(p => plain(p.id) === plain(project));
      const [lifeCosts, marginCosts] = await Promise.all([
        !range ? {} : sameRange ? costs : optional('costs/summary/', { ...range, nombre: account }, errors, 'Costos acumulados'),
        !marginRange ? {} : sameMargin ? costs : optional('costs/summary/', { ...marginRange, nombre: account }, errors, 'Margen acumulado'),
      ]);
      if (current !== sequence) return;
      // People across every registered hour, not only the selected period.
      const detail = !range ? {} : await optional('profitability/project-workforce/', { ...range, nombre: account, id: project }, errors, 'Estimación con Planilla Máster');
      if (current !== sequence) return;
      const lifeRow = (lifeCosts.projects || []).find(row => plain(row.id) === plain(project));
      const marginRow = (marginCosts.projects || []).find(row => plain(row.id) === plain(project));
      preparing ||= Boolean(lifeCosts.preparing || marginCosts.preparing || detail.preparing);
      const catalogProject = [...(own?.projects || []), ...(own?.pending_projects || [])].find(row => plain(row.id) === plain(project));
      if (!catalogProject && !periodRow && !lifeRow && !detail.available && !(estimates.projects || []).length && !(commercial.opportunities || []).length && !(controls.rows || []).length) throw new Error(detail.error || (lifeCosts.preparing ? 'El acumulado de la cuenta se está preparando; vuelve a consultar en unos minutos.' : 'Este proyecto no tiene horas ni revenue registrados en esta cuenta.'));
      // A closed project may have nothing in the period: show only its accumulated.
      const p = periodRow || { id: lifeRow?.id || project, name: lifeRow?.name || catalogProject?.name, service: lifeRow?.service || catalogProject?.service, complete: false };
      renderProject(projectFigures(p), (operations.projects || []).find(p => plain(p.id) === plain(project)), detail, { row: lifeRow && projectFigures(lifeRow), margin: marginRow && projectFigures(marginRow), preparing: lifeCosts.preparing || marginCosts.preparing, range, marginRange }, estimates, commercial);
    }
    const comparison = controlPanel(controls, { help, icon, review: id => sourceDialog('Fuentes y pendientes', id || ''), openProject: row => href('project', { nombre: row.account || account, id: row.id }) });
    content.insertBefore(comparison, content.children[1] || null);
    dataIssues = errors;
    if (errors.length) status.append(el('div', { class: 'profit-notice', text: 'Consulta parcial. Algunas fuentes no están disponibles; consulta Fuentes y pendientes.' }));
    preparing ||= Boolean(margins.preparing || costs.preparing);
    // A new range is prepared in the background (about a minute); ask again, up to ~5 minutes.
    if (preparing && attempt < 20) { status.append(el('div', { class: 'profit-notice', role: 'status', text: 'El periodo se está preparando. Se actualizará solo en unos segundos.' })); setTimeout(() => { if (current === sequence) load(attempt + 1); }, 15000); }
    else if (preparing) status.append(el('div', { class: 'profit-notice', text: 'El periodo sigue en preparación. Vuelve a consultar más tarde.' }));
  } catch (error) {
    if (current !== sequence) return;
    content.replaceChildren(el('section', { class: 'profit-panel profit-empty', role: 'alert' }, el('h2', { text: 'No se pudo completar la consulta' }), el('p', { text: error.message }), el('button', { type: 'button', class: 'profit-button', text: 'Reintentar', onclick: () => load() })));
  } finally { if (current === sequence) content.setAttribute('aria-busy', 'false'); }
}

const months = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
month.append(...months.map((label, i) => el('option', { value: String(i + 1), text: label })));
month.value = String(Number(today.slice(5, 7)));
const initial = new URLSearchParams(location.search);
year.value = initial.get('anio') || initial.get('desde')?.slice(0, 4) || root.dataset.year;
let initialMode = initial.get('modo') || (initial.get('periodo') === 'mes' ? 'monthly' : 'annual');
if (!['monthly', 'ytd', 'annual', 'lifecycle'].includes(initialMode)) initialMode = 'annual';
if (initial.get('mes')) month.value = initial.get('mes');
form.querySelector(`input[value="${initialMode}"]`).checked = true;
selection = Object.fromEntries([...initial].filter(([k]) => ['periodo', 'anio', 'mes', 'desde', 'hasta'].includes(k)));
if (!selection.periodo) selection = periodParams(initialMode, year.value, month.value, today);
if (initialMode === 'lifecycle') { lifecycle = selection.periodo === 'rango' ? selection : null; if (!lifecycle) selection = periodParams('annual', year.value, month.value, today); }
function updatePeriod() {
  const mode = form.querySelector('input[name="mode"]:checked').value;
  document.getElementById('profit-month-label').hidden = mode !== 'monthly';
  year.disabled = mode === 'lifecycle';
  note.hidden = true;
  note.textContent = `Ciclo de vida: todos los proyectos, activos o cerrados, desde que hay horas y revenue registrados${cycleRange() ? ` (${cycleRange().desde})` : ''} hasta fin de año.`;
}
form.addEventListener('change', updatePeriod);
form.addEventListener('submit', async event => {
  event.preventDefault();
  const mode = form.querySelector('input[name="mode"]:checked').value;
  if (mode === 'lifecycle') {
    note.hidden = false;
    lifecycle = cycleRange();
    if (!lifecycle) { note.textContent = 'Falta Clockify local o revenue en DataRevenue para definir el ciclo; se conserva el periodo anterior.'; return; }
  }
  const next = periodParams(mode, year.value, month.value, today, lifecycle);
  if (!next) { note.hidden = false; note.textContent = 'No hay un corte acumulado disponible para ese año.'; return; }
  selection = next;
  const url = new URL(href(level, { nombre: account, id: project }), location.origin);
  url.searchParams.set('modo', mode);
  history.replaceState(null, '', url.pathname + url.search);
  if (mode === 'lifecycle') { note.textContent = `Ciclo ${selection.desde} a ${selection.hasta}.`; note.hidden = true; }
  await load();
});
updatePeriod();
load();
