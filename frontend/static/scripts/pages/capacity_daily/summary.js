import { formatRole } from '#app/lib/format.js';
import { el } from '#app/lib/dom.js';
import { fmt, selectedPeople, selectedRows } from './model.js?v=20261126-columns';

const projectLabel = row => row.idProyecto.trim().toLocaleLowerCase() === (row.proyecto || '').trim().toLocaleLowerCase()
  ? row.proyecto || row.idProyecto : [row.idProyecto,row.proyecto].filter(Boolean).join(' · ');

export function renderMonthlySummary(data, st, paint) {
  const rows = selectedRows(data,st).filter(r=>r.idProyecto);
  const matchedNames = new Set([...rows.map(r=>r.nombre), ...selectedPeople(data,st).map(p=>p.nombre)]);
  const people = selectedPeople(data, {...st,q:''}).filter(p=>matchedNames.has(p.nombre));
  const capacity = p => (p.capacidadHoras ?? data.diasHabiles*data.jornada)*st.jornada/data.jornada;
  const head = labels=>el('thead',{},el('tr',{},...labels.map(text=>el('th',{scope:'col',text}))));
  const hours = value=>el('td',{text:fmt(value)+' h'});
  const section = el('section',{class:'ci-month-summary'},
    el('p',{class:'ci-muted',text:'Selecciona un recurso para ver sus registros.'}),
    el('div',{class:'ci-matrix',role:'region',tabindex:'0','aria-label':'Resumen mensual por recurso'},
      el('table',{class:'ci-table ci-summary-table'},
        head(['Recurso','Rol · banda','Capacidad','Registradas','Facturables','No facturables','Saldo']),
        el('tbody',{},...people.map(p=>el('tr',{},
          el('th',{scope:'row'},el('button',{type:'button',class:'ci-person-link','data-resource-name':p.nombre,text:p.nombre,onclick:()=>{st.person=p.nombre;st.detailResource='';paint();document.getElementById('ci-summary-heading')?.focus();}})),
          el('td',{text:`${formatRole(p.rol)} · ${p.banda}`}),hours(capacity(p)),hours(p.total),hours(p.facturables),hours(p.noFacturables),hours(capacity(p)-p.total)))))));
  if (!people.length) section.append(el('p',{class:'ci-muted',text:'Sin personas para estos filtros.'}));
  if (st.person) {
    const total=rows.reduce((sum,r)=>sum+r.total,0);
    section.append(el('div',{class:'ci-section-head ci-summary-heading'},
      el('h3',{id:'ci-summary-heading',tabindex:'-1',text:st.person+' · '+data.mes}),
      el('button',{type:'button',class:'ci-btn',text:'Ver desglose diario',onclick:()=>{st.detailResource=st.person;paint();document.getElementById('ci-person-heading')?.focus();}})),
      el('div',{class:'ci-matrix',role:'region',tabindex:'0','aria-label':'Proyectos y actividades del recurso'},
        el('table',{class:'ci-table ci-summary-table'},head(['Proyecto / actividad','Delivery Manager','Concepto','Facturables','No facturables','Total','Distribución']),
          el('tbody',{},...rows.map(r=>el('tr',{},
            el('th',{scope:'row',text:projectLabel(r)}),el('td',{text:r.dm || '—'}),el('td',{text:r.concepto || '—'}),
            hours(r.facturables),hours(r.noFacturables),hours(r.total),
            el('td',{},el('span',{text:total ? fmt(r.total/total*100)+'%' : '0%'}),el('progress',{class:'ci-summary-progress',max:100,value:total ? r.total/total*100 : 0,'aria-label':'Proporción de horas de '+projectLabel(r)}))))),
          el('tfoot',{},el('tr',{},el('th',{scope:'row',colspan:3,text:'Total visible'}),hours(rows.reduce((n,r)=>n+r.facturables,0)),hours(rows.reduce((n,r)=>n+r.noFacturables,0)),hours(total),el('td'))))));
    if (!rows.length) section.append(el('p',{class:'ci-muted',text:'Sin registros para este recurso y los filtros seleccionados.'}));
  }
  return section;
}
