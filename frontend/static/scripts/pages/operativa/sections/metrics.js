// @ts-check
// Resumen: cinco tarjetas con proyectos, salud e inversion.
import { el, svg } from '#app/lib/dom.js';
import { formatNumber } from '#app/lib/format.js';
import { icon } from '#app/ui/icons.js';
import { loadingValue } from './loading.js';

import { renewalView } from './renewals_model.js?v=20261120-integer-hours';

const NO_VALUE = '—';

/**
 * @param {string} id
 * @param {'play'|'pause'|'check'|'target'|'people'|'chart'|'coins'} iconName
 * @param {string} tone
 * @param {string} title
 * @param {string | number} value
 * @param {string} [note]
 */
function card(id, iconName, tone, title, value, note = '') {
  return el(
    'div',
    { class: 'ops-metric', id },
    el('div', { class: 'ops-metric-head' }, el('span', { class: `ops-icon ${tone}` }, iconName==='coins' ? svg('svg',{viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.8,'aria-hidden':'true'},svg('ellipse',{cx:12,cy:5,rx:8,ry:3}),svg('path',{d:'M4 5v14c0 4 16 4 16 0V5M4 10c0 4 16 4 16 0M4 15c0 4 16 4 16 0'})) : icon(iconName)), title),
    el('div', { class: 'ops-value' }, value === NO_VALUE ? loadingValue() : String(value)),
    el('div', { class: 'ops-note', text: note }),
  );
}


/**
 * @param {HTMLElement} root
 * @param {any} view Contrato de Operativa ya combinado.
 */
export function renderMetrics(root, view) {
  const noPortfolio = view.loading || view.portfolio_unavailable;
  const noHealth = noPortfolio || view.consumption_pending;
  const { summary, investment } = view;
  const hours = (/** @type {number | null} */ value) =>
    investment.complete && value !== null ? `${formatNumber(value, 0)} h` : NO_VALUE;
  const totals = renewalView(view);
  const ready = !noHealth;
  const showRenewals = totals.renewable || !view.filters.service;
  root.classList.toggle('ops-summary-delivery', /^(raas|ixb)$/i.test(view.filters.service || ''));
  const amount = n => ready && n !== null && n !== undefined && Number.isFinite(Number(n))
    ? `${formatNumber(Number(n), 0)} h`
    : NO_VALUE;
  const hoursCard = (id, tone, title, value) => {
    const item = card(id, 'chart', tone, title, amount(value));
    if (ready) {
      const exact = `${formatNumber(value,2)} horas`;
      item.querySelector('.ops-value').title = exact;
      item.querySelector('.ops-value').setAttribute('aria-label', exact);
    }
    return item;
  };
  const investmentRows = totals.renewable ? [] : [
    card('ops-investment-operational', 'coins', 'violet', 'Inversión operativa acumulada', hours(investment.operational)),
    card('ops-investment-commercial', 'chart', 'amber', 'Inversión comercial acumulada', hours(investment.commercial)),
  ];
  root.replaceChildren(
    el('div', {class:'ops-primary-metrics'},
      card('ops-metric-progress', 'play', 'ok', 'Proyectos en ejecución', noPortfolio ? NO_VALUE : summary.in_progress),
      showRenewals
        ? card('ops-metric-renewals', 'target', 'amber', 'Próximos a renovar', noHealth ? NO_VALUE : totals.renewals.length)
        : card('ops-metric-paused', 'pause', 'bad', 'Suspendidos', noPortfolio ? NO_VALUE : summary.paused),
      ...(showRenewals ? [card('ops-metric-fte','people','blue',totals.renewable ? 'FTE' : 'FTE AER / T&M', ready && totals.fte !== null ? formatNumber(totals.fte,2) : NO_VALUE)] : []),
      hoursCard('ops-metric-budget','violet','Budget',totals.budget),
      hoursCard('ops-metric-burn','blue','Burn',totals.burn),
      hoursCard('ops-metric-etc','ok','ETC',totals.etc),
    ),
    ...(investmentRows.length ? [el('div', {class:'ops-investment-summary'}, ...investmentRows)] : []),
  );
  for (const placeholder of root.querySelectorAll('.ops-loading-value')) {
    const investmentCard = placeholder.closest('[id^="ops-investment-"]');
    const waiting = investmentCard
      ? view.loading || investment.loading
      : view.loading || view.consumption_pending;
    if (!waiting || view.portfolio_unavailable) placeholder.replaceWith(NO_VALUE);
  }
}
