// @ts-check
/** @param {any} view */
export function renewalView(view) {
  const renewable = (service) => ['AER', 'TYM', 'T&M'].includes(String(service).toUpperCase());
  const rows = (view.project_details || []).filter(p => !['En Pausa', 'Suspendido'].includes(p.status));
  const renewals = rows.filter(p => renewable(p.service) && p.renewal_days !== null && p.renewal_days !== undefined && p.renewal_days <= 30)
    .sort((a,b) => a.renewal_days - b.renewal_days || a.id.localeCompare(b.id));
  const budget = rows.reduce((sum,p) => sum + Number(p.budget || 0), 0);
  const burn = rows.reduce((sum,p) => sum + Number(p.burn || 0), 0);
  const scoped = rows.filter(p => renewable(p.service));
  return { rows, renewals, budget, burn, etc:budget-burn,
    advance:budget > 0 ? burn/budget*100 : null,
    renewable:renewable(view.filters.service),
    fte:scoped.length && scoped.every(p => p.fte !== null && p.fte !== undefined) ? scoped.reduce((sum,p) => sum+Number(p.fte),0) : null };
}

/** Horas compactas: miles desde 1000, coma y dos decimales truncados.
 * @param {number | null | undefined} value
 */
export function formatPortfolioHours(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '—';
  const number = Number(value);
  const divisor = Math.abs(number) >= 1000 ? 1000 : 1;
  const amount = Math.trunc(number / divisor * 100) / 100;
  return `${amount.toLocaleString('es-ES', {minimumFractionDigits:2,maximumFractionDigits:2,useGrouping:false})} h`;
}
