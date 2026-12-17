export const known = value => value !== null && value !== undefined && typeof value !== 'boolean' && String(value).trim() !== '' && Number.isFinite(Number(value));
export const numeric = value => known(value) ? Number(value) : null;
export const percent = value => known(value) ? `${Math.round(Number(value)).toLocaleString('en-US')}%` : 'Pendiente';
export const hours = value => known(value) ? `${Math.round(Number(value)).toLocaleString('en-US')} h` : 'Pendiente';
export const plain = value => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
export function periodParams(mode, year, month, today, lifecycle = null) {
  if (mode !== 'lifecycle' && Number(year) < 2026) return null;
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
// New profitability starts in 2026; existing dashboards retain their history.
export function historyRange(today, clockifyFrom) {
  if (!clockifyFrom) return null;
  const hasta = `${today.slice(0, 4)}-12-31`;
  const limit = new Date(Date.parse(`${hasta}T00:00:00Z`) - 1096 * 86400000).toISOString().slice(0, 10);
  const desde = [clockifyFrom, limit, '2026-01-01'].sort().at(-1);
  return { periodo: 'rango', desde, hasta };
}

export function accountProjects(financial = [], catalog = null) {
  if (!catalog) return financial.map(row => ({ ...row, scope_state: 'eligible' }));
  const figures = new Map(financial.map(row => [plain(row.id), row]));
  return [...(catalog.projects || []), ...(catalog.pending_projects || [])].map(row => ({
    ...row, ...(figures.get(plain(row.id)) || { complete: false }),
    scope_state: row.state, evidence: row.evidence || [],
  }));
}

export const catalogAccount = (catalog, name) => catalog?.accounts?.find(row => [row.name, ...(row.aliases || [])].some(label => plain(label) === plain(name)));

export function visibleAccounts(financial, catalog) {
  if (!catalog?.available) return financial;
  const entries = new Map(catalog.accounts.flatMap(row => [row.name, ...(row.aliases || [])].map(name => [plain(name), row])));
  const seen = new Set();
  const visit = input => input.flatMap(row => {
    if (row.is_group) {
      const children = visit(row.rows || []);
      return children.length ? [{ ...row, rows: children }] : [];
    }
    const entry = entries.get(plain(row.name));
    if (!entry?.active) return [];
    seen.add(plain(entry.name));
    return [{ ...row, projects: entry.projects.length }];
  });
  const rows = visit(financial);
  for (const entry of catalog.accounts) {
    if (entry.active && !seen.has(plain(entry.name))) rows.push({ name: entry.name, projects: entry.projects.length, pending: 1 });
  }
  return rows;
}
