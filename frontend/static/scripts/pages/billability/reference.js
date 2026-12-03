// @ts-check
import { el } from '#app/lib/dom.js';
import { icon } from './reference_view.js';
export function mountReference() {
  [...document.querySelectorAll('.hero>.kc,.hero>.tot')].forEach((card,index) => {
    const copy=el('div',{class:'bill-kpi-copy'},...card.childNodes);
    card.replaceChildren(icon(['bars','file','globe'][index]),copy);
  });
  document.querySelectorAll('#bill-summary tbody tr').forEach(row => {
    const cell=row.lastElementChild;
    const percent=Number(cell.dataset.percent);
    if (!cell.dataset.percent) return;
    cell.replaceChildren(el('span',{class:`bill-global-pill ${percent>=70?'good':'warning'}`,text:cell.textContent.trim()}));
  });
}