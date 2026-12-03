// @ts-check
// Facturabilidad: cifra del mes y grafica mensual; el calculo es del servidor.
import { readParams, writeParams } from '#app/data/url-state.js';
import { el } from '#app/lib/dom.js';
import { createBillingChart } from '#app/ui/billing-chart.js';
import { loadingSection } from './loading.js?v=20261127-sections';

let range='9';
let selectedMonth=readParams().get('mes_facturabilidad');
const RESTRICTED = 'Cifras del equipo completo: no disponibles con tu acceso.';

/**
 * @param {HTMLElement} root
 * @param {{restricted: boolean, data: any | null, failed: boolean}} state
 */
export function renderBilling(root, { restricted, data, failed }) {
  root.setAttribute('aria-busy', String(!restricted && !data && !failed));
  const picker=document.getElementById('ops-billing-range');
  if(picker){picker.value=range;picker.disabled=restricted||!data;picker.onchange=()=>{range=picker.value;if(range!=='all'&&!data.months.slice(-Number(range)).some(month=>month.month===selectedMonth))selectedMonth=null;renderBilling(root,{restricted,data,failed});};}
  if (restricted) {
    root.replaceChildren(el('p', { class: 'ops-muted', text: RESTRICTED }));
  } else if (data) {
    let months=range==='all'?data.months:data.months.slice(-Number(range));
    if (selectedMonth && !months.some(month=>month.month===selectedMonth) && data.months.some(month=>month.month===selectedMonth)) {
      range='all'; months=data.months;
      if(picker) picker.value=range;
    }
    root.replaceChildren(createBillingChart({...data,months},{selectedMonth,onSelect:month=>{selectedMonth=month;writeParams({mes_facturabilidad:month},{push:false});}}));
  } else if (failed) {
    root.replaceChildren(el('p', { class: 'ops-muted', text: 'No se pudo cargar facturabilidad. Consulta el detalle o vuelve a actualizar.' }));
  } else {
    root.replaceChildren(loadingSection('Cargando facturabilidad…'));
  }
}
