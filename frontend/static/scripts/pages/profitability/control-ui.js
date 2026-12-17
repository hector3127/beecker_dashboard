import { el, svg } from '#app/lib/dom.js';
import { formatMoney } from '#app/lib/format.js';
import { known, hours, percent } from './model.js';

const labels = { operational: 'Presupuesto', commercial: 'DataRevenue', azure: 'Azure', clockify: 'Clockify' };
const mark = present => el('span', { class: `profit-link-state ${present ? '' : 'is-pending'}`, text: present ? 'Vinculado' : 'Pendiente' });
const number = (v, kind = 'hours') => !known(v) ? 'Pendiente' : kind === 'money' ? formatMoney(Number(v)) : hours(v);

export function controlPanel(report, { help, icon, review, openProject }) {
  if (!report?.available) return el('div', { class: 'profit-control-pending' }, icon('file'), el('span', { text: 'Comparación pendiente' }), el('button', { type: 'button', class: 'profit-text-link', text: 'Ver fuentes', onclick: review }));
  const total = report.totals || {};
  const over = known(total.overrun) && Number(total.overrun) > 0;
  const pct = known(total.percent) ? Number(total.percent) : null;
  const ring = svg('svg', { viewBox: '0 0 120 120', role: 'img', 'aria-label': pct == null ? 'Consumo sin cobertura completa' : `Consumo ${Math.round(pct)} por ciento`, class: `profit-budget-ring ${over ? 'is-over' : ''}` },
    svg('circle', { cx: 60, cy: 60, r: 49, class: 'profit-ring-track' }),
    ...(pct == null ? [] : [svg('circle', { cx: 60, cy: 60, r: 49, pathLength: 100, 'stroke-dasharray': `${Math.min(100, Math.max(0, pct))} 100`, class: 'profit-ring-value' })]));
  const meter = el('div', { class: 'profit-ring' }, ring, el('strong', { text: pct == null ? '—' : percent(pct) }));
  const stat = (label, value, kind, tone = '', partial = false) => el('div', { class: `profit-control-stat ${tone}` }, el('span', { text: label }), el('strong', { text: number(value, kind) + (partial && known(value) ? '*' : '') }));
  const summary = el('div', { class: 'profit-control-summary' },
    el('div', { class: 'profit-budget-anchor' }, el('span', { class: 'profit-control-icon' }, icon('clock')), stat('Presupuesto disponible', total.budget, 'hours', '', total.budget_projects < total.projects)),
    meter,
    stat('Consumo acumulado', total.hours, 'hours', '', !total.hours_complete),
    stat(over ? 'Horas excedidas' : 'Saldo de horas', over ? total.overrun : total.remaining, 'hours', over ? 'is-over' : ''),
    stat('Costo operativo estimado', total.cost, 'money', '', !total.cost_complete));
  const grid = el('table', { class: 'profit-table profit-audit-table' }, el('thead', {}, el('tr', {}, ...['Proyecto', ...Object.values(labels), 'Revisión'].map(text => el('th', { scope: 'col', text })))), el('tbody', {}, ...(report.rows || []).map(row => el('tr', {},
    el('td', {}, el('a', { class: 'profit-project-link', href: openProject(row), text: row.id })),
    ...Object.keys(labels).map(key => el('td', {}, mark(row.sources?.[key]))),
    el('td', {}, el('button', { type: 'button', class: 'profit-review-link', text: row.issues?.length ? `${row.issues.length} ${row.issues.length === 1 ? 'pendiente' : 'pendientes'}` : 'Ver vínculos', onclick: () => review(row.id) }))))));
  const matrix = el('details', { class: 'profit-audit' }, el('summary', {}, el('span', { text: 'Cruce de fuentes' }), el('span', { class: 'profit-count', text: String(report.rows?.length || 0) })), el('div', { class: 'profit-table-scroll', role: 'region', tabindex: '0', 'aria-label': 'Cruce de Project IDs' }, grid));
  const stamp = report.through ? new Date(`${report.through}T12:00:00`).toLocaleDateString('es-MX', { day: 'numeric', month: 'short', year: 'numeric' }) : 'Pendiente';
  return el('section', { class: `profit-panel profit-control ${over ? 'has-overrun' : ''}` },
    el('header', { class: 'profit-panel-heading' }, el('div', { class: 'profit-panel-title' }, el('h2', { text: 'Presupuesto y consumo' }), help('Presupuesto y consumo', 'Presupuesto vigente en horas y consumo de esos mismos proyectos, acumulado desde 2026 hasta el corte indicado. No se prorratea con el filtro financiero. El KO original sigue por confirmar. Los saldos requieren alcance completo; no son una proyección al cierre. El costo se estima con Planilla y tarifas anuales. * Indica un subtotal con datos pendientes.')), el('span', { class: 'profit-cut', text: `Corte ${stamp}` })),
    summary,
    el('div', { class: 'profit-control-status' }, el('span', { class: 'profit-chip', text: `${total.budget_projects || 0} de ${total.projects || 0} con presupuesto` }), ...(!total.hours_complete || !total.cost_complete ? [el('span', { class: 'profit-chip is-pending', text: 'Datos parciales' })] : []), ...((report.issues || []).length ? [el('button', { type: 'button', class: 'profit-issues-trigger', text: `${report.issues.length} ${report.issues.length === 1 ? 'pendiente' : 'pendientes'} por revisar`, onclick: () => review() })] : [])), matrix);
}

export function reviewPanel(report, { filter = '', openProject }) {
  const all = [...(report?.issues || [])];
  const search = el('input', { type: 'search', class: 'profit-review-search', placeholder: 'Buscar proyecto, fuente o responsable', 'aria-label': 'Buscar pendiente', value: filter });
  const list = el('div', { class: 'profit-review-list' });
  const draw = () => {
    const query = search.value.trim().toLocaleLowerCase();
    const shown = all.filter(row => `${row.id} ${row.account} ${row.source} ${row.message} ${row.owner}`.toLocaleLowerCase().includes(query));
    list.replaceChildren(...shown.map(row => el('article', { class: 'profit-review-item' },
      el('div', { class: 'profit-review-item-heading' }, row.id && row.account ? el('a', { href: openProject(row), text: row.id }) : el('strong', { text: row.id || 'Consolidado' }), el('span', { class: `profit-badge ${row.code === 'hours_overrun' ? 'profit-badge-bad' : 'profit-badge-warning'}`, text: row.source })),
      el('p', { text: row.message }), el('div', { class: 'profit-review-meta' }, el('span', { text: row.owner || 'Por confirmar' }), ...(row.rows?.length ? [el('span', { text: `Filas ${row.rows.join(', ')}` })] : [])))));
    if (!shown.length) list.append(el('p', { class: 'profit-empty', text: all.length ? 'Sin pendientes para esta búsqueda.' : 'Sin pendientes de vínculos en el corte disponible.' }));
  };
  search.addEventListener('input', draw);
  draw();
  return el('section', { class: 'profit-review' }, el('header', { class: 'profit-review-heading' }, el('h3', { text: 'Pendientes de revisión' }), el('span', { class: 'profit-count', text: String(all.length) })), search, list);
}
