import {apiGet} from '#app/data/api-client.js';
import {el, svg} from '#app/lib/dom.js';
import {showLoading, showError} from '#app/ui/states.js';
import {METRICS, periodLabel, monthLabel, investmentScope, metricValue, cumulativeProfit, availableTotal, annualFinancialSummary, niceTicks, wholeMoney, costBreakdown} from './history_model.js';
import {info} from './info.js';

const whole = wholeMoney;
const money = value => value == null ? 'Pendiente' : whole(value);
const number = (value, key, row) => key === 'revenue' && value == null ? '—' : key === 'margin' || key.endsWith('_pct') ? (value == null && !(row.revenue > 0) ? 's/r' : `${Math.round(value)}%`) : money(value);

function chart(months, tooltip, kind, onOpen = () => {}) {
  const long=months.length>12, width = long?months.length*80+120:1000, height=380, top = 28, bottom = 330, left = 76;
  const names={costs:'Revenue vs costo por mes',cumulative:'Gross Profit acumulado'};
  const values=months.flatMap(row=>kind==='cumulative'?[row.cumulative]:[row.revenue,row.cost]).filter(value=>value!=null);
  const ticks=niceTicks(Math.min(0,...values),Math.max(0,...values));
  const min=ticks[0],max=ticks.at(-1);
  const monetaryY = value => bottom - (value-min)/(max-min)*(bottom-top);
  const graph = svg('svg', {viewBox: `0 0 ${width} ${height}`,class:long?'account-history-long-chart':undefined, role:'img', 'aria-label':`${names[kind]} del periodo seleccionado. Los importes exactos están en el desglose mensual.`});
  const gradient=(id,from,to,opacity=[1,1])=>svg('linearGradient',{id,x1:0,y1:0,x2:0,y2:1},
    svg('stop',{offset:'0%','stop-color':from,'stop-opacity':opacity[0]}),svg('stop',{offset:'100%','stop-color':to,'stop-opacity':opacity[1]}));
  graph.append(svg('defs',{},gradient('ah-revenue','#9b6bff','#6d28d9'),gradient('ah-cost','#ffc98a','#f08a24'),gradient('ah-area','#e8529d','#e8529d',[.28,.02])));
  const multiYear=new Set(months.map(row=>row.month.slice(0,4))).size>1;
  const right=width-24;
  const slot=(right-left)/Math.max(1,months.length),barWidth=Math.min(26,slot/3.4);
  for (const value of ticks) {
    const y = monetaryY(value);
    graph.append(svg('line',{x1:left,x2:right,y1:y,y2:y,class:'account-history-grid'}), svg('text',{x:left-12,y:y+4,'text-anchor':'end',class:'account-history-axis'},wholeMoney(value)));
  }
  const baseline=monetaryY(0);
  const points=months.map((row,index)=>row.cumulative==null?null:[left+(index+.5)*slot,monetaryY(row.cumulative),row,index]).filter(Boolean);
  if(kind==='cumulative'&&points.length){
    graph.append(svg('path',{d:`M${points[0][0]},${baseline} ${points.map(([x,y])=>`L${x},${y}`).join(' ')} L${points.at(-1)[0]},${baseline} Z`,fill:'url(#ah-area)'}));
    graph.append(svg('path',{d:points.map(([x,y],index)=>`${index?'L':'M'}${x},${y}`).join(' '),class:'account-history-margin-line',fill:'none'}));
  }
  graph.append(svg('line',{x1:left,x2:right,y1:baseline,y2:baseline,class:kind==='cumulative'?'account-history-breakeven':'account-history-baseline'}));
  if(kind==='cumulative')graph.append(svg('text',{x:right,y:baseline-8,'text-anchor':'end',class:'account-history-axis'},'Punto de equilibrio'));
  const targets=[];
  const exactMoney=value=>value==null?'—':new Intl.NumberFormat('es-MX',{style:'currency',currency:'USD',currencyDisplay:'narrowSymbol',maximumFractionDigits:0}).format(value);
  const lowest=points.reduce((best,point)=>!best||point[1]>best[1]?point:best,null);
  months.forEach((row, index) => {
    const x = left + (index+.5)*slot;
    const label=monthLabel(row.month,multiYear);
    const bar=(value,offset,fill)=>{
      if(value==null)return;
      const y=monetaryY(value);
      graph.append(svg('rect',{x:x+offset,y:Math.min(y,baseline),width:barWidth,height:Math.max(Math.abs(baseline-y),value?2:0),rx:5,fill,class:'account-history-bar','data-value':value}));
    };
    if(kind==='costs'){
      bar(row.revenue,-barWidth-3,'url(#ah-revenue)');
      bar(row.cost,3,'url(#ah-cost)');
    }
    if(kind==='cumulative'&&row.cumulative!=null){
      const y=monetaryY(row.cumulative), isLast=index===points.at(-1)[3];
      graph.append(svg('circle',{cx:x,cy:y,r:isLast?6:4,class:'account-history-point'}));
      if(isLast||lowest?.[3]===index){
        const text=`${isLast?'':'Mínimo '}${wholeMoney(row.cumulative)}`, w=text.length*7.4+18, below=lowest?.[3]===index&&!isLast;
        graph.append(svg('g',{class:'account-history-pill'},svg('rect',{x:x-w/2,y:below?y+12:y-38,width:w,height:24,rx:12}),
          svg('text',{x,y:below?y+28:y-22,'text-anchor':'middle'},text)));
      }
    }
    graph.append(svg('text',{x,y:bottom+28,'text-anchor':'middle',class:'account-history-axis account-history-month'},label));
    const target=svg('rect',{x:left+index*slot,y:top,width:slot,height:bottom-top+36,class:'account-history-hit',tabindex:0,role:'button','aria-label':`${names[kind]} · Detalle financiero de ${monthLabel(row.month,true)}`,'aria-describedby':tooltip.id});
    const show=()=>{
      const lines=[['Revenue',row.revenue,'revenue'],['Payroll',row.payroll],['Horas 00',row.zero_applied],['Costo total',row.cost,'cost'],['Gross Profit',metricValue(row,'gross_profit'),'profit'],['Gross Profit acumulado',row.cumulative,'profit']];
      tooltip.replaceChildren(el('header',{},el('b',{},monthLabel(row.month,true)),el('span',{},'USD')),
        ...lines.map(([name,value,css])=>el('div',{class:`account-chart-tip-row${css?` is-${css}`:''}${value<0?' is-negative':''}`},el('span',{},name),el('strong',{},exactMoney(value)))),
        el('div',{class:'account-chart-tip-row'},el('span',{},'Gross Margin (%)'),el('strong',{},number(row.margin,'margin',row))),
        ...(row.partial?[el('span',{class:'account-chart-tip-partial'},'Datos parciales')]:[]),
        el('p',{class:'account-chart-tip-hint'},'Clic para ver el desglose de costos'));
      tooltip.classList.toggle('is-left',index>=months.length/2);
      tooltip.style.top=`${(tooltip.previousElementSibling?.offsetTop ?? 0)+12}px`;
      tooltip.hidden=false;
    };
    const hide=()=>{tooltip.hidden=true;};
    target.addEventListener('pointerenter',show);
    target.addEventListener('focus',show);
    target.addEventListener('click',()=>onOpen(row.month));
    target.addEventListener('pointerleave',()=>{if(document.activeElement!==target)hide();});
    target.addEventListener('blur',hide);
    target.addEventListener('keydown',event=>{if(event.key==='Escape')hide();if(event.key==='Enter'||event.key===' '){event.preventDefault();onOpen(row.month);}});
    targets.push(target);
  });
  graph.append(...targets);
  return graph;
}

