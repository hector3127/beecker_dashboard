import { bindExclusiveRoc } from '#app/ui/role-picker.js';
bindExclusiveRoc();
import { bindAudit } from '../billability_specialty/audit.js?v=20261216-personnel-sources';
import { mountReference } from "./reference.js?v=20261123-review";
// @ts-check
import { bindPeriodPicker } from '#app/ui/period-picker.js';

document.querySelectorAll('details.pf').forEach(picker => {
  bindPeriodPicker(/** @type {HTMLDetailsElement} */ (picker));
});
document.querySelectorAll('[data-columns]').forEach(element => {
  const bar = /** @type {HTMLElement} */ (element);
  bar.style.gridTemplateColumns = `repeat(${Number(bar.dataset.columns)},1fr)`;
});
document.querySelectorAll('[data-height]').forEach(element => {
  const bar = /** @type {HTMLElement} */ (element);
  bar.style.height = `${Number(bar.dataset.height)}%`;
});

mountReference();

bindAudit();
