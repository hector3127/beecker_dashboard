import {serviceModels,stateSlices} from '#app/lib/account-summary.js';
import {el,svg} from '#app/lib/dom.js';
import {formatNumber} from '#app/lib/format.js';
import {info} from './info.js';

const card=(title,body,heading=[])=>el('section',{class:'account-card account-chart-card'},
  el('header',{},el('h2',{},title),...heading),...body);
const more=(id,onclick)=>el('button',{type:'button',class:'account-more',id,onclick},'Ver detalle');
function models(projects) {
  const groups=serviceModels(projects);
  const total=projects.length;
  return card('Proyectos por servicio',groups.length?[
    el('div',{class:'service-distribution'},...groups.map(group=>el('div',{class:'model-row service-tile'},
      el('span',{class:'service-tile-name'},group.name),
      el('b',{},String(group.count)),
      el('progress',{max:total,value:group.count,'aria-label':`${group.name}: ${group.count} de ${total} proyectos`}),
      el('span',{class:'service-share'},`${Math.round(group.count/total*100)}%`))))
  ]:[el('p',{class:'account-empty-inline'},'Sin proyectos registrados.')]);
}
function consumption(onMore) {
  return card('Horas por servicio',[el('div',{class:'account-service-chart'})],[
    info('Horas por servicio','Horas consumidas y presupuestadas acumuladas por servicio. Un porcentaje mayor a 100% indica exceso de horas. Sin presupuesto no se calcula porcentaje.'),
    more('budget-more',onMore),
  ]);
}
function states(projects) {
  const slices=stateSlices(projects).map(s=>({...s,color:/^(completado|completed)$/i.test(s.name)?'#38a782':/^(suspendido|suspended|pausado)$/i.test(s.name)?'#dba345':/^(activo|active)$/i.test(s.name)?'#8262d1':/^(en desarrollo|development)$/i.test(s.name)?'#b29add':'#c8c0d5'}));
  const ring=svg('svg',{viewBox:'0 0 120 120',role:'img','aria-label':`${projects.length} proyectos por estado`},
    svg('g',{transform:'rotate(-90 60 60)',fill:'none','stroke-width':12},
      ...slices.map(s=>svg('circle',{cx:60,cy:60,r:43,pathLength:100,stroke:s.color,'stroke-dasharray':`${s.dash} 100`,'stroke-dashoffset':s.offset}))),
    svg('text',{x:60,y:64,'text-anchor':'middle',class:'account-ring-total'},String(projects.length)),svg('text',{x:60,y:79,'text-anchor':'middle',class:'account-ring-label'},'proyectos'));
  return card('Estado de los proyectos',[el('div',{class:'state-chart'},ring,el('div',{},...slices.map(s=>el('p',{},
    svg('svg',{viewBox:'0 0 10 10','aria-hidden':'true',class:'account-state-dot'},svg('circle',{cx:5,cy:5,r:4,fill:s.color})),
    el('span',{},s.name),el('b',{},String(s.count)),el('small',{class:'state-share'},`${s.percent}%`)))))]);
}
function satisfaction(projects,onMore) {
  const known=projects.filter(p=>p.nps!=null);
  if(!known.length)return el('div',{class:'account-empty-inline'},'Satisfacción: sin NPS registrado.',info('NPS','No hay mediciones registradas. No se calcula una tendencia a partir de proyectos sin fechas de evaluación.'));
  return card('Satisfacción por proyecto',known.slice(0,4).map(p=>el('div',{class:'account-nps-item'},el('span',{},p.name || p.id),el('strong',{},`${formatNumber(Number(p.nps),0)} NPS`))),[more('nps-more',onMore)]);
}
export function renderAlerts() {
  return el('section',{class:'account-attention','aria-label':'Alertas de la cuenta'},
    el('header',{},el('h2',{},'Requiere atención'),el('span',{id:'account-alert-count'})),
    el('div',{id:'account-live-alerts','aria-live':'polite',tabindex:0,'aria-label':'Proyectos que requieren atención'}));
}
export function updateAlerts(projects) {
  const root=document.getElementById('account-live-alerts');
  const over=p=>p.burn!=null && p.budget!=null && Number(p.burn)>Number(p.budget);
  const alerts=projects.filter(p=>over(p)||p.late).sort((a,b)=>Number(over(b))-Number(over(a)));
  const pending=projects.some(p=>p.clockify_pending || p.clockify_error);
  document.getElementById('account-alert-count').textContent=String(alerts.length);
  root.closest('section').dataset.tone=alerts.length?'warning':pending?'unknown':'good';
  if(!alerts.length){root.replaceChildren(el('p',{class:'account-empty-inline'},pending?'Consumos pendientes de revisar.':'Sin alertas en los datos disponibles.'));return;}
  const projectUrl=document.getElementById('account').dataset.projectUrl;
  root.replaceChildren(...alerts.map(p=>{
    const url=new URL(projectUrl.replace('project-placeholder',encodeURIComponent(p.id)),location.href);
    url.searchParams.set('volver',location.pathname+location.search);
    const reason=over(p)&&p.late?'Horas excedidas · Fecha vencida':over(p)?'Horas excedidas':'Fecha vencida';
    return el('a',{class:'account-alert','data-tone':over(p)?'bad':'warning',href:url.pathname+url.search},
      svg('svg',{viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.8,'aria-hidden':'true'},svg('path',{d:'M12 3 2 21h20L12 3ZM12 9v5M12 17v1'})),
      el('span',{},el('b',{},p.name || p.id),el('span',{class:'account-alert-id'},p.id)),
      el('strong',{},reason));
  }));
}
export function renderGrid(projects,actions,opportunities) {
  return el('div',{class:'account-analysis'},
    el('div',{class:'account-grid'},consumption(actions.budget),models(projects),states(projects)),
    el('div',{class:'account-secondary'},satisfaction(projects,actions.nps),opportunities));
}
