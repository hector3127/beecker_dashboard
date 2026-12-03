import { apiGet } from '#app/data/api-client.js';
import { el } from '#app/lib/dom.js';
import { formatNumber, formatRole } from '#app/lib/format.js';

let current;
export function bindResourceRecords() {
  const months = JSON.parse(document.getElementById('resource-record-months')?.textContent || '[]');
  document.querySelector('#resource-history')?.addEventListener('click', event => {
    const trigger = event.target.closest('.resource-records-link');
    if (!trigger) return;
    openRecords(trigger, months);
  });
}

function openRecords(trigger, months) {
  current?.close();
  let rows = [], matrix = [], days = [], page = 0, controller, sequence = 0;
  const person = trigger.dataset.person;
  const heading = el('h2', {id:'resource-record-title', text:person});
  const month = el('select', {'aria-label':'Mes de registros'}, ...months.map(key => el('option',{value:key,text:key})));
  month.value = trigger.dataset.month;
  if (!month.value) month.value = months.at(-1) || '';
  const search = el('input', {type:'search', placeholder:'Buscar proyecto, tarea o descripción', 'aria-label':'Buscar en los registros'});
  const status = el('p', {role:'status', 'aria-live':'polite'});
  const body = el('tbody');
  const head = el('thead');
  const view = el('select', {'aria-label':'Vista del desglose'}, el('option',{value:'matrix',text:'Por proyecto y día'}),el('option',{value:'records',text:'Registros originales'}));
  const total = el('strong');
  const previous = el('button', {type:'button',text:'Anterior',onclick:()=>{page--; render();}});
  const next = el('button', {type:'button',text:'Siguiente',onclick:()=>{page++; render();}});
  const pageLabel = el('span');
  const close = () => dialog.close();
  const dialog = el('dialog', {class:'resource-record-dialog', 'aria-labelledby':'resource-record-title'},
    el('header',{},el('div',{},heading,el('p',{text:'Horas facturables y no facturables registradas en Clockify · sin Comida'})),el('button',{type:'button',text:'×','aria-label':'Cerrar detalle',onclick:close})),
    el('div',{class:'resource-record-tools'},el('label',{},'Mes',month),el('label',{},'Vista',view),el('label',{},'Buscar en los registros',search)),
    status,
    el('div',{class:'resource-record-scroll',tabindex:'0','aria-label':'Desglose completo de horas'},el('table',{class:'resource-detail-matrix'},
      head,body)),
    el('footer',{},total,el('div',{},previous,pageLabel,next),el('button',{type:'button',text:'Cerrar',onclick:close})));
  current = dialog;
  dialog.addEventListener('close',()=>{sequence++; controller?.abort(); dialog.remove(); if(current===dialog) current=null; if(trigger.isConnected) trigger.focus();},{once:true});
  search.addEventListener('input',()=>{page=0;render();});
  month.addEventListener('change',load);
  view.addEventListener('change',()=>{page=0;render();});
  document.body.append(dialog);
  dialog.showModal();
  load();

  function render() {
    const query = search.value.trim().toLocaleLowerCase();
    const isMatrix = view.value === 'matrix';
    const source = isMatrix ? matrix : rows;
    const filtered = source.filter(row=>[...Object.values(row).filter(value=>typeof value!=='object'),...(row.tags || [])].join(' ').toLocaleLowerCase().includes(query));
    const columns = isMatrix
      ? ['Recurso','Rol','Banda','ID Proyecto','Facturable','Total mes',...days.map(day=>day.slice(8)+'/'+day.slice(5,7))]
      : ['Fecha','Proyecto','Tarea','Descripción','Etiquetas','Facturable','Horas'];
    head.replaceChildren(el('tr',{},...columns.map(text=>el('th',{scope:'col',text}))));
    const count = Math.max(1,Math.ceil(filtered.length/50));
    page = Math.max(0,Math.min(page,count-1));
    body.replaceChildren(...filtered.slice(page*50,page*50+50).map(row=>{
      const values = isMatrix
        ? [row.nombre,formatRole(row.rol),row.banda,row.idProyecto,row.facturable,formatNumber(row.total,2)+' h',...days.map(day=>row.daily[day] ? formatNumber(row.daily[day],2)+' h' : '')]
        : [row.date,row.project,row.task || '—',row.description || '—',(row.tags || []).join(', ') || '—',row.billable ? 'Facturable' : 'No facturable',formatNumber(row.hours,2)+' h'];
      return el('tr',{},...values.map(text=>el('td',{text:text || '—'})));
    }));
    const sum = filtered.reduce((value,row)=>value+(isMatrix ? row.total : row.hours),0);
    const billable = filtered.reduce((value,row)=>value+((isMatrix ? row.facturable==='Facturable' : row.billable) ? (isMatrix ? row.total : row.hours) : 0),0);
    total.textContent = `Total${query ? ' filtrado' : ' del mes'}: ${formatNumber(sum,2)} h · Facturables: ${formatNumber(billable,2)} h · No facturables: ${formatNumber(sum-billable,2)} h`;
    pageLabel.textContent = `${page+1} / ${count}`;
    previous.disabled = page===0;
    next.disabled = page===count-1;
    status.textContent = `${filtered.length} ${isMatrix ? 'filas' : 'registros'}${query ? ` de ${source.length}` : ''}`;
  }
  async function load() {
    controller?.abort(); controller=new AbortController();
    const ticket=++sequence;
    rows=[];matrix=[];days=[];page=0;body.replaceChildren();total.textContent='';
    previous.disabled=next.disabled=true;
    status.textContent='Cargando registros…';
    try {
      const {data}=await apiGet('screens/facturabilidad/recurso/registros/',{mes:month.value,persona:person,completo:'1'},{signal:controller.signal});
      if(ticket!==sequence) return;
      if(!data.available) {status.textContent='No hay una sincronización disponible para este mes.';return;}
      rows=data.rows;matrix=data.matrix || [];days=data.days || [];render();
    } catch(error) {
      if(ticket===sequence && error.name!=='AbortError') status.textContent='No se pudieron cargar los registros. Cambia el mes para volver a consultar.';
    }
  }
}
