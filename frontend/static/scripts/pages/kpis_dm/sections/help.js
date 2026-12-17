// Ayudas del KPI: disponibles con ratón, teclado o toque.
import { el } from '#app/lib/dom.js';

let serial = 0;

export function indicatorHelp(label, text) {
  const id = `kpi-help-${++serial}`;
  const button = el('button', { type: 'button', class: 'kpi-info-button', 'aria-label': `Información de ${label}`, 'aria-expanded': 'false', 'aria-describedby': id, text: 'i' });
  const tip = el('span', { class: 'kpi-info-content', id, role: 'tooltip', hidden: true, text });
  const wrapper = el('span', { class: 'kpi-info' }, button, tip);
  let hovered = false, focused = false, pinned = false;
  const update = () => {
    const open = hovered || focused || pinned;
    tip.hidden = !open;
    button.setAttribute('aria-expanded', String(open));
  };
  wrapper.addEventListener('pointerenter', event => { if (event.pointerType === 'mouse') { hovered = true; update(); } });
  wrapper.addEventListener('pointerleave', () => { hovered = false; update(); });
  button.addEventListener('focus', () => { focused = true; update(); });
  button.addEventListener('blur', () => { focused = pinned = false; update(); });
  button.addEventListener('click', () => { pinned = !pinned; if (!pinned) focused = hovered = false; update(); });
  button.addEventListener('keydown', event => { if (event.key === 'Escape') { hovered = focused = pinned = false; update(); event.preventDefault(); } });
  return wrapper;
}

export function sectionHeading(title, explanation) {
  return el('header', { class: 'kpi-section-heading' }, el('h2', { text: title }), indicatorHelp(title, explanation));
}
