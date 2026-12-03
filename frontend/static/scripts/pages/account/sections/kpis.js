import {el,svg} from '#app/lib/dom.js';
import {formatNumber} from '#app/lib/format.js';
import {serviceHours} from '#app/lib/account-summary.js';
import {info} from './info.js';

export const hours=value=>`${formatNumber(Number(value || 0),0)} h`;
const shapes={
  satisfaction:['M9 12l2 2 4-4','M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0'],
  projects:['M4 6h6l2 2h8v12H4z'],
  roc:['M12 8v4l3 2','M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0'],
  hours:['M5 20V10M12 20V4M19 20v-7'],
};
function card(kind,label,value,explanation,body=[],tone='neutral') {
  return el('article',{class:'account-card account-metric','data-tone':tone},
    el('header',{},el('span',{class:'account-metric-icon','aria-hidden':'true'},
      svg('svg',{viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round'},
        ...shapes[kind].map(d=>svg('path',{d})))),el('b',{},label),info(label,explanation)),
    el('strong',{},value),...body);
}
export function renderKpis(data,summary,projects,actions) {
  const known=data.nps!=null;
  const consumption=card('hours','Consumo de horas','—','Suma del consumo conocido ÷ suma de horas presupuestadas de los proyectos. Es consumo de esfuerzo, no avance de entregables. Información operativa acumulada.',[
    el('progress',{id:'account-consumption-bar',max:100,value:0,'aria-label':'Consumo del presupuesto de horas'}),
    el('span',{class:'sr-only',id:'account-total-variance'}),
  ]);
  consumption.classList.add('consumption-kpi');
  consumption.querySelector('strong').id='account-total-consumption';
  return el('section',{class:'account-kpis','aria-label':'Panorama operativo de la cuenta'},
    card('projects','Proyectos',String(summary.total),'Proyectos de la cuenta disponibles en el histórico y MPB. El periodo financiero no cambia este inventario acumulado.'),
    consumption,
    card('satisfaction','Satisfacción',known?`${formatNumber(Number(data.nps),0)} NPS`:'Sin medición',
      `Satisfacción reportada en ${data.nps_sample || 0} proyectos con NPS. Sin dato no significa satisfacción cero.`,[],known?'neutral':'unknown'),
    card('roc','Procesos en ROC',String(data.roc_active),'Procesos activos registrados para esta cuenta.',[
      el('button',{type:'button',class:'account-metric-link',id:'roc-more',onclick:actions.roc},'Ver procesos'),
    ]));
}
export function updateConsumption(projects) {
  const burn=projects.reduce((n,p)=>n+Number(p.burn || 0),0);
  const budget=projects.reduce((n,p)=>n+Number(p.budget || 0),0);
  const ratio=budget>0?burn/budget*100:null;
  const pending=projects.some(p=>p.clockify_pending || p.burn==null);
  const total=document.getElementById('account-total-consumption');
  total.textContent=ratio==null?'—':`${Math.round(ratio)}%${pending?'*':''}`;
  const tile=total.closest('.account-metric');
  tile.dataset.tone=ratio==null?'unknown':ratio>100?'bad':pending?'neutral':'good';
  tile.querySelector('header b').textContent=ratio>100?'Horas excedidas':'Consumo de horas';
  document.getElementById('account-consumption-bar').value=Math.min(100,Math.max(0,ratio || 0));
  const note=`${hours(burn)} consumidas de ${hours(budget)} presupuestadas${pending?'. Parcial: hay consumos por completar.':''}`;
  document.getElementById('account-total-variance').textContent=note;
  total.setAttribute('aria-label',`${total.textContent}. ${note}`);
  tile.querySelector('.account-info-tip p').textContent=`${note}. Consumo ÷ presupuesto de horas × 100. No mide entregables completados. Acumulado operativo de los proyectos.`;
  const container=document.querySelector('.account-service-chart');
  const groups=serviceHours(projects);
  container.replaceChildren(...[...groups.entries()].map(([name,g])=>{
    const percent=g.budget?g.burn/g.budget*100:null;
    return el('div',{class:'account-service-row','data-tone':percent>100?'bad':'neutral'},
      el('b',{class:'service-name'},name),
      el('strong',{class:'service-consumption'},percent==null?'Sin plan':`${Math.round(percent)}%`),
      el('div',{class:'service-hours-pair'},el('span',{},el('small',{},'Consumidas'),el('b',{},hours(g.burn))),el('span',{},el('small',{},'Plan'),el('b',{},g.budget?hours(g.budget):'—'))),
      el('progress',{max:Math.max(g.budget,g.burn,1),value:g.burn,'aria-label':`${name}: ${hours(g.burn)} consumidas de ${hours(g.budget)}`}));
  }));
}
