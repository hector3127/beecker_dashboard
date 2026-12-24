import {apiGet} from '#app/data/api-client.js';
import {el,svg} from '#app/lib/dom.js';
import {formatMoney,formatNumber} from '#app/lib/format.js';
import {info} from './info.js';
import {annualFinancialSummary,periodLabel,availableTotal,wholeMoney} from './history_model.js';

const IDS=['revenue','cost','gross_profit','margin','collections'];
const put=(id,text)=>{const node=document.getElementById(id);if(node)node.textContent=text;};
function card(title,key,path,explanation) {
  const help=info(title,explanation);
  const note=help.querySelector('p');
  note.id=`account-finance-${key}-note`;
  return el('article',{class:'financial-card account-finance-metric','data-finance':key,'data-tone':'neutral'},
    el('header',{},el('span',{class:'financial-icon','aria-hidden':'true'},svg('svg',{viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round'},svg('path',{d:path}))),
      el('b',{},title),help),
    el('strong',{id:`account-finance-${key}`},'—'));
}
export function renderFinance(costsUrl, data, onInvestmentChange) {
  const known=data.nps!=null;
  const hours=card('Horas vs plan','consumption','M5 20V10M12 20V4M19 20v-7','Suma del consumo conocido ÷ suma de horas presupuestadas de los proyectos.');
  hours.classList.add('consumption-kpi');
  hours.querySelector('strong').id='account-total-consumption';
  hours.append(el('progress',{id:'account-consumption-bar',max:100,value:0,'aria-label':'Consumo del presupuesto de horas'}),el('span',{class:'sr-only',id:'account-total-variance'}));
  const nps=card('Satisfacción','nps','M9 12l2 2 4-4M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0',`Satisfacción reportada en ${data.nps_sample || 0} proyectos con NPS. Sin dato no significa satisfacción cero.`);
  nps.querySelector('strong').textContent=known?`${formatNumber(Number(data.nps),0)} NPS`:'Sin medición';
  nps.dataset.tone=known?'neutral':'unknown';
  const margin=card('Margen','margin','M6 18 18 6M8 6a2 2 0 1 0-4 0 2 2 0 0 0 4 0M20 18a2 2 0 1 0-4 0 2 2 0 0 0 4 0','Gross Profit ÷ revenue × 100, comparado con el margen vendido de DataRevenue.');
  margin.append(el('small',{id:'account-finance-margin-sold',class:'account-finance-sold'}));
  return el('section',{class:'financial-preview account-health','aria-label':'Salud de la cuenta'},
    el('header',{class:'account-section-heading'},el('h2',{},'Salud de la cuenta'),el('span',{class:'account-unit',id:'account-finance-scope'},'USD'),
      el('label',{class:'account-history-toggle'},el('input',{id:'account-include-zero',type:'checkbox',checked:true,disabled:true,role:'switch','aria-label':'Incluir inversión .000',onchange:event=>onInvestmentChange(event.target.checked)}),el('span',{},'Incluir horas 00')),
      el('a',{href:costsUrl,class:'financial-more'},'Ver detalle financiero')),
    el('div',{class:'financial-cards'},
      card('Revenue','revenue','M5 19v-5M10 19V9M15 19V5M20 19V2','Ingresos del periodo de servicio, incluidos los confirmados, facturados y cobrados.'),
      card('Gross Profit','gross_profit','M4 19h16M7 15l4-5 4 2 5-7M17 5h3v3','Revenue menos payroll y horas 00. Sin costo del DM.'),
      margin,
      card('Cobranza','collections','M3 6h18v14H3zM3 10h18M7 15h4','Cobrado ÷ facturado × 100, incluido factoraje. Los ingresos Confirmed no se suman al denominador de cobranza.'),
      hours,nps));
}
export function applyHistoryFinance(data) {
  const account=annualFinancialSummary(data.months);
  const star=account.partial?'*':'';
  const label=periodLabel(data);
  put('account-finance-revenue',account.revenue==null?'Pendiente':wholeMoney(account.revenue)+star);
  put('account-finance-cost',account.cost==null?'Pendiente':formatMoney(account.cost)+star);
  put('account-finance-gross_profit',account.gross_profit==null?'Pendiente':wholeMoney(account.gross_profit)+star);
  put('account-finance-margin',account.margin==null?'Pendiente':`${formatNumber(account.margin,0)}%${star}`);
  for(const key of ['revenue','cost','gross_profit','margin']) {
    put(`account-finance-${key}-note`,`${key==='revenue'?'Suma del revenue mensual de DataRevenue':key==='cost'?'Operations de proyectos normales más inversión .000 aplicada':key==='gross_profit'?'Gross Profit: suma del revenue menos suma del costo de ejecución e inversión .000 aplicada':'Gross Margin: (suma del revenue − suma del costo) ÷ suma del revenue × 100'}. Periodo ${label}, sin costo del DM. Inversión .000 ${data.include_zero?'incluida':'excluida'}. Misma fuente y corte que la gráfica.${account.partial?' Datos parciales; consulta los pendientes del desglose mensual.':''}`);
  }
  const tile=document.getElementById('account-finance-margin')?.closest('article');
  if(tile)tile.dataset.tone=account.margin!=null&&account.margin<0?'bad':account.partial?'warning':'neutral';
  const profitTile=document.getElementById('account-finance-gross_profit')?.closest('article');
  if(profitTile)profitTile.dataset.tone=account.gross_profit!=null&&account.gross_profit<0?'bad':account.partial?'warning':'neutral';
  put('account-finance-scope',`USD · ${label} · Sin costo del DM`);
  put('account-finance-margin-sold',data.sold_margin==null?'Sin margen vendido':`Vendido ${formatNumber(data.sold_margin,0)}%${account.margin==null?'':` · ${formatNumber(account.margin-data.sold_margin,0)} pts`}`);
  const control=document.getElementById('account-include-zero');
  if(control){control.checked=data.include_zero;control.disabled=false;}
  const money=(value,partial=false)=>value==null?'Pendiente':formatMoney(value)+(partial?'*':'');
  const impact=document.getElementById('account-zero-impact');
  if(impact)impact.replaceChildren(
    el('span',{},'Operations: ',el('b',{},money(availableTotal(data.months,'payroll'),data.months.some(row=>row.payroll_partial)))),
    el('span',{},'.000 disponible: ',el('b',{},money(availableTotal(data.months,'zero_cost'),data.months.some(row=>row.zero_partial)))),
    el('span',{},'.000 aplicada: ',el('b',{},money(availableTotal(data.months,'zero_applied'),data.include_zero&&data.months.some(row=>row.zero_partial)))));
}
export function unavailableHistoryFinance() {
  for(const key of ['revenue','cost','gross_profit','margin'])put(`account-finance-${key}`,'No disponible');
}
export async function loadFinance(params, {history=false} = {}) {
  try {
    const {data}=await apiGet('screens/cuenta/finanzas/',params);
    const account=data.account;
    if(!account){for(const key of history?['collections']:IDS){put(`account-finance-${key}`,'Sin datos');put(`account-finance-${key}-note`,'Sin registros financieros para esta cuenta y periodo.');}return;}
    if(!history){
    put('account-finance-revenue',formatMoney(account.revenue));
    put('account-finance-revenue-note',`Ingresos del periodo de servicio. ${account.projects} proyectos en la fuente financiera.`);
    put('account-finance-cost',`${formatMoney(account.cost)}${account.pending?'*':''}`);
    const profit=annualFinancialSummary([{revenue:account.revenue,cost:account.cost,partial:account.pending}]).gross_profit;
    put('account-finance-gross_profit',profit==null?'Pendiente':formatMoney(profit)+(account.pending?'*':''));
    put('account-finance-cost-note',`Costo de las horas del periodo por tarifa de cada persona y mes.${account.pending?' Provisional: faltan costos por completar.':''}`);
    const showMargin=value=>value==null?'Sin dato':`${formatNumber(value,0)}%${account.pending?'*':''}`;
    const margin=document.getElementById('account-finance-margin');
    margin.textContent=showMargin(account.margin);
    const tile=margin.closest('article');
    tile.dataset.tone=account.margin<0?'bad':account.pending?'warning':'neutral';
    put('account-finance-margin-note',`(Revenue − costo) ÷ revenue × 100.${account.pending?' Provisional: hay costos por completar.':''} Inversión .000: ${formatMoney(account.investment_cost)} USD. Margen sin inversión: ${showMargin(account.margin_without_investment)}.`);
    if(account.investment_cost!=null){
      tile.querySelector('.investment-comparison')?.remove();
      const control=el('input',{type:'checkbox',checked:true,'aria-label':'Incluir inversión IDs .000'});
      control.addEventListener('change',()=>{
        const value=control.checked?account.margin:account.margin_without_investment;
        margin.textContent=showMargin(value);
        tile.dataset.tone=value<0?'bad':account.pending?'warning':'neutral';
      });
      tile.append(el('label',{class:'investment-comparison'},control,'Incluir inversión .000'));
    }
    }
    put('account-finance-collections',account.collections_percent==null?'Sin dato':`${formatNumber(account.collections_percent,0)}%`);
    put('account-finance-collections-note',`Cobrado: ${formatMoney(account.collected)} USD. Facturado: ${formatMoney(account.invoiced)} USD. Cobrado ÷ facturado × 100.`);
  }catch(_){
    for(const key of history?['collections']:IDS){put(`account-finance-${key}`,'No disponible');put(`account-finance-${key}-note`,'No se pudo cargar la información financiera. Vuelve a consultar el periodo.');}
  }
}
