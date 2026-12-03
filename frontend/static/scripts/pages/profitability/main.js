import { apiGet } from '#app/data/api-client.js';
import { el, svg } from '#app/lib/dom.js';
import { formatMoney } from '#app/lib/format.js';
import { known, numeric, percent, hours, plain, periodParams, lifecycleBounds, partialSuffix, mergeAccounts, projectFigures } from './model.js';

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
let cycleProjects = [];
let dataIssues = [];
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
function card(label, amount, kind, help, name = 'chart', partial = false, tone = '') {
  const info = el('details', { class: 'profit-info' }, el('summary', { 'aria-label': `Información de ${label}`, text: 'i' }), el('p', { text: help }));
  return el('article', { class: `profit-metric ${tone ? `profit-tone-${tone}` : ''}` },
    el('span', { class: 'profit-metric-icon' }, icon(name)), el('div', {}, el('span', { class: 'profit-metric-label', text: label }), el('strong', { text: value(amount, kind, partial) })), info);
}
function panel(title, children, action = null) {
  return el('section', { class: 'profit-panel' }, el('header', { class: 'profit-panel-heading' }, el('h2', { text: title }), ...(action ? [action] : [])), ...children);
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

function sourceDialog(selected = '') {
  const sources = [
    ['DataRevenue', 'Disponible con pendientes', 'Revenue publicado, facturación, cobranza y referencia del margen vendido. Reconocimiento y línea base comercial por validar.', 'available'],
    ['Clockify y tarifas históricas', 'Disponible con pendientes', 'Horas registradas y costo calculado con CrossMargen y bandas históricas. Los vínculos o tarifas faltantes conservan su marca de parcial.', 'available'],
    ['EVA / Azure', 'Disponible con pendientes', 'Plan de horas, avance, fechas y estado operativo. El presupuesto vigente no acredita por sí solo el KO original.', 'available'],
    ['Calculadora comercial', 'Por integrar', 'Venta aprobada, descuentos, horas, costos y margen de la versión original.', 'pending'],
    ['SOW / ODC', 'Por integrar', 'Contrato, entregables, vigencia y anexos autorizados.', 'pending'],
    ['Calculadora operativa y KO inicial', 'Por integrar', 'Recursos y presupuesto aprobados al inicio, con su historial de cambios.', 'pending'],
    ['Proyección al cierre', 'Por integrar', 'Horas, recursos y costos necesarios para terminar. El saldo de horas no sustituye esta estimación.', 'pending'],
    ['Otros costos e inversiones', 'Por completar', 'Licencias, bonos y otros costos. Separación autorizada de inversión comercial y operativa; .000 se muestra sin repartir.', 'pending'],
  ];
  document.getElementById('profit-source-title').textContent = selected || 'Fuentes y pendientes';
  document.getElementById('profit-source-content').replaceChildren(
    ...(dataIssues.length ? [el('div', { class: 'profit-notice' }, ...dataIssues.map(text => el('p', { text })))] : []),
    ...sources.map(([title, state, explanation, availability]) => el('article', { class: 'profit-source' }, el('span', { class: 'profit-source-icon' }, icon('file')), el('div', {}, el('header', {}, el('h3', { text: title }), el('span', { class: `profit-badge ${availability === 'pending' ? 'profit-badge-warning' : ''}`, text: state })), el('p', { text: explanation })))),
  );
  dialog.showModal();
}
document.getElementById('profit-sources-open').addEventListener('click', () => sourceDialog());
document.getElementById('profit-sources-close').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => { if (event.target === dialog) { const r = dialog.getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close(); } });

