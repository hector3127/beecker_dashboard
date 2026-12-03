// Monetary cost budgets are independent from sold revenue and hour budgets.
export function financialBudgetModel(response, cost) {
  const budget = response?.budget;
  const amount = budget == null ? NaN : Number(budget.amount);
  const known = budget?.currency === "USD" && Number.isFinite(amount) && amount >= 0;
  const consumed = cost?.ok === true && cost.currency === "USD" &&
    typeof cost.cost === "number" && Number.isFinite(cost.cost) ? cost.cost : null;
  const comparable = known && consumed !== null && cost.complete === true;
  const balance = comparable ? Math.round((amount - consumed) * 100) / 100 : null;
  const deviation = comparable && amount > 0 ? (consumed / amount - 1) * 100 : null;
  return {amount: known ? amount : null, consumed, balance, deviation,
    partial: consumed !== null && cost.complete !== true,
    exceeded: balance !== null && balance < 0};
}
