import { el, svg } from '#app/lib/dom.js';
import { icon } from '#app/ui/icons.js';

const labels = ['SaaS', 'AER ROC', 'ROC', 'RaaS'];
const hours = n => n == null ? 'Pendiente' : `${Math.round(n).toLocaleString('en-US')} h`;
const itemHours = (month, group, label) => month.consumption?.groups?.find(g => g.key === group)?.items.find(i => i.label === label)?.hours ?? null;

export function operationComparison(selected, months) {
  const operation = selected.consumption?.groups.find(g => g.key === 'operation');
  const rows = labels.map(label => {
    const item = operation?.items.find(i => i.label === label);
    const budget = selected.service_budgets?.[label] ?? null;
    const burn = item?.hours ?? null;
    const percent = budget > 0 && burn != null ? burn / budget * 100 : null;
    return el('tr', {}, el('th', {scope:'row'}, el('span', {class:'roc-service-name'}, label)),
      el('td', {}, hours(budget)), el('td', {}, burn == null ? 'Pendiente' :
        el('a', {href:'/operativa/capacidad-roc/?'+new URLSearchParams({mes:selected.month,categoria:item.key}), 'aria-label':`Ver registros de ${label}: ${hours(burn)}`}, hours(burn))),
      el('td', {}, percent == null ? 'Pendiente' : el('span', {class:`roc-consumption-percent${percent > 100 ? ' is-over' : ' is-within'}`},
        ...(percent > 100 ? [svg('svg', {viewBox:'0 0 24 24', width:14, height:14, fill:'none', stroke:'currentColor', 'stroke-width':1.8, 'aria-hidden':true}, svg('path', {d:'M12 3 2 21h20L12 3Zm0 6v5m0 3v1'}))] : []),
        `${Math.round(percent)}%`)));
  });
  return el('div', {class:'roc-consumption-comparison'},
    el('section', {class:'roc-operation-table'},
      el('div', {class:'roc-panel-heading'}, el('span', {class:'roc-panel-icon'}, icon('chart',20)),
        el('h3', {}, 'Operación por servicio'), el('span', {class:'roc-panel-unit'}, 'Horas')),
      el('div', {class:'ops-renewals-scroll', tabindex:0, role:'region', 'aria-label':'Presupuesto y consumo por servicio'},
        el('table', {class:'roc-service-budget-table', 'aria-label':'Operación por servicio'},
          el('thead', {}, el('tr', {}, ...['Servicio','Budget (h)','Burn (h)','Consumo (%)'].map(t => el('th', {scope:'col'}, t)))),
          el('tbody', {}, ...rows)))),
    historyChart(months, selected.month));
}

function historyChart(months, selectedMonth) {
  const history = [...months].sort((a,b) => a.month.localeCompare(b.month));
  const series = [
    ['Budget','budget',m => m.committed],
    ['SaaS','saas',m => itemHours(m,'operation','SaaS')],
    ['RaaS','raas',m => itemHours(m,'operation','RaaS')],
    ['Burn','burn',m => m.actual],
    ['Sin Asignación','unassigned',m => itemHours(m,'internal','Sin Asignación')],
  ];
  const max = Math.max(100,...history.flatMap(m => series.map(([, ,read]) => read(m) ?? 0)));
  const top = Math.ceil(max/500)*500;
  const x = i => 55+i*490/Math.max(1,history.length-1);
  const y = value => 235-value/top*200;
  const plot = svg('svg', {viewBox:'0 0 580 280',role:'group','aria-label':'Evolución mensual ROC en horas: presupuesto, SaaS, RaaS, consumo total y sin asignación'});
  for(let i=0;i<=4;i++) {
    const value=top*i/4;
    plot.append(svg('line',{x1:55,x2:550,y1:y(value),y2:y(value),class:'roc-chart-grid'}),
      svg('text',{x:47,y:y(value)+4,'text-anchor':'end'},Math.round(value).toLocaleString('en-US')));
  }
  for(const [,key,read] of series) {
    let segment=[];
    const draw=()=>{
      if(!segment.length)return;
      const path=segment.map(([i,v],j)=>`${j?'L':'M'}${x(i)},${y(v)}`).join(' ');
      plot.append(svg('path',{d:`${path} L${x(segment.at(-1)[0])},235 L${x(segment[0][0])},235 Z`,class:`roc-chart-area is-${key}`}),
        svg('path',{d:path,class:`roc-chart-line is-${key}`}));
      segment=[];
    };
    history.forEach((m,i)=>{const v=read(m); if(v==null)draw();else segment.push([i,v]);});
    draw();
  }
  const tooltip = el('div', {class:'roc-chart-tooltip', hidden:true});
  const hideTip = () => { tooltip.hidden = true; };
  history.forEach((m,i)=>{
    const label = new Date(`${m.month}-01T12:00:00`).toLocaleDateString('es-MX',{month:'long',year:'numeric'});
    const description = `${label}. ${series.map(([name,,read])=>`${name}: ${hours(read(m))}`).join('. ')}`;
    const marker = svg('g', {class:`roc-chart-month${m.month===selectedMonth?' is-selected':''}`, tabindex:0, role:'img', 'aria-label':description},
      svg('line', {x1:x(i),x2:x(i),y1:35,y2:235,class:'roc-chart-guide'}),
      svg('rect', {x:x(i)-18,y:30,width:36,height:235,class:'roc-chart-hit'}),
      svg('text',{x:x(i),y:261,'text-anchor':'middle'},['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'][Number(m.month.slice(5))-1]));
    const showTip = () => {
      tooltip.replaceChildren(el('strong', {}, label), ...series.map(([name,key,read]) =>
        el('div', {class:`is-${key}`}, el('span', {}, name), el('b', {}, hours(read(m))))));
      tooltip.hidden = false;
    };
    marker.addEventListener('pointerenter', () => {
      if (!plot.contains(document.activeElement) || document.activeElement === marker) showTip();
    });
    marker.addEventListener('focus', showTip);
    marker.addEventListener('click', showTip);
    marker.addEventListener('blur', hideTip);
    marker.addEventListener('keydown', event=>{if(event.key==='Escape')hideTip();});
    plot.append(marker);
  });
  const chart = el('section',{class:'roc-consumption-chart'},
    el('div', {class:'roc-panel-heading'}, el('span', {class:'roc-panel-icon'}, icon('chart',20)),
      el('h3',{},'Evolución mensual ROC'), el('span', {class:'roc-panel-unit'}, history[0]?.month.slice(0,4) || 'Horas')),
    el('div',{class:'roc-chart-legend'},...series.map(([label,key,read])=>el('span',{class:`is-${key}`},label,...(history.some(m=>read(m)!=null)?[]:[' · pendiente'])))),
    el('div', {class:'roc-chart-plot'}, plot, tooltip),
    el('p',{class:'ops-muted'},'Burn total: operación, carga operativa y apoyo. Meses sin datos, sin trazo.'));
  chart.addEventListener('pointerleave', ()=>{if(!plot.contains(document.activeElement))hideTip();});
  return chart;
}
