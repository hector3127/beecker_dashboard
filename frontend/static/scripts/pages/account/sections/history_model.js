export const METRICS = [
  ['revenue', '(+) Revenue', 'total'], ['payroll', '(−) Payroll'], ['payroll', 'Operations', 'sub'],
  ['zero_applied', '(−) Horas 00'], ['zero_commercial', 'Comercial', 'sub'],
  ['zero_product', 'Producto', 'sub'], ['zero_operativa', 'Operativa', 'sub'],
  ['cost', 'Costo total', 'total'], ['gross_profit', 'Gross Profit', 'total'], ['margin', 'Gross Margin (%)', 'total'],
  ['zero_applied_pct', 'Horas 00 · % del revenue', 'pct'], ['zero_commercial_pct', 'Comercial', 'sub'],
  ['zero_product_pct', 'Producto', 'sub'], ['zero_operativa_pct', 'Operativa', 'sub'],
];
export function metricValue(row, key) {
  if (key.endsWith('_pct')) {
    const base = metricValue(row, key.slice(0, -4));
    return row.revenue > 0 && base != null ? Math.round(base / row.revenue * 1000) / 10 : null;
  }
  if (key === 'gross_profit' && row.gross_profit == null && row.revenue == null && row.cost != null) return 0 - row.cost;
  if (key !== 'zero_operativa') return row[key];
  return row.zero_investment == null && row.zero_unclassified == null ? null : (row.zero_investment ?? 0) + (row.zero_unclassified ?? 0);
}
export function cumulativeProfit(months, cutoff = '') {
  let total = 0;
  return months.map(row => {
    if (cutoff && row.month > cutoff.slice(0, 7)) return {...row, cumulative: null};
    total = Math.round((total + (row.revenue ?? 0) - (row.cost ?? 0)) * 100) / 100;
    return {...row, cumulative: total};
  });
}
export const INVESTMENTS = {
  commercial: 'Comercial', product: 'Producto', investment: 'Operativa', unclassified: 'Operativa (sin etiqueta)',
};
export function filterInvestments(rows, month = '', category = '', query = '') {
  const term = query.trim().toLocaleLowerCase('es');
  return rows.filter(row => (!month || row.month === month) && (!category || row.bucket === category)
    && (!term || [row.project, row.person, row.band, ...row.tags].join(' ').toLocaleLowerCase('es').includes(term)));
}
export const MONTHS = ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'];
export function periodLabel(data) {
  const start=data.period?.start || '2026-01-01', end=data.period?.end || '2026-12-31';
  if(start.slice(0,4)===end.slice(0,4) && start.endsWith('-01-01') && end.endsWith('-12-31'))return start.slice(0,4);
  return `${start.split('-').reverse().join('/')} – ${end.split('-').reverse().join('/')}`;
}
export function monthLabel(month, withYear=false) {
  const label=MONTHS[Number(month.slice(5,7))-1];
  return withYear?`${label} ${month.slice(0,4)}`:label;
}
export function annualFinancialSummary(months) {
  const sum = key => {
    const values=months.map(row=>row[key]).filter(value=>value!=null);
    return values.length ? Math.round(values.reduce((total,value)=>total+value,0)*100)/100 : null;
  };
  const revenue=sum('revenue'), cost=sum('cost');
  const gross_profit=revenue!=null&&cost!=null?Math.round((revenue-cost)*100)/100:null;
  return {revenue,cost,gross_profit,margin:revenue>0&&gross_profit!=null?gross_profit/revenue*100:null,
    partial:!months.length||months.some(row=>row.partial||row.revenue==null||row.cost==null)};
}
export function availableTotal(rows, key) {
  const values=rows.map(row=>row[key]).filter(value=>value!=null);
  return values.length?Math.round(values.reduce((sum,value)=>sum+value,0)*100)/100:null;
}
// Excel: inclusive month bounds. Forward has no upper date condition.
export function financialHorizons(data) {
  const anchor=(data.cutoff || data.period?.end || '').slice(0,7);
  if(!/^\d{4}-\d{2}$/.test(anchor))return [];
  const shift=offset=>{
    const date=new Date(Date.UTC(Number(anchor.slice(0,4)),Number(anchor.slice(5,7))-1+offset,1));
    return date.toISOString().slice(0,7);
  };
  const first=shift(-11), last=shift(11);
  return [['LTM',first,anchor],['NTM',anchor,last],['Forward',first,null]].map(([name,start,end])=>{
    const rows=data.months.filter(row=>row.month>=start&&(!end||row.month<=end));
    const summary=annualFinancialSummary(rows);
    const expected=[];
    if(end){
      let date=new Date(`${start}-01T00:00:00Z`);
      while(date.toISOString().slice(0,7)<=end){expected.push(date.toISOString().slice(0,7));date.setUTCMonth(date.getUTCMonth()+1);}
    }
    const missing=expected.filter(month=>!rows.some(row=>row.month===month));
    const clipped=Boolean(data.period?.start && data.period.start.slice(8)!=='01' && rows.some(row=>row.month===data.period.start.slice(0,7)))
      || Boolean(data.period?.end && new Date(`${data.period.end}T00:00:00Z`).getUTCDate()!==new Date(Date.UTC(Number(data.period.end.slice(0,4)),Number(data.period.end.slice(5,7)),0)).getUTCDate() && rows.some(row=>row.month===data.period.end.slice(0,7)));
    return {name,start,end,rows,missing,...summary,
      payroll:availableTotal(rows,'payroll'),zero_applied:availableTotal(rows,'zero_applied'),
      partial:summary.partial||missing.length>0||clipped||end===null};
  });
}
export function investmentScope(data, included=true) {
  const rowScope = row => {
    const hasScope=Object.hasOwn(row,'payroll');
    const cost=included?row.cost:(hasScope?row.payroll:null);
    const pending=hasScope?[...(row.common_pending || []),...(row.payroll_pending || []),...(included?(row.zero_pending || []):[])]:[...(row.pending || [])];
    const partial=hasScope?Boolean(row.payroll_partial || (included&&row.zero_partial) || pending.length || row.revenue==null || cost==null):Boolean(row.partial || cost==null);
    const gross_profit=row.revenue!=null&&cost!=null?Math.round((row.revenue-cost)*100)/100:null;
    return {...row,cost,gross_profit,margin:row.revenue>0&&gross_profit!=null?Math.round(gross_profit/row.revenue*10000)/100:null,
      zero_applied:included?(row.zero_cost ?? null):0,partial,pending};
  };
  return {...data,include_zero:included,months:data.months.map(rowScope),
    projects:data.projects.map(project=>({...project,months:project.months.map(rowScope)}))};
}
export function financialText(value, percent = false) {
  return value == null ? 'Pendiente' : new Intl.NumberFormat('es-MX', {maximumFractionDigits: percent ? 1 : 2}).format(value) + (percent ? '%' : '');
}
export function graphScale(months) {
  return Math.max(1, ...months.flatMap(row => [row.revenue, row.cost, row.zero_applied]).filter(value => value != null));
}
export function graphDomain(months) {
  return {
    max: graphScale(months),
    min: Math.min(0,...months.flatMap(row=>[row.revenue,row.cost,row.zero_applied]).filter(value=>value!=null)),
    marginMin: Math.min(0,...months.map(row=>row.margin).filter(value=>value!=null)),
    marginMax: Math.max(100,...months.map(row=>row.margin).filter(value=>value!=null)),
  };
}
export function niceTicks(min, max, count = 5) {
  const span = Math.max(max - min, 1), raw = span / count, power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map(factor => factor * power).find(value => value >= raw);
  const low = Math.floor(min / step) * step, high = Math.ceil(max / step) * step, ticks = [];
  for (let value = low; value <= high + step / 2; value += step) ticks.push(Math.round(value * 100) / 100);
  return ticks;
}
export const wholeMoney = value => new Intl.NumberFormat('en-US', {style: 'currency', currency: 'USD', maximumFractionDigits: 0}).format(value);
export const isZeroProject = project => /\.0{2,3}$/i.test(String(project || ''));
export function costBreakdown(trace, month, concept, view) {
  const rows = trace.filter(row => row.month === month && (concept === 'zero') === isZeroProject(row.project));
  const fields = view === 'person' ? ['person', 'band', 'rate'] : ['project', 'person', 'band', 'rate', 'rate_source', 'band_month'];
  const groups = new Map();
  for (const row of rows) {
    const key = fields.map(field => row[field]).join('|');
    const group = groups.get(key) || {...Object.fromEntries(fields.map(field => [field, row[field]])), month, hours: null, amount: null, partial: false};
    if (row.hours != null) group.hours = (group.hours ?? 0) + row.hours;
    if (row.amount != null) group.amount = (group.amount ?? 0) + row.amount;
    group.partial ||= row.partial || row.amount == null;
    groups.set(key, group);
  }
  return [...groups.values()].sort((a, b) => (b.amount ?? -1) - (a.amount ?? -1));
}
