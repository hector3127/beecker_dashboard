import {el} from '#app/lib/dom.js';
import {formatNumber} from '#app/lib/format.js';
import {serviceHours} from '#app/lib/account-summary.js';

export const hours=value=>`${formatNumber(Number(value || 0),0)} h`;
export function updateConsumption(projects) {
  const burn=projects.reduce((n,p)=>n+Number(p.burn || 0),0);
  const budget=projects.reduce((n,p)=>n+Number(p.budget || 0),0);
  const ratio=budget>0?burn/budget*100:null;
  const pending=projects.some(p=>p.clockify_pending || p.burn==null);
  const total=document.getElementById('account-total-consumption');
  total.textContent=ratio==null?'—':`${Math.round(ratio)}%${pending?'*':''}`;
  const tile=total.closest('article');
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
