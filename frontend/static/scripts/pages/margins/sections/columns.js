import {el} from '#app/lib/dom.js';
import {marginIcon} from './summary.js';

const STORAGE='management.margins.columns.v1';
export function columnPicker(table, heads) {
  const optional=heads.map((label,index)=>({label,index})).filter(c=>c.index>0 && c.index<heads.length-1);
  let hidden=new Set();
  try {const saved=JSON.parse(localStorage.getItem(STORAGE)||'[]');if(Array.isArray(saved))hidden=new Set(saved.filter(n=>optional.some(c=>c.index===n)));} catch {}
  const checks=[];
  const status=el('span',{class:'column-picker-count'});
  const picker=el('details',{class:'margin-column-picker'},
    el('summary',{'aria-label':'Elegir columnas visibles'},marginIcon('list'),el('span',{},'Columnas'),status,el('span',{'aria-hidden':'true',class:'column-picker-chevron'},'⌄')));
  const panel=el('div',{class:'margin-column-panel'},el('strong',{},'Columnas visibles'),
    el('p',{},'Cuenta y detalle siempre visibles.'));
  function apply() {
    for(const row of table.rows) {
      if(row.closest('table')!==table)continue;
      if(row.cells.length===heads.length) [...row.cells].forEach((cell,index)=>{cell.hidden=hidden.has(index);});
      else if(row.cells.length===1 && row.cells[0].colSpan>1)row.cells[0].colSpan=heads.length-hidden.size;
    }
    table.dataset.visibleColumns=String(heads.length-hidden.size);
    table.classList.toggle('columns-reduced',hidden.size>0);
    status.textContent=String(heads.length-hidden.size);
    for(const [input,index] of checks)input.checked=!hidden.has(index);
    try {localStorage.setItem(STORAGE,JSON.stringify([...hidden]));}catch {}
  }
  for(const column of optional) {
    const input=el('input',{type:'checkbox',checked:!hidden.has(column.index)});
    input.addEventListener('change',()=>{if(input.checked)hidden.delete(column.index);else hidden.add(column.index);apply();});
    checks.push([input,column.index]);
    panel.append(el('label',{},input,el('span',{},column.label)));
  }
  panel.append(el('button',{type:'button',class:'margin-columns-reset',onclick:()=>{hidden.clear();apply();}},'Mostrar todas'));
  picker.append(panel);
  picker.addEventListener('keydown',event=>{if(event.key==='Escape'){picker.open=false;picker.querySelector('summary').focus();event.stopPropagation();}});
  document.addEventListener('click',event=>{if(picker.isConnected && picker.open && !picker.contains(event.target))picker.open=false;});
  apply();
  return picker;
}
