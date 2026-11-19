// @ts-check
// model: executive/sections/card_visuals. Original data, ordering and interactions are preserved.
/**
 * @param {any} value
 */
export const numeric = (value) =>
  value !== null &&
  value !== undefined &&
  value !== "" &&
  Number.isFinite(Number(value));

/** @param {{revenue: unknown, cost?: unknown}[]} months @param {boolean} margin */
/**
 * @param {{revenue: unknown, cost?: unknown}[]} months
 * @param {boolean} margin
 */
export function monthlyValues(months, margin) {
  return months.map((row) => {
    if (!numeric(row.revenue)) return null;
    if (!margin) return Number(row.revenue);
    return numeric(row.cost) && Number(row.revenue) > 0
      ? ((Number(row.revenue) - Number(row.cost)) / Number(row.revenue)) * 100
      : null;
  });
}

/** Semáforo de facturabilidad aprobado en la revisión del 18/11.
 * @param {unknown} value
 */
export function facturabilityState(value) {
  if (!numeric(value)) return null;
  const amount = Math.round(Number(value));
  if (amount <= 70) return { tone: "low", label: "Baja", range: "Hasta 70%" };
  if (amount < 90) return { tone: "medium", label: "Media", range: "De 71% a 89%" };
  return { tone: "high", label: "Alta", range: "90% o más" };
}

/** Horas abreviadas en miles, con una decimal truncada.
 * @param {unknown} value
 */
export function capacityHours(value) {
  if (!numeric(value)) return 'Pendiente';
  const number = Number(value);
  return Math.abs(number) >= 1000
    ? `${(Math.trunc(number / 100) / 10).toLocaleString('es-ES', {minimumFractionDigits:1,maximumFractionDigits:1,useGrouping:false})} h`
    : `${number.toLocaleString('en-US', {maximumFractionDigits:0})} h`;
}
