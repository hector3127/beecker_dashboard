import { el } from '#app/lib/dom.js';

export function loadingValue(label = 'Cargando dato…') {
  return el('span', {class:'ops-loading-value', 'aria-busy':'true', 'aria-label':label},
    el('span', {class:'metric-skeleton', 'aria-hidden':'true'}),
    el('span', {class:'metric-spinner', 'aria-hidden':'true'}),
    el('span', {class:'metric-loading-label', text:label}));
}

export function loadingSection(label) {
  return el('div', {class:'ops-section-loading', role:'status'}, loadingValue(label));
}
