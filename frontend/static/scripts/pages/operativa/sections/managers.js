// @ts-check
// Delivery Managers: una tarjeta por persona en un carrusel con desplazamiento.
import { el } from '#app/lib/dom.js';
import { icon } from '#app/ui/icons.js';
import { formatNumber } from '#app/lib/format.js';

import { renewalView } from './renewals_model.js?v=20261118-portfolio-progress';

const NO_VALUE = '—';

/** Texto cuando no hay tarjetas que mostrar. @param {any} view */
function emptyText(view) {
  if (view.loading) return 'Calculando proyectos por Delivery Manager…';
  if (view.portfolio_unavailable) return 'No se pudieron consultar los proyectos. Vuelve a actualizar los datos.';
  if (view.filters.service || view.filters.client) return 'Ningún proyecto coincide con los filtros.';
  return 'Sin proyectos que mostrar todavía.';
}

/** @param {number} value @param {boolean} ready */
const hours = (value, ready) => (ready ? `${formatNumber(value, 1)} h` : NO_VALUE);
/** @param {string} label @param {string | number} value */
const row = (label, value) => el('div', { class: 'm2' }, el('span', { class:'dm-row-label' }, icon(label==='Proyectos en ejecución'?'play':label==='Próximos a renovar'?'target':'chart',16), label), el('b', { text: value }));

/**
 * @param {any} manager
 * @param {any} view
 * @param {{managerUrl: string}} urls
 */
function managerCard(manager, view, urls) {
  const { investment } = manager;
  const pending = view.loading || view.portfolio_unavailable || view.consumption_pending;
  const totals = renewalView(view);
  const renewals = totals.renewals.filter(p => p.manager === manager.name).length;
  const href = `${urls.managerUrl.replace('slug-placeholder', manager.slug)}?nombre=${encodeURIComponent(manager.name)}`;
  return el(
    'div',
    { class: 'dm-card dm-card-renewal' },
    el(
      'div',
      { class: 'dm-card-head' },
      el('span', { class: 'ops-icon brand', text: manager.initials }),
      el('div', {}, el('b', {}, el('a', { href, text: manager.name })), el('div', { class: 'dm-role', text: 'Delivery Manager' })),
    ),
    row('Proyectos en ejecución', view.loading || view.portfolio_unavailable ? NO_VALUE : manager.in_progress),
    row('Próximos a renovar', !view.filters.service || totals.renewable ? (pending ? NO_VALUE : renewals) : 'No aplica'),
    ...(totals.renewable ? [] : [el(
      'div',
      { class: 'dm-investment' },
      row('Inversión comercial', hours(investment.commercial, investment.ready)),
      row('Inversión operativa', hours(investment.operational, investment.ready)),
    )]),
  );
}

/**
 * Reemplaza el contenido de la seccion conservando su encabezado.
 * @param {HTMLElement} root La seccion #ops-managers.
 * @param {any} view Contrato de Operativa ya combinado.
 * @param {{managerUrl: string}} urls
 */
export function renderManagers(root, view, urls) {
  const oldTrack = root.querySelector('.dm-track');
  const scroll = oldTrack ? oldTrack.scrollLeft : 0;
  root.querySelector('.dm-carousel, .vacio')?.remove();
  if (!view.managers.length) {
    root.append(el('div', { class: 'vacio', text: emptyText(view) }));
    return;
  }
  const track = el('div', { class: 'dm-track', tabindex: 0, 'aria-label': 'Tarjetas de Delivery Managers; desplaza para ver todos' });
  track.append(...view.managers.map((/** @type {any} */ m) => managerCard(m, view, urls)));
  const step = (/** @type {number} */ direction) => () => {
    const first = track.firstElementChild;
    if (!first) return;
    track.scrollBy({
      left: direction * (first.getBoundingClientRect().width + 14),
      behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
    });
  };
  root.append(
    el(
      'section',
      { class: 'dm-carousel', 'aria-label': 'Delivery Managers' },
      el(
        'div',
        { class: 'dm-controls' },
        el(
          'div',
          {},
          el('button', { type: 'button', 'aria-label': 'Ver Delivery Managers anteriores', onclick: step(-1), text: '←' }),
          el('button', { type: 'button', 'aria-label': 'Ver siguientes Delivery Managers', onclick: step(1), text: '→' }),
        ),
      ),
      track,
    ),
  );
  track.scrollLeft = scroll;
}
