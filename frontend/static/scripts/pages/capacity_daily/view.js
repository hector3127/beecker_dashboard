// @ts-check
// Capacidad del equipo: indicadores, matriz persona x proyecto y vista por persona.
import { formatRole } from '#app/lib/format.js';
import { el, svg } from '#app/lib/dom.js';
import { date, fmt, fullDate, indicators, isWeekend, selectedPeople, selectedRows, scopedData, MATRIX_COLUMNS, columnEntry } from './model.js?v=20261127-consistency';
import { openColumnMenu } from '../eva3/column_menu.js';
import { renderResourceDetail } from './resource_detail.js?v=20261216-personnel-sources';
import { renderMonthlySummary } from './summary.js?v=20261127-consistency';

const paths = {
  bars: [['path', { d: 'M4 20V11m5 9V6m5 14V9m5 11V3', 'stroke-linecap': 'round' }]],
  calendar: [['rect', { x: 4, y: 5, width: 16, height: 16, rx: 2 }], ['path', { d: 'M8 3v4m8-4v4M4 10h16' }]],
  clock: [['circle', { cx: 12, cy: 12, r: 9 }], ['path', { d: 'M12 6v6l4 2' }]],
  search: [['circle', { cx: 10, cy: 10, r: 6 }], ['path', { d: 'm15 15 5 5' }]],
  layers: [['path', { d: 'm12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5' }]],
};
/** @param {keyof typeof paths} [name] */
export function icon(name = 'bars') {
  return svg('svg', { viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': 1.8 },
    ...paths[name].map(([tag, attrs]) => svg(/** @type {string} */ (tag), /** @type {any} */ (attrs))));
}

/** @param {any} value @param {string} [color] */
const pill = (value, color = '') => el('span', { class: 'ci-pill ' + color, text: value || 'NA' });
/** @param {string} label @param {() => void} action @param {boolean} [active] */
const button = (label, action, active = false) =>
  el('button', { type: 'button', class: 'ci-btn ' + (active ? 'primary' : ''), text: label, onclick: action });

/** @param {string} name @param {any} st @param {() => void} paint */
function personButton(name, st, paint) {
  return el('button', { type: 'button', class: 'ci-person-link', 'data-resource-name': name, text: name,
    'aria-label': 'Ver horas diarias de ' + name,
    onclick: () => {
      st.detailResource = name;
      paint();
      document.getElementById('ci-person-heading')?.focus();
    } });
}

/** @param {any} data @param {any} st @param {() => void} paint */
function matrix(data, st, paint) {
  const rows = selectedRows(data, st);
  const pages = Math.max(1, Math.ceil(rows.length / st.size));
  st.page = Math.min(st.page, pages);
  const capacity = p => (p?.capacidadHoras ?? data.diasHabiles * data.jornada) * st.jornada / data.jornada;
  const total = new Map(data.personas.map((/** @type {any} */ p) => [p.nombre, p]));
  st.columnFilters ??= new Map();
  const columns = MATRIX_COLUMNS.map(column => [...column]);
  if (data.roc) columns.splice(6, 0, ['categoria', 'Actividad ROC']);
  const header = el('tr', {}, ...columns.map(([key, label, type = 'text']) => {
    const active = st.columnFilters.has(key);
    const sorted = st.columnSort?.key === key;
    const trigger = el('button', {type: 'button', class: 'ci-column-trigger' + (active ? ' active' : ''),
      'data-column': key, 'aria-label': `Filtrar y ordenar ${label}`, 'aria-haspopup': 'dialog', 'aria-expanded': 'false'},
      el('span', {text: label}), el('span', {'aria-hidden': 'true', text: active ? '⏷' : '⌄'}));
    const update = () => {
      const scroll = trigger.closest('.ci-matrix').scrollLeft;
      st.page = 1;
      queueMicrotask(() => {
        paint();
        const matrix = document.querySelector('#ci-content .ci-matrix');
        if (matrix) matrix.scrollLeft = scroll;
        document.querySelector(`#ci-content [data-column="${key}"]`)?.focus({preventScroll: true});
      });
    };
    trigger.addEventListener('click', () => openColumnMenu({
      host: document.getElementById('ci-panel'), trigger, label, type,
      entries: data.filas.map(r => columnEntry(r, key)), filter: st.columnFilters.get(key),
      onApply: filter => {
        if (filter.values || filter.condition || filter.color) st.columnFilters.set(key, filter);
        else st.columnFilters.delete(key);
        update();
      },
      onSort: direction => { st.columnSort = {key, direction}; update(); },
    }));
    return el('th', {scope: 'col', 'aria-sort': sorted ? st.columnSort.direction === 1 ? 'ascending' : 'descending' : 'none'}, trigger);
  }), el('th', {scope: 'col', text: 'Total mes'}),
    ...data.dias.map((/** @type {string} */ d) => el('th', { class: 'ci-day-head' + (isWeekend(d) ? ' weekend' : ''), text: date(d) })));
  const body = el('tbody');
  for (const r of rows.slice((st.page - 1) * st.size, st.page * st.size)) {
    const over = total.get(r.nombre)?.total > capacity(total.get(r.nombre));
    body.append(el('tr', {},
      el('td', {}, personButton(r.nombre, st, paint)),
      el('td', {}, pill(formatRole(r.rol))), el('td', {}, pill(r.banda)),
      el('td', { text: r.dm || '-' }),
      el('td', { text: r.idProyecto || '—' }),
      el('td', { text: r.proyecto || (r.idProyecto ? '—' : 'Sin registros en el mes') }),
      ...(data.roc ? [el('td',{text:r.categoria || '—'})] : []),
      el('td', { text: fullDate(r.inicio) }), el('td', { text: fullDate(r.fin) }),
      el('td', {}, r.concepto ? pill(r.concepto) : '—'),
      el('td', {}, r.concepto ? pill(r.facturable, r.facturable === 'Facturable' ? 'green' : 'grey') : '—'),
      el('td', {}, r.concepto ? pill(r.cargabilidad, r.cargabilidad === 'Cargable' ? 'blue' : 'grey') : '—'),
      el('td', {}, r.concepto ? pill(r.capacidad, r.capacidad === 'Afecta Capacidad' ? '' : 'grey') : '—'),
      el('td', {}, el('b', { text: fmt(r.total) })),
      ...data.dias.map((/** @type {string} */ d) => {
        const value = r.daily[d];
        return el('td', { class: 'ci-day ' + (!value ? 'off' : over && value > st.jornada + 0.001 ? 'over' : '') + (isWeekend(d) ? ' weekend' : ''), text: value ? fmt(value) : '' });
      })));
  }
  const prev = button('← Anterior', () => { st.page = Math.max(1, st.page - 1); paint(); });
  const next = button('Siguiente →', () => { st.page += 1; paint(); });
  if (st.page === 1) prev.setAttribute('disabled', '');
  if (st.page === pages) next.setAttribute('disabled', '');
  return [
    ...(st.columnFilters.size || st.columnSort ? [el('div', {class: 'ci-column-status'},
      el('span', {text: `${st.columnFilters.size} columnas filtradas · ${rows.length} filas`}),
      button('Limpiar filtros de columnas', () => { st.columnFilters.clear(); st.columnSort = null; st.page = 1; paint(); }))] : []),
    el('div', { class: 'ci-matrix' }, el('table', { class: 'ci-table' }, el('thead', {}, header), body)),
    el('div', { class: 'ci-foot' },
      el('small', { class: 'ci-muted', text: `${rows.length} filas · Página ${st.page} de ${pages} · ${st.size} filas por página` }),
      el('div', {}, prev, ' ', next)),
  ];
}

/** @param {any} data @param {any} st @param {() => void} paint */
function people(data, st, paint) {
  const grid = el('div', { class: 'ci-resource-grid' });
  const capacity = p => (p?.capacidadHoras ?? data.diasHabiles * data.jornada) * st.jornada / data.jornada;
  for (const p of selectedPeople(data, st)) {
    const limit = capacity(p);
    const over = p.total > limit;
    const fill = el('i', { class: over ? 'over' : '' });
    fill.style.width = Math.min(100, limit ? (p.total / limit) * 100 : 0) + '%';
    grid.append(el('div', { class: 'ci-resource' }, personButton(p.nombre, st, paint),
      el('div', { class: 'ci-muted', text: `${formatRole(p.rol)} · ${p.banda}` }),
      el('div', { class: 'ci-pills ci-resource-gap' }, pill(over ? 'Sobre jornada' : p.total ? 'Dentro de capacidad' : 'Sin registros', over ? 'red' : 'green')),
      el('div', { class: 'ci-muted ci-resource-gap' },
        `Registradas: ${fmt(p.total)} h · Base: ${fmt(limit)} h`, el('br'),
        `Disponibles: ${fmt(limit - p.total)} h`),
      el('div', { class: 'ci-bar' }, fill)));
  }
  return grid;
}

/** @param {HTMLElement} box @param {any} st @param {() => void} paint */
export function render(box, st, paint) {
  const data = st.data;
  if (!data) return;
  const ind = indicators(data, st.jornada);
  const detailData = scopedData(data, st);
  const stats = [
    [data.ui?.peopleLabel || 'Personas vigentes', ind.people, `${ind.withHours} con horas registradas`],
    [data.workforce?.partial ? 'Capacidad disponible (parcial)' : 'Capacidad base', fmt(ind.base) + ' h', data.ui?.baseNote || 'Suma de capacidad por persona'],
    ['Horas registradas', fmt(ind.registered) + ' h', `${fmt(ind.billable)} h facturables`],
    ['Saldo disponible', fmt(ind.balance) + ' h', ind.balance < 0 ? 'Se superó la capacidad' : 'Capacidad base − horas registradas'],
    ['Utilización', ind.utilization == null ? '—' : fmt(ind.utilization) + '%', `${ind.over} persona(s) sobre jornada`],
  ];
  box.replaceChildren(el('div', { class: 'ci-kpis' }, ...stats.map((s) => el('div', { class: 'ci-card ci-stat' },
    el('span', { class: 'ci-icon' }, icon()), el('div', {}, el('small', { text: s[0] }), el('strong', { text: String(s[1]) }), el('small', { class: 'ci-muted', text: s[2] }))))));
  box.append(el('div', { class: 'ci-card' },
    el('div', { class: 'ci-section-head' }, el('h3', { text: 'Horas del mes · ' + st.mes }),
      el('div', { class: 'ci-pills' }, ...[...(!data.roc ? [['summary','Resumen mensual']] : []), ['matrix', data.roc ? 'Matriz por proyecto' : 'Matriz diaria'], ['people', 'Capacidad por recurso']]
        .map(([v, title]) => button(title, () => { st.view = v; st.page = 1; paint(); }, st.view === v)))),
    ...(st.view === 'matrix' ? matrix(data, st, paint) : [st.view === 'summary' ? renderMonthlySummary(detailData,st,paint) : people(detailData, st, paint)])));
  if (st.detailResource) {
    const section = renderResourceDetail(detailData, st.detailResource, () => {
      const name = st.detailResource;
      st.detailResource = '';
      paint();
      [...box.querySelectorAll('[data-resource-name]')].find((node) => node.getAttribute('data-resource-name') === name)?.focus();
    });
    box.lastElementChild?.replaceWith(section);
  }
  box.append(el('details', { class: 'ci-info' }, el('summary', { text: 'Fuentes y cálculo' }),
    data.ui?.notes || data.workforce?.note || ' personas de Bandas/rol con rol Dev, QA, ROC, Arq, BA o SM y banda vigente en el mes (sin banda, Baja ni NA). Horas: todo Clockify de esas personas, facturable o no, de lunes a viernes sin festivos de México, excepto Comida. Capacidad base = suma de las horas disponibles por persona. Delivery Manager y nombre del proyecto salen del inventario Summary, con respaldo de MPB, Proyectos e Histórico.'));
  if (data.workforce) {
    const source = data.workforce;
    box.append(el('details', { class: 'ci-info' },
      el('summary', {text: `Planilla Máster · ${source.pending.length} pendientes de revisión`}),
      el('p', {text: `Referencia al ${source.observed_on} · Revisión ${source.revision}`}),
      ...(source.error ? [el('p', {text: 'Actualización pendiente: ' + source.error})] : []),
      ...source.pending.map(item => el('p', {text: `${item.name}: ${item.reason}`})),
      ...source.excluded.map(item => el('p', {text: `${item.name}: ${item.reason}${item.department ? ' · ' + item.department : ''}`}))));
  }
}
