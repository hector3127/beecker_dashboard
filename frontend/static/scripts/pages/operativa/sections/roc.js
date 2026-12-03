import { el } from '#app/lib/dom.js';
import { icon } from '#app/ui/icons.js';
import { operationComparison } from './roc_consumption_view.js?v=20261127-roc-clean';

const fmt = (value, digits = 0) => Number(value).toLocaleString('es-MX', {maximumFractionDigits:0});
const hours = value => value == null ? 'Pendiente' : `${fmt(value)} h`;
const detailHours = value => value == null ? 'Pendiente' : `${fmt(value,2)} h`;
const table = (headers, rows, label) => {
  rows.forEach(row=>[...row.children].forEach((cell,index)=>{
    if(cell.tagName==='TD')cell.setAttribute('data-label',headers[index]);
  }));
  return el('div', {class:'ops-renewals-scroll', tabindex:0, role:'region', 'aria-label':label},
  el('table', {class:'ops-renewals-table'},
    el('thead', {}, el('tr', {}, ...headers.map(text => el('th', {scope:'col'}, text)))),
    el('tbody', {}, ...rows)));
};
let selection = '';

function summaryCard(label, value, note, tone, glyph, help) {
  const helpId = `roc-info-${label.toLowerCase().replace(/[^a-z0-9]+/g,'-')}`;
  const popup = el('div', {id:helpId, class:'roc-summary-help', role:'tooltip', hidden:true}, help);
  const button = el('button', {type:'button', class:'roc-summary-info', 'aria-label':`Información de ${label}`, 'aria-describedby':helpId, 'aria-expanded':'false'}, 'i');
  const show = () => {popup.hidden=false;button.setAttribute('aria-expanded','true');};
  const hide = () => {popup.hidden=true;button.setAttribute('aria-expanded','false');};
  button.addEventListener('pointerenter',show);
  button.addEventListener('focus',show);
  button.addEventListener('click',show);
  button.addEventListener('keydown',event=>{if(event.key==='Escape')hide();});
  const card = el('article', {class:`ops-metric roc-summary-metric is-${tone}`, 'data-metric':label},
    el('div', {class:'ops-metric-head'}, el('span', {class:`ops-icon ${tone}`},icon(glyph)),el('span', {}, label)),button,
    el('div', {class:'ops-value'},value), el('div', {class:'roc-summary-card-note'},note), popup);
  card.addEventListener('pointerleave',()=>{if(document.activeElement!==button)hide();});
  card.addEventListener('focusout',hide);
  return card;
}

function summaryCards(selected, report) {
  const count = n => n == null ? 'Pendiente' : fmt(n);
  const budget = selected.committed ?? null, burn = selected.actual ?? null;
  const etc = budget != null && burn != null ? budget-burn : null;
  const available = Boolean(report?.available);
  const active = available ? report.summary?.active ?? null : null;
  const renewals = available ? report.summary?.renewal_count ?? null : null;
  return [
    el('div', {class:'ops-roc-metrics roc-executive-summary'},
      summaryCard('Procesos activos', count(active), 'Operación vigente · EVA 4', 'ok', 'play', 'Procesos activos de EVA 4. El conteo corresponde a procesos, no a proyectos únicos.'),
      summaryCard('Próximos a renovar', count(renewals), 'Vencidos y próximos 90 días', renewals==null?'violet':renewals>0?'amber':'ok', 'target', 'Contratos por renovar del corte vigente de EVA 4. Incluye vencidos y próximos 90 días.'),
      summaryCard('FTE ROC', count(selected.fte_available), selected.fte_consumed==null?'Plan mensual':`${fmt(selected.fte_consumed)} FTE consumidos`, 'blue', 'people', 'Recursos del plan mensual ROC. FTE consumidos equivale a horas registradas divididas entre jornada mensual.'),
      summaryCard('Budget', hours(budget), 'Presupuesto del mes', 'violet', 'chart', 'Budget mensual confirmado de ROC, en horas. No es la capacidad del equipo ni un importe monetario.'),
      summaryCard('Burn', hours(burn), selected.utilization==null?'Consumo de Clockify':`${fmt(selected.utilization)}% de la capacidad`, etc!=null && etc<0?'bad':'blue', 'chart', 'Horas totales registradas por ROC al corte, sin Comida. Incluye operación, carga operativa y apoyo a otras áreas.'),
      summaryCard('ETC', hours(etc), etc==null?'Budget o Burn pendientes':etc<0?'Horas sobre el Budget':'Budget pendiente de consumir', etc==null?'violet':etc<0?'bad':'ok', 'chart', 'Budget menos Burn, en horas. Un saldo negativo indica exceso; es distinto del saldo de capacidad.')),
  ];
}

