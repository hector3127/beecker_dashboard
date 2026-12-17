import {
  renderExecutive,
  renderInvestmentAlert,
  renderRaid,
  renderTasks,
  renderRegisteredFollowup,
  timelineSwitcher,
  resourceTable,
} from "./ixs_executive_view.js?v=20261216-personnel-sources";
import {openConsumedCost} from "./consumed_cost_dialog.js?v=20261201-cost-layout";

export { resourceTable };

export function updateTimeline(target, data) {
  target.replaceChildren(timelineSwitcher(data));
}

/** Mount deferred reads only for the project and pane that requested them. */
export function mountIxsExecutive(target, data, api, lifecycle) {
  renderExecutive(target, data);
  const current = () =>
    target.isConnected && lifecycle.current(data) && lifecycle.active();
  const risks = target.querySelector("#ixs-risks-content");
  const tasks = target.querySelector("#ixs-tasks-content");
  const followup = target.querySelector("#ixs-followup-records");
  renderInvestmentAlert(target,data,null);
  target.querySelector("#ixs-cost-audit").addEventListener("click",event=>{
    openConsumedCost(data.proyecto.id,event.currentTarget,
      projectId=>api.consumedCostDetail(projectId),current);
  });
  Promise.allSettled([api.raidRegistry(data.proyecto.id, false), api.actions(data.proyecto.id,"ixs")])
    .then(([registry, actions])=>{
      if(current()) renderRegisteredFollowup(followup,
        registry.status==="fulfilled" ? registry.value : null,
        actions.status==="fulfilled" ? actions.value : null);
    });
  api
    .raid(data.proyecto.id)
    .then((result) => {
      if (current()) renderRaid(risks, result);
    })
    .catch((error) => {
      if (current())
        risks.textContent = "Error Azure: " + (error?.message || error);
    });
  api
    .tasks(data.proyecto.id)
    .then((result) => {
      if (current()) {
        renderTasks(tasks, result, true);
        renderInvestmentAlert(target,data,result);
      }
    })
    .catch((error) => {
      if (current())
        tasks.textContent = "Error Clockify: " + (error?.message || error);
    });
}