const cents = value => value == null ? '—' : wholeMoney(value);
const decimal = value => value == null ? '—' : new Intl.NumberFormat('en-US',{maximumFractionDigits:0}).format(value);

function costDialog(data, months) {
  const dialog = el('dialog',{class:'account-cost-dialog','aria-labelledby':'account-cost-title'});
  const title = el('h2',{id:'account-cost-title'});
  const withCost = months.filter(row => row.cost);
  const month = el('select',{'aria-label':'Mes del desglose'},...withCost.map(row => el('option',{value:row.month},monthLabel(row.month,true))));
  let concept = 'payroll', view = 'person';
  const segmented = (label, options, get, set) => {
    const buttons = options.map(([value,text]) => el('button',{type:'button',class:'account-history-switch-option','data-value':value,onclick:()=>{set(value);paint();}},text));
    return {node: el('div',{class:'account-history-switch',role:'group','aria-label':label},...buttons), sync: () => buttons.forEach(button => button.setAttribute('aria-pressed',String(button.dataset.value===get())))};
  };
  const concepts = segmented('Concepto',[['payroll','Payroll'],['zero','Horas 00']],()=>concept,value=>{concept=value;});
  const views = segmented('Vista',[['person','Por persona'],['record','Por registro']],()=>view,value=>{view=value;});
  const check = el('p',{class:'account-cost-check'});
  const content = el('div',{class:'account-history-scroll'});
  function paint() {
    concepts.sync(); views.sync();
    const row = months.find(item => item.month === month.value) || {};
    const expected = concept === 'payroll' ? row.payroll : row.zero_cost;
    title.textContent = `Desglose de ${concept === 'payroll' ? 'Payroll' : 'Horas 00'} · ${month.value ? monthLabel(month.value,true) : ''}`;
    const items = costBreakdown(data.investment_trace || [], month.value, concept, view);
    const hoursTotal = items.reduce((sum,item) => sum + (item.hours ?? 0), 0);
    const amountTotal = items.reduce((sum,item) => sum + (item.amount ?? 0), 0);
    const matches = expected != null && Math.abs(expected - amountTotal) < 0.01;
    check.className = `account-cost-check ${matches ? 'is-ok' : 'is-warn'}`;
    check.textContent = !items.length ? 'Sin registros de Clockify para este mes y concepto.'
      : matches ? `Cuadra con el estado de resultados: ${cents(expected)}.`
      : `El estado de resultados muestra ${cents(expected)}; la diferencia de ${cents((expected ?? 0) - amountTotal)} corresponde a registros sin tarifa o sin detalle.`;
    const head = view === 'person' ? ['Persona','Banda','Horas','Tarifa USD/h','Costo USD'] : ['Mes','Persona','Proyecto','Horas','Tarifa USD/h','Costo USD','Fuente de tarifa'];
    const cells = item => view === 'person'
      ? [item.person || 'Persona pendiente', item.band || '—', decimal(item.hours), item.rate == null ? 'Pendiente' : `$${decimal(item.rate)}`, cents(item.amount)]
      : [monthLabel(month.value,true), item.person || 'Persona pendiente', item.project, decimal(item.hours), item.rate == null ? 'Pendiente' : `$${decimal(item.rate)}`, cents(item.amount), [item.rate_source, item.band_month].filter(Boolean).join(' · ') || 'Pendiente'];
    const text = view === 'person' ? [1] : [1,2,6];
    const total = view === 'person' ? ['Total','',decimal(hoursTotal),'',cents(amountTotal)] : ['Total','','',decimal(hoursTotal),'',cents(amountTotal),''];
    content.replaceChildren(el('table',{class:'account-history-table account-cost-table'},
      el('caption',{class:'sr-only'},title.textContent),
      el('thead',{},el('tr',{},...head.map(label => el('th',{scope:'col'},label)))),
      el('tbody',{},...items.map(item => el('tr',{class:item.partial?'is-partial':undefined},...cells(item).map((value,index) => index ? el('td',{class:text.includes(index)?'is-text':undefined},value) : el('th',{scope:'row'},value)))),
        el('tr',{class:'account-history-total'},...total.map((value,index) => index ? el('td',{},value) : el('th',{scope:'row'},value))))));
  }
  month.addEventListener('change',paint);
  dialog.append(
    el('header',{class:'account-cost-header'},title,el('button',{type:'button',class:'account-cost-close','aria-label':'Cerrar',onclick:()=>dialog.close()},'×')),
    el('div',{class:'account-cost-controls'},month,concepts.node,views.node),
    check,content,
    el('p',{class:'account-history-source'},'Fuente: registros de Clockify × tarifa mensual por banda. Por registro agrupa las horas de cada persona por proyecto y tarifa.'));
  return {dialog, open(value){ if(value && withCost.some(row => row.month === value)) month.value = value; paint(); dialog.showModal(); }};
}

