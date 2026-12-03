import { bindExclusiveRoc } from '#app/ui/role-picker.js';
import { bindResourceRecords } from './records.js?v=20261127-consistency';
bindExclusiveRoc();
bindResourceRecords();
const population = document.getElementById('resource-population');
population?.addEventListener('change', () => population.form?.requestSubmit());
const viewSwitch = document.getElementById('resource-view-switch');
viewSwitch?.addEventListener('change', () => {
  location.assign(viewSwitch.checked ? viewSwitch.dataset.hoursUrl : viewSwitch.dataset.percentUrl);
});
// @ts-check
import { mountTableColumns } from '../eva/table_columns.js';
import { bindPeriodPicker } from '#app/ui/period-picker.js';

document.querySelectorAll('details.pf').forEach(picker => {
  bindPeriodPicker(/** @type {HTMLDetailsElement} */ (picker));
});

const table = document.querySelector('#resource-history');
if (table) {
  const rows = [...table.querySelectorAll('tbody tr[data-resource-row]')];
  const types = Object.fromEntries(
    [...table.tHead.rows[1].cells].slice(2).map((_, i) => [i + 2, 'number'])
  );
  const inactive = row => Boolean(row.querySelector('.resource-inactive'));
  const conditions = {0: [
    {value:'resource-all', label:'Incluir dados de baja (todos)',
      matches:() => true},
    {value:'resource-active', label:'Excluir dados de baja',
      matches:row => !inactive(row)},
    {value:'resource-inactive', label:'Solo dados de baja', matches:inactive},
  ]};
  const updateTotals = () => {
    table.querySelectorAll('[data-hours-total]').forEach((cell,index) => {
      const values = rows.filter(row=>!row.hidden).map(row=>Number(row.cells[index+2]?.textContent.replace(/[,\s*]/g,''))).filter(Number.isFinite);
      cell.textContent = values.length ? values.reduce((a,b)=>a+b,0).toLocaleString('en-US',{minimumFractionDigits:0,maximumFractionDigits:0}) : '—';
    });
  };
  mountTableColumns({table, rows, types, conditions, onChange:updateTotals,
    standalone:true, groupLabels:false});
  updateTotals();
}
