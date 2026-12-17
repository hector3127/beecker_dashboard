import { apiGet } from '#app/data/api-client.js';
import { loadingSection } from './loading.js?v=20261127-sections';

function openMonthlyDetail(month) {
  const body = el('div', {class: 'ops-month-detail-body', text: 'Cargando registros…'});
  const close = el('button', {type: 'button', class: 'ops-button', text: 'Cerrar'});
  const dialog = el('dialog', {class: 'ops-month-detail', 'aria-label': 'Detalle mensual de horas'},
    el('header', {}, el('h2', {text: 'Detalle de horas · ' + month}), close), body);
  const controller = new AbortController();
  close.addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => { controller.abort(); dialog.remove(); });
  document.body.append(dialog);
  dialog.showModal();
  apiGet('screens/capacidad/diaria/', {mes: month}, {signal: controller.signal}).then(({data}) => {
    if (!data.ok) throw new Error(data.error);
    const search = el('input', {type: 'search', placeholder: 'Buscar persona, proyecto o servicio', 'aria-label': 'Buscar en el detalle'});
    const rows = (data.detalleMensual ?? []).map(row => el('tr', {},
      ...[row.persona, row.proyecto || 'Sin proyecto', row.servicio,
        row.facturable ? 'Facturable' : 'No facturable', formatNumber(row.horas, 2) + ' h']
        .map(text => el('td', {text}))));
    const empty = el('p', {text: 'Sin registros para esta consulta.'});
    const filter = () => {
      const query = search.value.trim().toLocaleLowerCase();
      for (const row of rows) row.hidden = !row.textContent.toLocaleLowerCase().includes(query);
      empty.hidden = rows.some(row => !row.hidden);
    };
    search.addEventListener('input', filter);
    body.replaceChildren(search, el('table', {},
      el('thead', {}, el('tr', {}, ...['Persona', 'Proyecto', 'Servicio', 'Tipo de hora', 'Horas']
        .map(text => el('th', {scope: 'col', text})))),
      el('tbody', {}, ...rows)), empty);
    filter();
  }).catch(error => { if (!controller.signal.aborted) body.textContent = error.message; });
}

// @ts-check
// view: operativa/sections/capacity. Original data, ordering and interactions are preserved.
import { el } from "#app/lib/dom.js";
import { formatNumber } from "#app/lib/format.js";
import { icon } from "#app/ui/icons.js";
import {
  NO_VALUE,
  RESTRICTED,
  known,
  hours,
  meterPercent,
  ratio,
} from "./capacity_model.js?v=20261124-capacity-restore";
/**
 * @param {string} label
 * @param {any} value
 * @param {string} note
 * @param {any} tone
 */
export function stat(label, value, note, tone) {
  return el(
    "div",
    { class: `capacity-stat ${tone}` },
    el("span", { class: "capacity-stat-label", text: label }),
    el("strong", { text: hours(value) }),
    el("small", { text: note }),
  );
}
/**
 * @param {string} label
 * @param {any} value
 * @param {string} note
 * @param {string} glyph
 */
export function detail(label, value, note, glyph, href = '') {
  return el(
    href ? "a" : "div",
    { class: "capacity-detail-row", ...(href ? {href, 'aria-label': `Ver registros de ${label}`} : {}) },
    el("span", { class: "capacity-detail-icon" }, icon(glyph, 20)),
    el("span", { text: label }),
    el(
      "div",
      {},
      el("strong", { text: hours(value) }),
      el("small", { text: note }),
    ),
  );
}
/**
 * @param {HTMLElement} root
 * @param {Record<string, any>|null} capacity
 */