function statement(entity, projectMode = false) {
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
  const headings = projectMode ? ['Concepto', 'Calculadora comercial', 'SOW / ODC', 'Calculadora operativa', 'KO inicial', 'Real', 'Proyección'] : ['Concepto', 'Vendido', 'KO inicial', 'Real', 'Proyección'];
  const realIndex = projectMode ? 4 : 2;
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
function renderAccount(row, costs, margins, operations) {
  const sold = (margins.accounts || []).find(a => plain(a.account) === plain(account));
  const entity = { ...row, partial: Boolean(row.pending) };
  const summaries = el('div', { class: 'profit-metrics profit-metrics-four' }, card('Revenue publicado', row.revenue, 'money', 'DataRevenue del periodo seleccionado.'), card('Costo disponible', row.cost, 'money', 'Costo deduplicado de la cuenta; no se obtiene sumando porcentajes ni filas de proyectos.', 'cost', entity.partial), card('Margen vendido', sold?.sold_margin, 'percent', 'Referencia de DataRevenue. Pendiente de conciliar con la calculadora comercial aprobada.', 'margin', sold?.sold_partial), card('Margen proyectado', null, 'percent', 'Falta la estimación vigente del trabajo y costo por terminar.', 'clock'));
  const legacy = new URL(row.url || `/cuenta/${plain(account).replace(/[^a-z0-9]+/g, '-')}/?nombre=${encodeURIComponent(account)}`, location.origin);
  const monthly = new URL(legacy); monthly.pathname = monthly.pathname.replace(/\/$/, '/horas/');
  const links = el('div', { class: 'profit-related' }, detailsLink('Operación de la cuenta', legacy.pathname + legacy.search), detailsLink('Horas por mes', monthly.pathname + monthly.search));
  const investment = known(row.investment_cost) ? panel('Inversión identificada', [el('div', { class: 'profit-investment' }, el('strong', { text: money(row.investment_cost) }), el('span', { text: 'IDs .000 · incluida en el costo disponible. Clasificación comercial / operativa pendiente.' }))]) : null;
  content.replaceChildren(summaries, statement(entity), panel('Proyectos y servicios', [projectTable(costs.projects || [], operations.projects || []), el('p', { class: 'profit-footnote', text: 'El detalle conserva el alcance de cada proyecto. La suma puede diferir del consolidado por costos compartidos deduplicados y partidas sin asignación.' })], links), ...(investment ? [investment] : []));
}

function renderProject(p, op, detail) {
  const partial = !p.complete;
  document.getElementById('profit-title').textContent = `${p.id}${p.name || op?.name ? ` · ${p.name || op.name}` : ''}`;
  const summaries = el('div', { class: 'profit-metrics profit-metrics-four' }, card('Plan vigente', op?.budget, 'hours', 'Horas del plan operativo disponible. No se presentan como KO aprobado.', 'file'), card('Horas registradas', p.hours, 'hours', 'Registros del periodo seleccionado; incluye horas facturables y no facturables.', 'clock', partial), card('Costo disponible', p.cost, 'money', 'Horas por tarifa histórica correspondiente a cada persona y mes.', 'cost', partial), card('Margen proyectado', null, 'percent', 'Pendiente de proyección de trabajo y costo para terminar.', 'margin'));
  const people = detail?.people || [];
  const peopleRows = people.map(person => el('tr', {}, el('td', { text: person.name || 'Sin identificar' }), el('td', { text: person.band || 'Pendiente' }), el('td', { text: person.band_month || 'Pendiente' }), cell(person.hours, 'hours'), cell(person.rate), cell(person.cost, 'money', Boolean(person.missing)), el('td', { text: person.rate_source || (person.missing ? 'Tarifa pendiente' : 'Consultar desglose') })));
  const resources = panel('Personas y costo', [peopleRows.length ? table(['Persona', 'Banda', 'Mes de tarifa', 'Horas', 'Tarifa USD/h', 'Costo USD', 'Origen'], peopleRows, 'Desglose de recursos del proyecto') : el('p', { class: 'profit-empty', text: 'El desglose no está disponible para este proyecto y periodo.' })], detailsLink('Abrir desglose completo', `/ejecutiva/costos/detalle/?${new URLSearchParams({ ...selection, vista: 'proyectos', nombre: account, buscar: project })}`));
  const provenance = panel('Documentos y fuentes', [el('div', { class: 'profit-source-grid' }, ...['Calculadora comercial', 'SOW / ODC', 'Calculadora operativa', 'KO inicial', 'Clockify y tarifas', 'Proyección al cierre'].map((name, i) => el('button', { type: 'button', class: 'profit-document', onclick: () => sourceDialog(name) }, icon('file'), el('span', {}, el('strong', { text: name }), el('small', { text: i === 4 ? 'Consultar origen y pendientes' : 'Fuente por integrar' })), el('span', { 'aria-hidden': 'true', text: '›' }))))]);
  content.replaceChildren(summaries, statement({ ...p, partial }, true), resources, provenance);
}

async function optional(path, params, errors, label) {
  try { const response = await apiGet(path, params); return { ...response.data, preparing: response.data.preparing || response.meta?.preparing }; }
  catch (error) { errors.push(`${label}: ${error.message || 'No disponible'}`); return {}; }
}
async function load() {
  const current = ++sequence;
  content.setAttribute('aria-busy', 'true');
  content.replaceChildren(el('div', { class: 'profit-loading', text: 'Consultando la rentabilidad…' }));
  status.replaceChildren();
  dataIssues = [];
  navigation();
  const errors = [];
  try {
    const response = await apiGet('profitability/portfolio/', selection);
    if (current !== sequence) return;
    const accounts = response.data.accounts || [];
    const selected = accounts.find(a => plain(a.name) === plain(account));
    if (level !== 'portfolio' && !selected) throw new Error('Esta cuenta no tiene información financiera disponible en el periodo seleccionado.');
    const params = { ...selection, ...(account ? { nombre: account } : {}) };
    const [margins, costs, operations] = await Promise.all([
      optional('screens/margenes/', params, errors, 'Margen vendido'),
      level !== 'portfolio' ? optional('costs/summary/', params, errors, 'Costos por proyecto') : Promise.resolve({}),
      level !== 'portfolio' ? optional('screens/cuenta/', { nombre: account }, errors, 'Información operativa') : Promise.resolve({}),
    ]);
    if (current !== sequence) return;
    cycleProjects = (costs.projects || []).filter(p => !project || plain(p.id) === plain(project)).map(p => ({ id: p.id, ...(response.data.project_dates?.[p.id.toLowerCase()] || {}) }));
    if (level === 'portfolio') renderPortfolio(accounts, response.data.totals, margins);
    else if (level === 'account') renderAccount(selected, costs, margins, operations);
    else {
      const p = (costs.projects || []).find(p => plain(p.id) === plain(project));
      if (!p) throw new Error('Este proyecto no está vinculado a la cuenta en el periodo seleccionado.');
      const detail = costs.prepared_details?.[project.toLowerCase()] || await optional('costs/project/', { ...params, id: project }, errors, 'Desglose de recursos');
      if (current !== sequence) return;
      renderProject(projectFigures(p), (operations.projects || []).find(p => plain(p.id) === plain(project)), detail);
    }
    dataIssues = errors;
    if (errors.length) status.append(el('div', { class: 'profit-notice', text: 'Consulta parcial. Algunas fuentes no están disponibles; consulta Fuentes y pendientes.' }));
    if (margins.preparing || costs.preparing) status.append(el('div', { class: 'profit-notice', text: 'El periodo se está preparando. Se muestra la información disponible.' }));
  } catch (error) {
    if (current !== sequence) return;
    content.replaceChildren(el('section', { class: 'profit-panel profit-empty', role: 'alert' }, el('h2', { text: 'No se pudo completar la consulta' }), el('p', { text: error.message }), el('button', { type: 'button', class: 'profit-button', text: 'Reintentar', onclick: load })));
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
  note.hidden = mode !== 'lifecycle';
  note.textContent = 'Selecciona una cuenta o un proyecto. El ciclo usa las fechas operativas de inicio y fin disponibles; no se sustituye por el año.';
}
form.addEventListener('change', updatePeriod);
form.addEventListener('submit', async event => {
  event.preventDefault();
  const mode = form.querySelector('input[name="mode"]:checked').value;
  if (mode === 'lifecycle') {
    note.hidden = false;
    if (level === 'portfolio') { note.textContent = 'El ciclo de vida se consulta al seleccionar una cuenta o un proyecto.'; return; }
    note.textContent = 'Comprobando fechas del ciclo…';
    lifecycle = lifecycleBounds(cycleProjects, today);
    if (!lifecycle) { note.textContent = 'Faltan fechas completas del ciclo en las fuentes actuales. Esta consulta queda pendiente; se conserva el periodo anterior.'; return; }
  }
  const next = periodParams(mode, year.value, month.value, today, lifecycle);
  if (!next) { note.hidden = false; note.textContent = 'No hay un corte acumulado disponible para ese año.'; return; }
  selection = next;
  const url = new URL(href(level, { nombre: account, id: project }), location.origin);
  url.searchParams.set('modo', mode);
  history.replaceState(null, '', url.pathname + url.search);
  if (mode === 'lifecycle') note.textContent = `Ciclo ${selection.desde} a ${selection.hasta}.`;
  await load();
});
updatePeriod();
load();