function stats(items) {
  return el('div',{class:'account-history-stats'},...items.map(([label,value,css,note])=>
    el('div',{class:`account-history-stat is-${css}`},el('span',{},label),el('strong',{},value),...(note?[el('small',{},note)]:[]))));
}

function table(rows, caption) {
  const total=annualFinancialSummary(rows);
  const sum=key=>{
    if(key.endsWith('_pct'))return metricValue({revenue:total.revenue,[key.slice(0,-4)]:sum(key.slice(0,-4)),zero_investment:sum('zero_investment'),zero_unclassified:sum('zero_unclassified')},key);
    return key==='margin'?total.margin:key==='gross_profit'?total.gross_profit:availableTotal(rows.map(row=>({value:metricValue(row,key)})),'value');
  };
  const css=kind=>kind==='total'?'account-history-total':kind==='sub'?'account-history-subcost':kind==='pct'?'account-history-pct':'';
  const multiYear=new Set(rows.map(row=>row.month.slice(0,4))).size>1;
  const text=(value,key,row)=>key==='margin'||key.endsWith('_pct')||value==null?number(value,key,row):whole(value);
  const content=(value,key,row)=>key==='margin'&&value!=null?el('span',{class:`account-history-pill-value ${value<0?'is-bad':value<20?'is-warn':'is-good'}`},text(value,key,row)):text(value,key,row);
  const cell=(value,key,row,extra='')=>el('td',{'data-pending':value==null?'true':undefined,class:[value<0?'is-negative':value===0?'is-zero':'',extra].filter(Boolean).join(' ')||undefined},
    content(value,key,row),...(value!=null&&row.partial?[el('sup',{class:'account-history-partial','aria-label':'parcial'},'*')]:[]));
  return el('div',{class:'account-history-scroll',tabindex:0,role:'region','aria-label':caption},
    el('table',{class:'account-history-table'},el('caption',{class:'sr-only'},caption),
      el('thead',{},el('tr',{},el('th',{scope:'col'},'Concepto'),el('th',{scope:'col',class:'account-history-total-col'},'Total'),...rows.map(row=>el('th',{scope:'col'},monthLabel(row.month,multiYear))))),
      el('tbody',{},...METRICS.filter(([key,,kind])=>kind!=='sub'||rows.some(row=>metricValue(row,key))).map(([key,label,kind])=>
        el('tr',{'data-metric':key,class:css(kind)},el('th',{scope:'row'},label),
          cell(sum(key),key,{revenue:total.revenue,partial:total.partial},'account-history-total-col'),...rows.map(row=>cell(metricValue(row,key),key,row)))))));
}