function consumptionPanel(selected, months) {
  const report = selected.consumption;
  if (!report) return el('section',{class:'card roc-report-card roc-consumption', 'aria-label':'Distribución del consumo'},
    el('h2',{},'Distribución del consumo'), operationComparison(selected, months),
    el('p',{class:'ops-muted roc-consumption-empty'},'Desglose de horas pendiente de importación ROC.'));
  const cards = report.groups.filter(group=>group.key!=='operation').map(group=>el('section',{class:`roc-hours-group is-${group.key}`},
    el('div',{class:'roc-hours-group-head'},
      el('div', {class:'roc-group-title'}, el('span', {class:'roc-panel-icon'}, icon(group.key==='support'?'team':'gear',20)), el('h3',{},group.label)),
      el('strong',{},detailHours(group.hours))),
    el('progress',{max:100,value:selected.actual>0 ? group.hours/selected.actual*100 : 0,
      'aria-label':`${group.label}: ${detailHours(group.hours)} de ${detailHours(selected.actual)}`}),
    el('ul',{},...group.items.map(item=>{
      const query=new URLSearchParams({mes:selected.month,categoria:item.key});
      return el('li',{},el('a',{href:'/operativa/capacidad-roc/?'+query, 'aria-label':`Ver registros de ${item.label}: ${detailHours(item.hours)}`},
        el('span',{},item.label),el('b',{},detailHours(item.hours)),el('span',{class:'roc-hours-arrow','aria-hidden':'true'},'→')));
    }))));
  return el('section',{class:'card roc-report-card roc-consumption', 'aria-label':'Distribución del consumo'},
    el('div',{class:'roc-consumption-heading'},el('h2',{},'Distribución del consumo'),
      el('span',{class:'roc-consumption-cut'},selected.cut ? `Corte: ${selected.cut.split('-').reverse().join('/')}${selected.partial?' · parcial':''}` : 'Corte pendiente')),
    operationComparison(selected, months),
    el('div',{class:'roc-hours-groups roc-hours-secondary'},...cards),
    el('div',{class:'roc-consumption-total'}, el('span', {class:'roc-panel-icon'}, icon('chart',20)),
      el('div', {class:'roc-total-value'},el('span',{},'Consumo total'),el('strong',{},detailHours(report.total))),
      el('a',{href:'/operativa/capacidad-roc/?'+new URLSearchParams({mes:selected.month})},'Ver detalle de horas', icon('arrow',16))));
}

function renewalsPanel(report) {
  const rows = [...(report.renewals || [])].sort((a,b)=>a.due-b.due);
  return el('section',{class:'roc-priority-renewals roc-overview-panel'},
    el('div',{class:'roc-panel-heading'},el('span',{class:'roc-panel-icon'},icon('target',20)),el('h3',{},'Próximas renovaciones'),el('span',{class:'roc-renewal-count'},fmt(report.summary?.renewal_count ?? rows.length))),
    rows.length ? table(['Proyecto','Fin','Renovación'],rows.map(row=>el('tr',{},
      el('th',{scope:'row'},el('span',{class:'roc-renewal-project'},row.project_id),...(row.client ? [el('small',{class:'roc-renewal-client'},row.client)] : [])),el('td',{},row.finish ? row.finish.split('-').reverse().join('/') : 'Sin fecha'),
      el('td',{},el('span',{class:row.due<0?'roc-renewal-due is-overdue':row.due<=30?'roc-renewal-due is-soon':'roc-renewal-due'},row.due<0 ? `Vencido hace ${Math.abs(row.due)} días` : row.due===0 ? 'Hoy' : `En ${row.due} días`)))), 'Próximas renovaciones ROC')
      : el('p',{class:'ops-muted'},'Sin contratos por renovar en el alcance de EVA 4.'));
}

function support(report) {
  if (!report?.available) return el('p',{class:'ops-muted'},'Procesos, clientes y renovaciones pendientes de EVA 4.');
  const services = new Map();
  for (const process of report.processes || []) {
    const item = services.get(process.service) || {count:0,hours:0,pending:0};
    item.count++;
    if (process.invested_hours != null && Number.isFinite(Number(process.invested_hours))) item.hours += Number(process.invested_hours);
    else item.pending++;
    services.set(process.service,item);
  }
  return el('div',{class:'roc-support-grid roc-service-overview'},
    renewalsPanel(report),
    el('section',{class:'roc-overview-panel roc-overview-support'},
      el('div',{class:'roc-panel-heading'},el('span',{class:'roc-panel-icon is-mint'},icon('chart',20)),el('h3',{},'Consumo de soporte por servicio'),el('span',{class:'roc-renewal-count'},fmt(services.size))),
      table(['Servicio','Procesos','Soporte EVA 4'],
        [...services].map(([name,item])=>el('tr',{},el('th',{scope:'row'},el('span',{class:'roc-service-tag'},name)),el('td',{},fmt(item.count)),el('td',{class:'roc-support-hours'},item.pending===item.count ? 'Pendiente' : hours(item.hours)+(item.pending?'*':'')))), 'Consumo de soporte por servicio')));

}

export function renderRoc(metrics, health, view) {
  metrics.classList.remove('ops-summary-delivery');
  health.classList.add('ops-roc-report');
  const payload = view.filters.client ? null : view.eva?.eva4?.capacity_summary;
  const months = payload?.months || [];
  if (!months.some(row=>row.month===selection)) selection = payload?.month || '';
  const selected = months.find(row=>row.month===selection) || {};
  const report = view.eva?.eva4?.report;
  const select = el('select',{'aria-label':'Mes del resumen ROC'},...months.map(row=>el('option',{value:row.month,text:row.month,selected:row.month===selection})));
  const choose = month => {selection=month;renderRoc(metrics,health,view);};
  select.addEventListener('change',()=>choose(select.value));
  const period = document.getElementById('ops-roc-summary-period');
  if (period) {period.hidden = false; period.replaceChildren(el('label',{class:'roc-summary-period'},'Mes',select));}
  metrics.replaceChildren(
    ...summaryCards(selected, report),
    ...(view.filters.client ? [el('p',{class:'ops-muted'},'El resumen corresponde al equipo completo. Quita el filtro de cuenta para consultarlo.')] : []));
  health.replaceChildren(consumptionPanel(selected,months),
    el('section', {class:'card roc-report-card roc-services-section', 'aria-labelledby':'ops-health-title'},
      el('h2',{id:'ops-health-title'},'Servicios y renovaciones'),support(report)));
}
