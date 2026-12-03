// @ts-check
// Personas, bandas y tarifas de un Project ID; se piden al abrir el detalle.
import { apiGet } from '#app/data/api-client.js';
import { el } from '#app/lib/dom.js';
import { formatMoney, formatNumber } from '#app/lib/format.js';

const PENDING = 'Pendiente';
const text = (/** @type {unknown} */ value) => (value === null || value === undefined ? PENDING : String(value));
const rate = (/** @type {number | null} */ value) =>
  value === null || value === undefined
    ? PENDING
    : `$${value.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const hours = (/** @type {number | null} */ value) => (value === null || value === undefined ? PENDING : formatNumber(value));

/** @param {any} person */
function personRow(person) {
  const cost = person.missing
    ? person.cost > 0 ? `${formatMoney(person.cost)}*` : PENDING
    : formatMoney(person.cost);
  const personRate = person.missing && !(person.rate > 0) ? PENDING : rate(person.rate);
  const state = el('span', {
    class: `person-cost-state${person.missing ? ' missing' : ''}`,
    text: person.missing ? 'Falta banda o tarifa' : 'Horas × tarifa',
  });
  return el(
    'tr',
    {},
    ...[person.name, hours(person.hours), person.band, person.band_month, personRate, cost].map(
      (value) => el('td', { text: text(value) }),
    ),
    el('td', {}, state),
  );
}

/** @param {any} group */
function groupTable(group) {
  const titles = ['Persona', 'Horas', 'Banda', 'Mes de banda', 'Tarifa interna de banda (USD/h)', 'Costo', 'Estado'];
  const head = el('tr', {}, ...titles.map((title) => el('th', { text: title })));
  const people = group.people || [];
  return [
    el('h4', { text: text(group.label) }),
    el('div', { class: 'scroll' }, el('table', {}, head, ...people.map(personRow))),
    ...(people.length ? [] : [el('p', { text: 'Sin registros disponibles para este ID y periodo.' })]),
  ];
}

/**
 * Pide el desglose la primera vez que se abre cada detalle.
 * @param {HTMLElement} root
 * @param {() => Record<string, string>} period Filtros de periodo vigentes.
 */
export function bindPeople(root, period) {
  for (const details of /** @type {NodeListOf<HTMLDetailsElement>} */ (root.querySelectorAll('.opportunity-people'))) {
    let loaded = false;
    let busy = false;
    details.addEventListener('toggle', async () => {
      if (!details.open || loaded || busy) return;
      busy = true;
      const content = /** @type {HTMLElement} */ (details.querySelector('.opportunity-people-content'));
      content.textContent = 'Consultando personas y tarifas…';
      try {
        const { data } = await apiGet('costs/project/', {
          ...period(),
          id: details.dataset.project,
          nombre: details.dataset.account,
          oportunidad: details.dataset.opportunity,
        });
        const sprints = data.sprints || [];
        const groups = sprints.some((/** @type {any} */ g) => /^(S[0-9]|CR)/i.test(g.label))
          ? sprints
          : [{ label: 'Personas', people: data.people || [] }];
        const evidence = data.filter_evidence;
        const criteria = evidence?.criterion ? [el('details',{class:'opportunity-filter-evidence'},
          el('summary',{text:'Ver BOT, tareas y tags considerados'}),
          el('p',{text:`Criterio: ${evidence.criterion}${evidence.market ? ' · '+evidence.market : ''}`}),
          el('p',{text:'BOT utilizados: '+(evidence.bots?.join(', ') || 'Ninguno en los registros asignados')}),
          el('p',{text:'Filtro por tag: ninguno; la selección ROC usa BOT/tarea y mercado.'}),
          el('p',{text:'Tags encontrados (informativos): '+(evidence.tags?.join(', ') || (evidence.tags_available ? 'Sin tags en estos registros' : 'No disponibles en este corte'))}),
          el('ul',{},...(evidence.tasks || []).map(task=>el('li',{text:task})))
        )] : [];
        content.replaceChildren(
          el('p', { text: `Clockify: ${data.clockify_id || data.id} · ${data.scope_start || ''}${data.scope_end ? ' a '+data.scope_end : ''}` }),
          ...(data.scope_months?.length ? [el('p',{text:'Meses exclusivos según DataRevenue G: '+data.scope_months.join(', ')})] : []),
          ...(data.overlap_months?.length ? [el('p',{text:'Meses superpuestos pendientes, sin horas asignadas: '+data.overlap_months.join(', ')})] : []),
          ...(evidence?.criterion ? [el('p',{class:'roc-selection-summary',text:`ROC · BOT: ${evidence.bots?.join(', ') || 'sin registros asignados'}${evidence.market ? ' · Mercado: '+evidence.market : ''} · Filtro por tag: ninguno`})] : []),
          ...criteria,
          ...(data.overlap_months?.length && !(data.people || []).length
              ? [el('p',{text:'Sin horas asignadas a esta oportunidad: los meses coinciden con otras oportunidades.'})]
              : groups.flatMap(groupTable)),
        );
        loaded = true;
      } catch (error) {
        const message = error instanceof Error ? error.message : 'No se pudo consultar el detalle';
        content.textContent = `${message} · Cierra y abre para reintentar.`;
      } finally {
        busy = false;
      }
    });
  }
}
