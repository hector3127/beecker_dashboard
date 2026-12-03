export const known = value => value !== null && value !== undefined && typeof value !== 'boolean' && String(value).trim() !== '' && Number.isFinite(Number(value));
export const numeric = value => known(value) ? Number(value) : null;
export const percent = value => known(value) ? `${Math.round(Number(value)).toLocaleString('en-US')}%` : 'Pendiente';
export const hours = value => known(value) ? `${Math.round(Number(value)).toLocaleString('en-US')} h` : 'Pendiente';
export const plain = value => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
export function lifecycleBounds(projects, today) {
  if (!projects.length || projects.some(p => !/^\d{4}-\d{2}-\d{2}/.test(p.start || p.fechaInicio || '') || !/^\d{4}-\d{2}-\d{2}/.test(p.end || p.finish || p.fechaFin || ''))) return null;
  const starts = projects.map(p => p.start || p.fechaInicio).filter(v => /^\d{4}-\d{2}-\d{2}/.test(v || '')).sort();
  const ends = projects.map(p => p.end || p.finish || p.fechaFin).filter(v => /^\d{4}-\d{2}-\d{2}/.test(v || '')).sort();
  if (!starts.length || !ends.length) return null;
  const start = starts[0].slice(0, 10), end = ends.at(-1).slice(0, 10);
  if (end < start || (new Date(`${end}T00:00:00Z`) - new Date(`${start}T00:00:00Z`)) / 86400000 > 1096) return null;
  return { periodo: 'rango', desde: start, hasta: end };
}
export function periodParams(mode, year, month, today, lifecycle = null) {
  if (mode === 'lifecycle') return lifecycle;
  if (mode === 'monthly') return { periodo: 'mes', anio: year, mes: month };
  if (mode === 'ytd') {
    const selectedYear = Number(year), thisYear = Number(today.slice(0, 4));
    if (selectedYear > thisYear) return null;
    return { periodo: 'rango', desde: `${year}-01-01`, hasta: selectedYear === thisYear ? today : `${year}-12-31` };
  }
  return { periodo: 'anio', anio: year };
}
export const partialSuffix = (value, partial) => known(value) && partial ? '*' : '';
export const projectFigures = row => !row.complete && numeric(row.cost) === 0 ? { ...row, cost: null, margin: null, gross_profit: null } : row;
export function mergeAccounts(accounts, margins) {
  const matched = new Map(margins.map(row => [plain(row.account), row]));
  return accounts.map(row => ({ ...row, ...(row.rows ? { rows: mergeAccounts(row.rows, margins) } : {}), sold_margin: matched.get(plain(row.name))?.sold_margin ?? null, sold_partial: matched.get(plain(row.name))?.sold_partial ?? true }));
}
