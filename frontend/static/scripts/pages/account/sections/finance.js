import {apiGet} from '#app/data/api-client.js';
import {el,svg} from '#app/lib/dom.js';
import {formatMoney,formatNumber} from '#app/lib/format.js';
import {info} from './info.js';

const IDS=['revenue','cost','margin','collections'];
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
export function renderFinance(costsUrl) {
  return el('section',{class:'financial-preview','aria-label':'Finanzas de la cuenta'},
    el('header',{class:'account-section-heading'},el('h2',{},'Finanzas'),el('span',{class:'account-unit'},'USD'),
      el('a',{href:costsUrl,class:'financial-more'},'Ver detalle financiero')),
    el('div',{class:'financial-cards'},
      card('Revenue','revenue','M5 19v-5M10 19V9M15 19V5M20 19V2','Ingresos del periodo de servicio, incluidos los confirmados, facturados y cobrados.'),
      card('Costo','cost','M4 6c0 4 16 4 16 0S4 2 4 6Zm0 0v12c0 4 16 4 16 0V6M4 12c0 4 16 4 16 0','Horas registradas por tarifa correspondiente al mes. Los costos incompletos permanecen provisionales.'),
      card('Margen bruto','margin','M6 18 18 6M8 6a2 2 0 1 0-4 0 2 2 0 0 0 4 0M20 18a2 2 0 1 0-4 0 2 2 0 0 0 4 0','(Revenue − costo) ÷ revenue × 100. Un asterisco indica que faltan costos.'),
      card('Cobranza','collections','M3 6h18v14H3zM3 10h18M7 15h4','Cobrado ÷ facturado × 100, incluido factoraje. Los ingresos Confirmed no se suman al denominador de cobranza.')));
}
export async function loadFinance(params) {
  try {
    const {data}=await apiGet('screens/cuenta/finanzas/',params);
    const account=data.account;
    if(!account){for(const key of IDS){put(`account-finance-${key}`,'Sin datos');put(`account-finance-${key}-note`,'Sin registros financieros para esta cuenta y periodo.');}return;}
    put('account-finance-revenue',formatMoney(account.revenue));
    put('account-finance-revenue-note',`Ingresos del periodo de servicio. ${account.projects} proyectos en la fuente financiera.`);
    put('account-finance-cost',`${formatMoney(account.cost)}${account.pending?'*':''}`);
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
    put('account-finance-collections',account.collections_percent==null?'Sin dato':`${formatNumber(account.collections_percent,0)}%`);
    put('account-finance-collections-note',`Cobrado: ${formatMoney(account.collected)} USD. Facturado: ${formatMoney(account.invoiced)} USD. Cobrado ÷ facturado × 100.`);
  }catch(_){
    for(const key of IDS){put(`account-finance-${key}`,'No disponible');put(`account-finance-${key}-note`,'No se pudo cargar la información financiera. Vuelve a consultar el periodo.');}
  }
}
