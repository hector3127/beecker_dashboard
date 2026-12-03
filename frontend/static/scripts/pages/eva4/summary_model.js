// Resume la misma condición de exceso que la tabla EVA 4: Hours Balance < 0.
export function processBalanceSummary(report) {
  const active = report?.available ? report.summary?.active ?? null : null;
  const measured = (report?.processes || []).filter(process =>
    process.hours_balance != null && process.hours_balance !== '' && Number.isFinite(Number(process.hours_balance)));
  return {
    exceeded: !report?.available || active == null || (active > 0 && !measured.length)
      ? null : measured.filter(process => Number(process.hours_balance) < 0).length,
    pending: active == null ? null : Math.max(0, active - measured.length),
  };
}