export function renderCapacity(root, capacity) {
  root.setAttribute('aria-busy', String(Boolean(capacity?.loading && !capacity?.error)));
  const section = root.closest(".ops-capacity-section");
  const details = section?.querySelector("#ops-capacity-details");
  const period = section?.querySelector("#ops-capacity-month");
  if (period) period.textContent = capacity?.month || 'Consultando periodo…';
  if (!capacity) {
    details?.replaceChildren();
    root.replaceChildren(el('p', {class:'ops-muted', text:RESTRICTED}));
    return;
  }
  if (capacity.loading && !capacity.error) {
    root.replaceChildren(loadingSection('Cargando capacidad…'));
    details?.replaceChildren(loadingSection('Cargando horas…'));
    return;
  }
  const left = el('div', {class:'capacity-main'},
    el('div', {class:'capacity-main-heading'},
      el('span', {class:'capacity-main-icon'}, icon('team',25)),
      el('h3', {text:'Saldo de capacidad'}),
      el('span', {class:'capacity-info', title:'Capacidad al corte menos horas registradas.', text:'ⓘ'})),
    el('strong', {class:'capacity-main-value', text:known(capacity.available) ? formatNumber(capacity.available,0) : NO_VALUE}),
    el('div', {class:'capacity-cut-summary'},
      el('span',{text:'Capacidad al corte'}),
      el('strong',{text:hours(capacity.base)})),
    el('p', {class:'capacity-main-period', text:`${capacity.month || ''} · ${capacity.people ?? '—'} personas vigentes · ${capacity.registered_people ?? '—'} con horas`}));
  if (capacity.loading || capacity.error) {
    details?.replaceChildren();
    root.replaceChildren(left, el('p', {class:'ops-muted capacity-message',text:capacity.error || 'Calculando capacidad y horas registradas…'}));
    return;
  }
  const usageKnown = known(capacity.consumed) && known(capacity.base) && capacity.base > 0;
  const actualPercent = usageKnown ? Math.round(capacity.consumed / capacity.base * 100) : 0;
  const center = el('div', {class:'capacity-usage'},
    el('h3', {}, 'Uso de la capacidad del equipo ', el('span', {class:'capacity-info',title:'Horas registradas divididas entre capacidad al corte.',text:'ⓘ'})),
    el('div', {class:'capacity-meter-row'},
      el('progress', {class:'ops-meter',max:100,value:Math.min(100,actualPercent),role:'img','aria-label':usageKnown ? `Horas registradas respecto a capacidad base: ${actualPercent}%` : 'Uso de capacidad pendiente'}),
      el('div', {class:'capacity-meter-value'},el('strong',{text:usageKnown ? `${actualPercent}%` : NO_VALUE}),el('span',{text:'utilizado'}))),
    el('div',{class:'capacity-stats'},
      stat('Horas facturables',capacity.billable,ratio(capacity.billable,capacity.base),'capacity-stat-billable'),
      stat('Horas no facturables',known(capacity.nonbillable) ? capacity.nonbillable : capacity.consumed - capacity.billable,ratio(known(capacity.nonbillable) ? capacity.nonbillable : capacity.consumed - capacity.billable,capacity.base),'capacity-stat-available'),
      stat('Horas registradas',capacity.consumed,'Facturables y no facturables','capacity-stat-estimated')),
    el('div',{class:'capacity-notes'},el('span',{'aria-hidden':'true',text:'ⓘ'}),
      el('div',{},el('p',{text:capacity.refresh_error || (capacity.workforce ? 'Plantilla de Planilla Máster y horas reales de Clockify. ' + (capacity.workforce.partial ? 'Datos parciales: revisa los pendientes en Capacidad instalada.' : 'Vigencias de RH; se conservan las exclusiones de capacidad confirmadas.') : 'Horas reales de Clockify de las personas con banda vigente en el mes, facturables o no y sin Comida.')}),
        el('p',{text:`Capacidad ${capacity.through ? 'al '+capacity.through.split('-').reverse().join('/') : 'base del mes'}: ${hours(capacity.base,0)}${capacity.cutoff ? ' · corte '+capacity.cutoff.slice(11,16) : ''}. Horas registradas: ${hours(capacity.consumed)}.`}))));
  details?.replaceChildren(...(capacity.categories || []).map(row => {
    const params = new URLSearchParams({mes: capacity.month, categoria: row.label, vista: 'matriz'});
    const item = detail(row.label, row.hours, '', 'chart', '/capacidad-instalada/?' + params);
    item.title = (row.projects || []).map(p => `${p.name}: ${hours(p.hours)}`).join('\n');
    return item;
  }));
  const leftContent = el('div', {class:'capacity-centered-content'}, ...[...left.children].slice(0,-1));
  left.prepend(leftContent);
  const usageContent = el('div', {class:'capacity-centered-content'}, ...[...center.children].slice(0,-1));
  center.prepend(usageContent);
  left.classList.add('capacity-vertically-centered');
  center.classList.add('capacity-vertically-centered');
  root.replaceChildren(left, center);
}