function render(data, body) {
  const open = new Set([...body.querySelectorAll(':scope > details[open]')].map(node=>node.querySelector('summary')?.textContent));
  body.removeAttribute('aria-busy');
  body.replaceChildren();
  const label=periodLabel(data);
  const section=body.closest('section.account-history');
  section.setAttribute('aria-label',`Rentabilidad mensual de la cuenta ${label}`);
  section.querySelector('h2').textContent=`Rentabilidad mensual · ${label}`;
  const months=cumulativeProfit(data.months,data.cutoff);
  const last=months.findLast(row=>row.cumulative!=null);
  const lowest=months.filter(row=>row.cumulative!=null).reduce((best,row)=>!best||row.cumulative<best.cumulative?row:best,null);
  const show=value=>value==null?'—':wholeMoney(value);
  const views={
    costs:{title:'Revenue vs costo por mes',legend:[['revenue','Revenue'],['cost','Costo total']],stats:[]},
    cumulative:{title:'Gross Profit acumulado',legend:[['margin','Acumulado']],stats:[
      ['Acumulado al corte',show(last?.cumulative),last?.cumulative<0?'loss':'gain',last?monthLabel(last.month,true):''],
      ['Punto más bajo',show(lowest?.cumulative),'loss',lowest?monthLabel(lowest.month,true):''],
      ['Recuperado desde entonces',show(last&&lowest?Math.round((last.cumulative-lowest.cumulative)*100)/100:null),'gain','Hasta el corte']]},
  };
  let mode=body.dataset.mode||'costs';
  const costs=costDialog(data,months);
  const tooltip=el('div',{id:'account-chart-tooltip',class:'account-chart-tooltip',role:'tooltip',hidden:true});
  const heading=el('h3',{}), legend=el('div',{class:'account-history-legend'}), summary=el('div',{}), plot=el('div',{class:'account-history-plot'});
  const buttons=Object.entries(views).map(([key,item])=>el('button',{type:'button',class:'account-history-switch-option','data-mode':key,onclick:()=>{mode=key;body.dataset.mode=key;paintChart();}},item.title));
  function paintChart(){
    const item=views[mode];
    heading.textContent=item.title;
    legend.replaceChildren(...item.legend.map(([css,text])=>el('span',{class:css},text)));
    summary.replaceChildren(...(item.stats.length?[stats(item.stats)]:[]));
    tooltip.hidden=true;
    plot.replaceChildren(chart(months,tooltip,mode,costs.open));
    for(const button of buttons)button.setAttribute('aria-pressed',String(button.dataset.mode===mode));
  }
  body.append(el('section',{class:'account-history-chart','aria-label':'Gráfica de rentabilidad'},
    el('header',{class:'account-chart-header'},heading,el('div',{class:'account-chart-tools'},
      el('button',{type:'button',class:'account-cost-open',onclick:()=>costs.open(months.findLast(row=>row.cost)?.month)},'Ver desglose de costos'),
      el('div',{class:'account-history-switch',role:'group','aria-label':'Elegir gráfica'},...buttons))),
    summary,legend,plot,tooltip,costs.dialog));
  paintChart();
  const breakdown = el('details',{class:'account-history-breakdown'},el('summary',{},'Desglose mensual'),
    el('div',{class:'account-history-formula'},
      el('div',{class:'account-history-formula-title'},el('b',{},'Estado de resultados'),el('span',{},`USD · ${label}`)),
      el('div',{class:'account-history-formula-tags'},
        el('span',{class:'account-history-tag'},`Horas 00 ${data.include_zero?'incluidas':'excluidas'}`),
        el('span',{class:'account-history-tag'},'Sin costo del DM'),
        el('span',{class:'account-history-tag is-muted'},'* dato parcial · s/r sin revenue'),
        info('Cálculo de rentabilidad',[
          ['Revenue','Suma de “USD Global Adj” (columna H) de DataRevenue, por la fecha de revenue ajustado (columna G). Cuenta Confirmed, Invoiced y Collected, con y sin factoraje.'],
          ['Payroll','Horas de Clockify por la tarifa mensual de cada persona. No incluye al Delivery Manager.'],
          ['Horas 00','Costo de los proyectos .000. Comercial es INV_COMERCIAL, Producto es INV_PRODUCTO y Operativa es INV_OPERATIVA más las horas 00 sin etiqueta. Las filas en $0 todo el periodo se ocultan.'],
          ['Costo total','Payroll + Horas 00.'],
          ['Gross Profit','Revenue − Costo total. En un mes sin revenue es el costo en negativo.'],
          ['Gross Margin (%)','Gross Profit ÷ Revenue × 100. Sin revenue se muestra s/r.'],
          ['% del revenue','Horas 00 de cada tipo ÷ Revenue × 100, como en el archivo de Finanzas.'],
          ['Margen vendido','“Gross Margin Comercial” (columna I) de DataRevenue, ponderado por el revenue de cada fila del periodo.'],
          ['Datos','Desde el 01/01/2026. Un asterisco indica que al mes le falta alguna tarifa, cobertura o clasificación.'],
        ]))),
    table(months,`Estado de resultados mensual de la cuenta · ${label}`));
  body.append(breakdown);
  body.append(el('p',{class:'account-history-source'},`Fuentes: ${data.sources.join(' · ')}. Corte: ${data.cutoff}. Datos desde ene-2026, sin costo del DM. Puede diferir del archivo de Finanzas por revenue facturado antes de 2026.`));
  for(const node of body.querySelectorAll(':scope > details'))if(open.has(node.querySelector('summary')?.textContent))node.open=true;
}

export function renderFinancialHistory(client, {params={},onLoad=()=>{},onError=()=>{}} = {}) {
  let original=null, included=true;
  const body = el('div',{});
  const section = el('section',{class:'account-history account-card','aria-label':'Rentabilidad mensual de la cuenta 2026'},
    el('header',{class:'account-history-header'},el('h2',{},'Rentabilidad mensual · 2026'),
      el('span',{class:'account-unit'},'USD · Sin costo del DM')),body);
  function paint() {
    if(!original)return;
    const data=investmentScope(original,included);
    render(data,body);onLoad(data);
  }
  section.addEventListener('investment-scope',event=>{included=Boolean(event.detail);paint();});
  async function load() {
    showLoading(body,'Consultando historia financiera del periodo…');
    try { const {data} = await apiGet('screens/cuenta/historia-financiera/',{...params,nombre:client}); original=data;paint(); }
    catch(error) { showError(body,error,{onRetry:load}); onError(error); }
  }
  load();
  return section;
}
