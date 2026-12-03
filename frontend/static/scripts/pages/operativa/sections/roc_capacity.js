import { el } from '#app/lib/dom.js';

const months=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'];
const fmt = n => n == null ? 'Pendiente' : Number(n).toLocaleString('es-MX',{maximumFractionDigits:0});
export function capacityReference(reference) {
  if (!reference) return el('p',{class:'ops-muted'},'Budget y asignación por servicio pendientes de fuente validada.');
  const content=el('div');
  const selector=el('select',{'aria-label':'Periodo de referencia ROC'},
    el('option',{value:'10'},'Enero–octubre · meses completos'),
    ...months.map((m,i)=>el('option',{value:`month:${i}`},`${m} ${reference.year}${i===10?' · parcial':i===11?' · planeación':''}`)));
  const render=()=>{
    const individual=selector.value.startsWith('month:');
    const index=individual?Number(selector.value.split(':')[1]):0;
    const indices=individual?[index]:Array.from({length:10},(_,i)=>i);
    const sum=values=>indices.reduce((s,i)=>s+values[i],0);
    const table=el('table',{class:'ops-renewals-table'},
      el('thead',{},el('tr',{},...['Servicio','Budget (h)','Asignadas (h)','Reales (h)','Budget − real (h)','Diferencia (%)'].map(t=>el('th',{},t)))),
      el('tbody',{},...Object.entries(reference.services).map(([name,s])=>{
        const budget=sum(s.budget),real=index===11?null:sum(s.actual),diff=real===null?null:budget-real;
        return el('tr',{},...[name,fmt(budget),fmt(sum(s.allocated)),fmt(real),fmt(diff),diff===null||!budget?'—':fmt(diff/budget*100)+'%'].map(t=>el('td',{},t)));
      })));
    const classified=Object.values(reference.services).reduce((s,row)=>s+sum(row.actual),0);
    const gap=index===11?null:sum(reference.team_actual)-classified;
    content.replaceChildren(el('div',{class:'ops-renewals-scroll'},table),
      el('p',{class:'ops-muted'},`Horas por conciliar: ${fmt(gap)} h. Total registrado del equipo menos horas clasificadas por servicio.`),
      el('p',{class:'ops-muted'},'Asignación por persona y capacidad física histórica: pendientes de validar altas, bajas y reparto. Una diferencia favorable no confirma eficiencia.'),
      el('h3',{},'Tendencia mensual · Budget / horas reales'),
      el('div',{class:'roc-trend-cards'},...Object.entries(reference.services).map(([name,s])=>el('article',{class:'roc-trend-card'},el('h4',{},name),
        el('div',{class:'roc-trend-legend'},'Budget / Reales'),
        ...months.slice(0,11).map((m,i)=>el('div',{class:'roc-trend-row'},el('span',{},m),el('div',{class:'roc-trend-bars'},
          el('progress',{max:Math.max(...s.budget,...s.actual,1),value:s.budget[i],'aria-label':`${name} ${m} Budget: ${fmt(s.budget[i])} horas`}),
          el('progress',{class:'roc-real-bar',max:Math.max(...s.budget,...s.actual,1),value:s.actual[i],'aria-label':`${name} ${m} reales: ${fmt(s.actual[i])} horas`})),el('span',{},`${fmt(s.budget[i])} / ${fmt(s.actual[i])}`)))))),
      el('details',{class:'roc-trend-detail'},el('summary',{},'Ver tabla mensual completa'),
      el('div',{class:'ops-renewals-scroll'},el('table',{class:'ops-renewals-table'},
        el('thead',{},el('tr',{},el('th',{},'Mes'),...Object.keys(reference.services).map(n=>el('th',{},n)))),
        el('tbody',{},...months.map((m,i)=>el('tr',{},el('td',{},m+(i===10?' · parcial':i===11?' · planeación':'')),...Object.values(reference.services).map(s=>el('td',{},`${fmt(s.budget[i])} / ${i===11?'—':fmt(s.actual[i])} h`)))))))));
  };
  selector.addEventListener('change',render);render();
  return el('section',{class:'ops-roc-capacity'},el('h3',{},'Capacidad y consumo por servicio'),el('p',{class:'ops-muted'},reference.source+' · '+reference.year),selector,content);
}
