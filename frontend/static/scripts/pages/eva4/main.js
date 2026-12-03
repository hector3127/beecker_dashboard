import { icon } from "./report_table.js";
// @ts-check
// EVA-04: consulta el mes actual y presenta las secciones de la pantalla.
import { apiGet } from '#app/data/api-client.js';
import { el } from '#app/lib/dom.js';
import { formatDateTime } from '#app/lib/format.js';
import { clearState, showError, showLoading } from '#app/ui/states.js';
import { renderClients } from './sections/clients.js';
import { renderProcesses } from './sections/processes.js?v=20261029-no-aer';
import { renderRenewals } from './sections/renewals.js';
import { processBalanceSummary } from './summary_model.js?v=20261127-roc-summary';

/** @param {string} id */
const byId = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
document.querySelector('.eva4-banner-title').before(icon('gear'));
const errorBox = byId('eva4-error');
const content = byId('eva4-content');
const source = byId('eva4-source');
const pickerConfig = JSON.parse(/** @type {string} */ (byId('eva4-picker').textContent));

const count = el('p', { id: 'eva4-count', class: 'sr-only', role: 'status', 'aria-live': 'polite' });

/** @param {any} data */
function sourceNote(data) {
  if (!data.available) return 'Solo lectura.';
  const { hours_origin: origin, hours_source: sheet } = data.notes;
  const hours = origin === 'database' ? '(base de datos)' : `(hoja ${sheet})`;
  const loaded = formatDateTime(data.loaded_at);
  return `Fuentes: ROC (Google Sheets) y horas de Clockify ${hours} · Consumo ${data.month} · Solo lectura${loaded ? ` · ${loaded}` : ''}.`;
}

/** @param {any} summary */
function kpis(data) {
  const summary = data.summary;
  const {exceeded, pending} = processBalanceSummary(data);
  const chip=(n,label,name,note,help,tone='')=> {
    const id = `eva4-info-${label.replace(/[^a-z0-9]+/g,'-')}`;
    const tip = el('aside',{id,class:'eva4-kpi-help',role:'tooltip',hidden:true},help);
    const info = el('button',{type:'button',class:'eva4-kpi-info','aria-label':`Información de ${label}`,'aria-describedby':id},'i');
    const show = () => {tip.hidden=false;};
    const hide = () => {tip.hidden=true;};
    info.addEventListener('click',show);
    info.addEventListener('focus',show);
    info.addEventListener('pointerenter',show);
    info.addEventListener('keydown',event=>{if(event.key==='Escape')hide();});
    const card = el('article',{class:`eva4-kpi kpi-${name} ${tone}`},icon(name),
      el('div',{},el('b',{text:n==null?'Pendiente':Number(n).toLocaleString('es-MX',{maximumFractionDigits:0})}),el('span',{text:` ${label}`}),el('small',{},note)),info,tip);
    card.addEventListener('pointerleave',()=>{if(document.activeElement!==info)hide();});
    card.addEventListener('focusout',hide);
    return card;
  };
  return el('div',{class:'eva4-kpis'},
    chip(summary.total,'procesos','layers','Inventario vigente','Procesos activos y suspendidos registrados en EVA 4.'),
    chip(summary.active,'activos','play','En operación','Procesos registrados como activos en EVA 4.'),
    chip(summary.renewal_count,'renovaciones','renew','Vencidos y próximos 90 días','Contratos del corte vigente con fecha de renovación vencida o dentro de los próximos 90 días.',summary.renewal_count>0?'is-attention':''),
    chip(summary.suspended,'suspendidos','pause',summary.suspended>0?'Seguimiento requerido':'Estado registrado','Procesos registrados como suspendidos en EVA 4. No equivale a fallas de servicio.',summary.suspended>0?'is-attention':''),
    chip(exceeded,'sobre límite','database',pending>0?`Sin balance: ${pending}`:'Consumo de soporte','Procesos activos con Hours Balance negativo. Los procesos sin balance no se evalúan.',exceeded>0?'is-exceeded':''),
    chip(pending,'sin balance','layers','Datos por completar','Procesos activos sin balance de horas disponible. No se consideran procesos dentro de límite.'));
}

/** @param {any} data */
function render(data) {
  errorBox.replaceChildren();
  if (data.error) {
    const note = data.available ? ' Se conserva el último corte disponible.' : '';
    errorBox.append(el('div', { class: 'err', text: data.error + note }));
  }
  clearState(content);
  if (data.available) {
    content.append(kpis(data));
    const tables = el('div', { class: 'eva4-tables' });
    renderClients(tables, data);
    renderRenewals(tables, data);
    content.append(tables);
    renderProcesses(content, data, [count]);
  }
  source.textContent = sourceNote(data);
}

let controller = new AbortController();

async function load() {
  controller.abort(); // elegir otro mes cancela la consulta anterior
  controller = new AbortController();
  const { signal } = controller;
  showLoading(content, 'Consultando el mes…');
  try {
    const body = await apiGet('screens/eva4/', { mes: pickerConfig.value }, { signal });
    render(body.data);
  } catch (error) {
    if (signal.aborted) return;
    errorBox.replaceChildren();
    showError(content, error, { onRetry: load });
  }
}

load();
