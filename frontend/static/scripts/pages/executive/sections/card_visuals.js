// @ts-check
// controller: executive/sections/card_visuals. Original data, ordering and interactions are preserved.
import { facturabilityState } from "./card_visuals_model.js?v=20261118-green-90";
import { gauge, monthly } from "./card_visuals_view.js";
/**
 * @param {Record<string, any>} model
 */
export function renderCardVisuals(model) {
  monthly("executive-revenue", model.monthly?.months || []);
  gauge("executive-collections", model.revenue?.collections_percent);
  const state = facturabilityState(model.operations?.facturability);
  const panel = document.getElementById("executive-ops-facturability-panel");
  const label = document.getElementById("executive-ops-facturability-state");
  if (panel) panel.dataset.state = state?.tone || "pending";
  if (label) {
    label.title = state?.range || "";
  }
}
