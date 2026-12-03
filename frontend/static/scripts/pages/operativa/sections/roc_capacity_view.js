import { el } from '#app/lib/dom.js';
import { formatNumber } from '#app/lib/format.js';
import { icon } from '#app/ui/icons.js';
import { stat, detail } from './capacity_view.js?v=20261127-loading';
import { hours, known, ratio } from './capacity_model.js';
import { loadingSection } from './loading.js?v=20261127-sections';

export function renderRocCapacity(root, data) {
  root.setAttribute('aria-busy', String(Boolean(data?.loading && !data?.error)));
  const section = root.closest('.ops-capacity-section');
  const details = section.querySelector('#ops-capacity-details');
  section.classList.add('capacity-clockify');
  details.replaceChildren();
  section.querySelector('#ops-capacity-month').textContent = data?.month || 'Capacidad ROC';
  if (data?.loading && !data?.error) {
    root.replaceChildren(loadingSection('Cargando capacidad ROC…'));
    details.replaceChildren(loadingSection('Cargando horas…'));
    return;
  }
  if (!data || data.loading || data.error) {
    root.replaceChildren(el('p', {class:'ops-muted capacity-message'}, data?.error || (data?.loading ? 'Cargando capacidad ROC…' : 'Cifras ROC no disponibles con tu acceso.')));
    return;
  }
  const used = known(data.actual) && known(data.capacity) && data.capacity > 0
    ? data.actual / data.capacity * 100 : null;
  const left = el('div',{class:'capacity-main'},
    el('div',{class:'capacity-main-heading'},el('span',{class:'capacity-main-icon'},icon('team',25)),el('h3',{},'Saldo de capacidad')),
    el('strong',{class:'capacity-main-value'},known(data.difference) ? formatNumber(data.difference,0) : '—'),
    el('p',{class:'capacity-main-caption'},data.difference < 0 ? 'horas sobre la capacidad del mes' : 'horas del mes pendientes de consumir'),
    el('div', {class:'capacity-cut-summary'}, el('span', {}, 'Capacidad del mes'), el('strong', {}, hours(data.capacity))),
    el('p',{class:'capacity-main-period'},`${data.month} · ${data.resources ?? '—'} recursos asignados · ${data.people_with_hours ?? '—'} con horas`));
  const center = el('div',{class:'capacity-usage'},
    el('h3',{},'Uso de la capacidad ROC'),
    el('div',{class:'capacity-meter-row'},
      el('progress',{class:'roc-capacity-meter',max:100,value:Math.min(100,Math.max(0,used ?? 0)),'aria-label':used == null ? 'Uso de capacidad pendiente' : `Uso de capacidad ROC: ${formatNumber(used,1)}%`}),
      el('div',{class:'capacity-meter-value'},el('strong',{},used == null ? '—' : `${formatNumber(used,0)}%`),el('span',{},'utilizado'))),
    el('div',{class:'capacity-stats'},
      stat('Horas facturables',data.billable,ratio(data.billable,data.capacity),'capacity-stat-billable'),
      stat('Horas no facturables',known(data.actual) && known(data.billable) ? data.actual-data.billable : null,ratio(known(data.actual) && known(data.billable) ? data.actual-data.billable : null,data.capacity),'capacity-stat-available'),
      stat('Horas registradas',data.actual,'Facturables y no facturables','capacity-stat-estimated')),
    el('div',{class:'capacity-notes'},el('span',{'aria-hidden':'true'},'ⓘ'),el('div',{},
      el('p',{},`Grupo ROC de Clockify${data.cut ? ' al '+data.cut.split('-').reverse().join('/') : ': importación pendiente'}. Incluye actividades internas y excluye Comida.`),
      el('p',{},`Capacidad del mes completo: ${data.resources ?? '—'} recursos × ${data.working_days ?? '—'} días × ${data.hours_per_day ?? '—'} h. ${data.capacity_adjustment ? `Ajuste mensual: ${hours(data.capacity_adjustment)}. ` : ''}${data.partial ? 'Consumo parcial. ' : ''}El saldo no confirma eficiencia.`))));
  const groups = data.consumption?.groups;
  details.replaceChildren(...(groups ? groups.map(group=> {
    const summary = detail(group.label,group.hours,`${group.entries} registros`,'chart');
    if (group.key !== 'internal') return summary;
    return el('div', {class:'roc-capacity-categories', role:'group', 'aria-label':'Desglose de carga operativa'}, ...(group.items || []).map(item => {
      const row = detail(item.label,item.hours,'','chart','/operativa/capacidad-roc/?'+new URLSearchParams({mes:data.month,categoria:item.key}));
      row.classList.add('roc-capacity-category');
      return row;
    }));
  }) : [
    detail('Consumo ROC (Clockify)',data.actual,`${data.entries ?? '—'} registros · ${data.people_with_hours ?? '—'} personas con horas`,'pause'),
    detail('Horas facturables',data.billable,ratio(data.billable,data.capacity),'chart'),
    detail('Capacidad asignada del mes',data.capacity,`${data.resources ?? '—'} recursos · calendario mensual confirmado`,'target')]));
  for (const panel of [left, center]) {
    const content = el('div', {class:'capacity-centered-content'});
    content.append(...[...panel.children].slice(0, -1));
    panel.prepend(content);
    panel.classList.add('capacity-vertically-centered');
  }
  root.replaceChildren(left,center);
}
