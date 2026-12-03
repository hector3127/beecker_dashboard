import {el} from "#app/lib/dom.js";
import {formatDate} from "#app/lib/format.js";
import {financialBudgetModel} from "./project_financial_budget_model.js";

const money = value => value === null ? "—" : value.toLocaleString("en-US", {
  style:"currency", currency:"USD", minimumFractionDigits:0, maximumFractionDigits:0,
});

export function renderFinancialBudget(target, response, cost) {
  const host = target.querySelector("#ixs-financial-budget");
  if(!host) return;
  if(!response) {host.textContent="Consultando presupuesto de Finanzas…"; return;}
  if(response.error) {host.textContent=response.error; return;}
  const model = financialBudgetModel(response, cost);
  const fact = (label, value, detail, tone="") => el("div", {class:`project-finance-fact ${tone}`},
    el("span", {}, label), el("strong", {}, value), el("small", {}, detail));
  const note = model.amount === null ? response.message || "Presupuesto no disponible en Finanzas." :
    model.balance === null ? "Saldo pendiente: falta completar el costo consumido." :
      model.exceeded ? `Presupuesto excedido${model.deviation === null ? "" : ` en ${Math.round(model.deviation).toLocaleString("en-US")}%`}.` :
        "Dentro del presupuesto de Finanzas.";
  host.replaceChildren(
    el("div", {class:"project-finance-toolbar"}, el("span", {}, "Finanzas · USD"),
      response.sourceObservedAt ? el("span", {}, `Fuente sincronizada: ${formatDate(response.sourceObservedAt)}`) : null),
    el("div", {class:"project-finance-grid"},
      fact("Presupuesto financiero", money(model.amount), model.amount === null ? "No disponible en la fuente" : response.source || "Finanzas"),
      fact("Costo consumido", money(model.consumed), cost === null ? "Consultando costo…" : model.partial ? "Costo parcial" : model.consumed === null ? "Costo pendiente" : "Horas registradas del bloque", model.partial ? "warning" : ""),
      fact("Saldo disponible", money(model.balance), "Presupuesto menos costo consumido", model.balance === null ? "" : model.exceeded ? "danger" : "success")),
    el("p", {class:"project-finance-note", role:"status"}, note));
}
