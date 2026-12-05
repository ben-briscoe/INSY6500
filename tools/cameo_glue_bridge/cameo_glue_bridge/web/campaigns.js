import { state, emit } from "./state.js";
import { $, esc, pretty, diagnostics, message, run, number, collectionTable, bindCollectionRows } from "./dom.js";
import { api } from "./api.js";
import { showPage, registerWorkspace } from "./workspace.js";
import { executionSummary, caseCompute } from "./execution.js";

export function name(campaign) {
  return (
    campaign.label ||
    campaign.name ||
    state.campaignGroups.find((group) => group.member_labels?.[campaign.campaign_id])?.member_labels[campaign.campaign_id] ||
    campaign.study_name ||
    campaign.study_id ||
    (campaign.model?.element || "Campaign")
      .split("::")
      .pop()
      .replaceAll("'", "")
  );
}
export function total(campaign) {
  return Number(
    campaign.total_cases ??
      campaign.native_cases ??
      Object.values(campaign.counts || {}).reduce(
        (sum, value) => sum + Number(value || 0),
        0,
      ),
  );
}
export function verified(campaign) {
  return Number(campaign.counts?.["verified-complete"] || 0);
}
function memberLayouts(campaignId) {
  return state.campaignGroups.find((group) => group.campaign_ids?.includes(campaignId))
    ?.member_layouts?.[campaignId] || [];
}
export function layoutSummary(campaign) {
  const totals = new Map();
  const members = campaign.is_group ? campaign.members : [campaign];
  members.forEach((member) => memberLayouts(member.campaign_id).forEach((layout) => {
    const current = totals.get(layout.layout_id) || {
      layout_id: layout.layout_id, label: layout.label || layout.layout_id, total: 0,
    };
    current.total += layout.case_indices.length;
    totals.set(layout.layout_id, current);
  }));
  return [...totals.values()];
}
function layoutCell(campaign) {
  const layouts = layoutSummary(campaign);
  return layouts.length
    ? layouts.map((layout) => `<span class="collection-layout">${esc(layout.label)} <span class="subtle">${number(layout.total)}</span></span>`).join("")
    : '<span class="subtle">Not recorded</span>';
}
function caseLayout(campaign, record, index) {
  if (record.layout_label) return record.layout_label;
  const layout = memberLayouts(campaign.campaign_id).find((entry) =>
    entry.case_indices.includes(record.index ?? index));
  return layout?.label || record.layout_id || "Not recorded";
}
export function eligible(campaign) {
  return (
    !campaign.status_error &&
    !campaign.counts?.["status-unavailable"] &&
    (campaign.retrievable === true ||
      (campaign.retrievable === undefined && campaign.complete === true))
  );
}
function unavailable(campaign) {
  return !!(campaign.status_error || campaign.counts?.["status-unavailable"]);
}
export function liveAllocations(campaign) {
  const allocations = (campaign.execution?.pools || []).reduce(
    (sum, pool) => sum + Number(pool.running || 0) + Number(pool.pending || 0),
    0,
  );
  return Math.max(allocations, Number(campaign.counts?.running || 0));
}
export function current(campaign) {
  if (campaign.is_group) return campaign.members.some(current);
  if (liveAllocations(campaign)) return true;
  if (campaign.complete || campaign.paused || campaign.cancel_requested) return false;
  if (unavailable(campaign)) return true;
  return campaign.execution?.dispatcher?.state === "running" ||
    Number(campaign.counts?.queued || 0) > 0 ||
    Object.keys(campaign.submissions || {}).length > 0;
}
export function needsAttention(campaign) {
  if (campaign.is_group) return unavailable(campaign) || campaign.members.some(needsAttention);
  if (unavailable(campaign)) return true;
  if (campaign.cancel_requested || campaign.complete) return false;
  return Boolean(campaign.paused || campaign.scheduler_error ||
    ["failed", "requires-review", "rejected-before-acquisition", "cancelled-unverified"]
      .some((key) => campaign.counts?.[key] > 0) ||
    campaign.execution?.dispatcher?.state === "stopped");
}
function campaignState(campaign) {
  if (unavailable(campaign)) return ["Status unavailable", "bad"];
  if (campaign.complete === true) return ["Verified complete", "good"];
  if (campaign.cancel_requested)
    return liveAllocations(campaign) ? ["Stopping", "warn"] : ["Cancelled", "neutral"];
  if (campaign.paused) return ["Paused", "warn"];
  const counts = campaign.counts || {};
  if (counts.running) return ["Running", "good"];
  if (needsAttention(campaign)) return ["Needs attention", "warn"];
  if (current(campaign)) return ["Scheduling", "neutral"];
  return ["Registered", "neutral"];
}
function badge(campaign) {
  const [label, kind] = campaignState(campaign);
  return `<span class="tag ${kind}">${esc(label)}</span>`;
}
function selectedCampaign() {
  const summary = [...campaignOverview(), ...state.campaigns].find(
    (campaign) => campaign.campaign_id === state.selected,
  );
  if (!summary) return null;
  return state.status?.campaign_id === state.selected
    ? { ...summary, ...state.status }
    : summary;
}

export function summarizeGroup(group, campaigns) {
  const identifiers = new Set(group.campaign_ids || []);
  const members = campaigns.filter((campaign) => identifiers.has(campaign.campaign_id));
  const counts = {};
  members.forEach((campaign) => Object.entries(campaign.counts || {}).forEach(([key, value]) => {
    counts[key] = (counts[key] || 0) + Number(value || 0);
  }));
  const incomplete = members.filter((campaign) => !campaign.complete);
  const missing = identifiers.size - members.length;
  return {
    campaign_id: `group:${group.group_id}`, group_id: group.group_id, is_group: true,
    label: group.label, registered_utc: group.registered_utc, members,
    total_cases: members.reduce((sum, campaign) => sum + total(campaign), 0), counts,
    complete: missing === 0 && members.length > 0 && members.every((campaign) => campaign.complete),
    cancel_requested: members.length > 0 && members.every((campaign) => campaign.cancel_requested),
    paused: incomplete.length > 0 && incomplete.every((campaign) => campaign.paused || campaign.cancel_requested),
    status_error: missing ? `${number(missing)} configuration records are unavailable.` :
      members.some(unavailable) ? "Some configuration statuses are unavailable." : null,
    execution: { pools: members.flatMap((campaign) => campaign.execution?.pools || []) },
  };
}

export function campaignOverview() {
  const grouped = new Set(state.campaignGroups.flatMap((group) => group.campaign_ids || []));
  return [
    ...state.campaignGroups.map((group) => summarizeGroup(group, state.campaigns)),
    ...state.campaigns.filter((campaign) => !grouped.has(campaign.campaign_id)),
  ];
}

function openCampaign(groupId) {
  state.campaignGroup = groupId;
  state.campaignFilter = "all";
  state.campaignSearch = "";
  $("campaign-search").value = "";
  state.selected = null;
  state.status = null;
  renderCampaigns();
  if (state.selected) run(null, loadStatus);
}

function renderCampaignBreadcrumb(group) {
  $("campaign-breadcrumb").innerHTML = group
    ? `<span>All campaigns</span><span aria-hidden="true">/</span><strong>${esc(group.label)}</strong>`
    : '<span>All campaigns</span>';
  $("campaign-back").hidden = !group;
  $("campaign-back").onclick = group ? () => {
    state.campaignGroup = null;
    state.selected = `group:${group.group_id}`;
    state.status = null;
    state.campaignFilter = "all";
    state.campaignSearch = "";
    $("campaign-search").value = "";
    renderCampaigns();
  } : null;
}
function progress(campaign) {
  if (unavailable(campaign))
    return '<span class="subtle">Verified progress unavailable</span>';
  const count = total(campaign),
    completed = verified(campaign);
  return `<span class="collection-progress"><span>${number(completed)} / ${number(count)}</span>
    <progress max="100" value="${count ? (100 * completed) / count : 0}" aria-label="Verified results"></progress></span>`;
}

const FILTERS = {
  current: { label: "Current", matches: current },
  attention: { label: "Needs attention", matches: needsAttention },
  paused: { label: "Paused", matches: (campaign) => Boolean(campaign.paused && !campaign.cancel_requested && !campaign.complete) },
  complete: { label: "Completed", matches: (campaign) => campaign.complete === true },
  cancelled: { label: "Cancelled", matches: (campaign) => Boolean(campaign.cancel_requested && !liveAllocations(campaign)) },
  all: { label: "All statuses", matches: () => true },
};

export function renderCampaigns() {
  const overview = campaignOverview();
  const group = state.campaignGroups.find((record) => record.group_id === state.campaignGroup);
  if (!group) state.campaignGroup = null;
  const list = group ? state.campaigns.filter((campaign) => group.campaign_ids.includes(campaign.campaign_id)) : overview;
  renderCampaignBreadcrumb(group);
  $("campaign-count").textContent = overview.length;
  $("retrieve-count").textContent = state.campaigns.filter(eligible).length;
  const filter = state.campaignFilter || "all";
  $("campaign-filter").innerHTML = Object.entries(FILTERS).map(([key, value]) =>
    `<option value="${key}">${value.label} (${number(list.filter(value.matches).length)})</option>`).join("");
  $("campaign-filter").value = filter;
  $("campaign-collection-summary").textContent = `${number(list.length)} ${group ? "configurations" : "campaigns"}`;
  if (!state.connected) {
    $("campaign-workspace").innerHTML =
      '<div class="empty"><h3>Connect to see your campaigns</h3><p>Use Secure login in the sidebar, then check the connection. Submitted jobs continue while you are offline.</p></div>';
    renderStatus();
    return;
  }
  if (!list.length) {
    $("campaign-workspace").innerHTML =
      '<div class="empty"><h3>No registered campaigns yet</h3><p>Prepare and register a study from Start campaign.</p><button id="go-start-campaign">Start a campaign</button></div>';
    $("go-start-campaign").onclick = () => showPage("start");
    state.selected = null;
    state.status = null;
    renderStatus();
    return;
  }
  const search = (state.campaignSearch || "").trim().toLowerCase();
  const visible = list.filter(FILTERS[filter].matches).filter((campaign) =>
    `${name(campaign)} ${campaign.campaign_id} ${campaign.model?.element || ""} ${layoutSummary(campaign).map((layout) => layout.label).join(" ")}`.toLowerCase().includes(search));
  $("campaign-collection-summary").textContent = `${number(visible.length)} of ${number(list.length)} ${group ? "configurations" : "campaigns"}`;
  if (!visible.some((campaign) => campaign.campaign_id === state.selected)) {
    state.selected = visible[0]?.campaign_id || null;
    state.status = null;
  }
  $("campaign-workspace").innerHTML = visible.length ? collectionTable({
    label: group ? "Campaign configurations" : "Campaigns", rows: visible, rowId: (campaign) => campaign.campaign_id, selectedId: state.selected,
    columns: [
      { id: "name", label: group ? "Configuration" : "Campaign", className: "collection-name" },
      { id: "layouts", label: "Layouts · planned runs", className: "collection-layouts" },
      { id: "status", label: "Status" },
      { id: "progress", label: "Verified runs", className: "collection-progress-cell" },
      { id: "running", label: "Running", className: "collection-number" },
      { id: "waiting", label: "Waiting", className: "collection-number" },
      { id: "open", label: "", className: "collection-action-cell" },
    ],
    cell: (campaign, column) => {
      if (column === "name") return `<strong class="collection-primary">${esc(name(campaign))}</strong><span class="collection-secondary ${campaign.is_group ? "" : "identity"}">${campaign.is_group ? `${number(campaign.members.length)} configurations` : esc(campaign.campaign_id.slice(0, 16))}</span>`;
      if (column === "layouts") return layoutCell(campaign);
      if (column === "status") return badge(campaign);
      if (column === "progress") return progress(campaign);
      if (column === "running") return unavailable(campaign) ? "—" : number(campaign.counts?.running);
      if (column === "open") return campaign.is_group ? `<button class="small quiet collection-open" data-open-campaign="${esc(campaign.group_id)}" aria-label="Open ${esc(name(campaign))} configurations" title="Open campaign configurations">›</button>` : "";
      const waiting = (campaign.counts?.queued || 0) + (campaign.counts?.pending || 0);
      return unavailable(campaign) ? "—" : `${number(waiting)}${campaign.paused || campaign.cancel_requested ? '<span class="collection-secondary">saved remaining</span>' : ""}`;
    },
  }) : '<div class="empty"><h3>No matching campaigns</h3><p>Choose another status or clear the search to see retained campaigns.</p></div>';
  bindCollectionRows($("campaign-workspace"), (identifier, row) =>
      run(row, async () => {
        state.selected = identifier;
        state.status = null;
        renderCampaigns();
        await loadStatus();
      }));
  document.querySelectorAll("[data-open-campaign]").forEach((button) => {
    button.onclick = () => openCampaign(button.dataset.openCampaign);
  });
  renderStatus();
}

function renderCases(campaign) {
  const cases = Array.isArray(campaign.cases) ? campaign.cases : [];
  if (!cases.length) {
    $("case-inspector").innerHTML =
      '<div class="empty"><h3>No case records loaded</h3><p>Refresh the selected campaign to inspect its individual simulations.</p></div>';
    return;
  }
  const limit = 60;
  $("case-inspector").innerHTML =
    `<h3>Simulation cases</h3><p class="subtle">${number(cases.length)} case records${cases.length > limit ? ` · showing the first ${limit}` : ""}</p>
    <div class="table-wrap"><table><thead><tr><th>Case</th><th>Layout</th><th>Status</th><th>Compute</th></tr></thead><tbody>${cases
      .slice(0, limit)
      .map(
        (record, index) => `
      <tr><td>${number((record.index ?? index) + 1)}<div class="identity">${esc(String(record.logical_id || "").slice(0, 12))}</div></td>
      <td>${esc(caseLayout(campaign,record,index))}</td><td>${esc(pretty(record.status || "Unknown"))}${record.reason ? `<p class="subtle">${esc(record.reason)}</p>` : ""}</td><td>${caseCompute(record)}</td></tr>`,
      )
      .join("")}</tbody></table></div>`;
}

function renderGroupStatus(campaign) {
  const members = campaign.members;
  const completed = members.filter((member) => member.complete).length;
  const paused = members.filter((member) => member.paused && !member.cancel_requested && !member.complete).length;
  const active = members.filter(current).length;
  $("campaign-detail").innerHTML = `<div class="card-top"><h3>${esc(name(campaign))}</h3>${badge(campaign)}</div>
    <div class="detail-label"><span>Verified results</span><strong>${number(verified(campaign))} / ${number(total(campaign))}</strong></div>
    ${progress(campaign)}
    <div class="detail-table">
      <div><span>Configurations</span><strong>${number(members.length)}</strong></div>
      <div><span>Active</span><strong>${number(active)}</strong></div>
      <div><span>Paused</span><strong>${number(paused)}</strong></div>
      <div><span>Completed</span><strong>${number(completed)}</strong></div>
      <div><span>Running simulations</span><strong>${number(campaign.counts?.running)}</strong></div>
      ${campaign.registered_utc ? `<div><span>Registered</span><strong>${esc(campaign.registered_utc)}</strong></div>` : ""}
    </div>
    <p class="subtle spacer">This campaign combines its configuration records. Open it to inspect individual runs, compute resources and results.</p>
    ${campaign.status_error ? `<div class="notice error">${esc(campaign.status_error)}</div>` : ""}`;
  $("case-inspector").innerHTML = '<div class="empty"><h3>Inspect a configuration</h3><p>Open this campaign, then select a configuration to see its individual simulation cases.</p></div>';
  $("campaign-actions").innerHTML = `<p class="subtle">${number(total(campaign))} simulation runs across ${number(members.length)} configurations</p>
    <div class="actions"><button id="group-open" class="small primary">Open campaign</button><button id="group-refresh" class="small">Refresh status</button></div>`;
  $("group-open").onclick = () => openCampaign(campaign.group_id);
  $("group-refresh").onclick = () => run("group-refresh", refreshCampaigns);
}

export function renderStatus() {
  const campaign = selectedCampaign();
  if (!campaign || !state.connected) {
    $("campaign-detail").innerHTML =
      '<div class="empty"><h3>Select a campaign</h3><p>Its model, verification state and recorded run limits appear here.</p></div>';
    $("case-inspector").innerHTML =
      '<p class="subtle">Select a campaign to inspect its case records.</p>';
    $("campaign-actions").innerHTML =
      '<p class="subtle">Select a campaign to refresh, retrieve or manage its jobs.</p>';
    return;
  }
  if (campaign.is_group) {
    renderGroupStatus(campaign);
    return;
  }
  const counts = campaign.counts || {};
  const canSubmit =
    Object.prototype.hasOwnProperty.call(campaign, "submissions") &&
    Object.keys(campaign.submissions || {}).length === 0 &&
    !campaign.paused &&
    !campaign.cancel_requested &&
    !campaign.complete &&
    !unavailable(campaign);
  const resources = campaign.resources || {};
  const canResume = campaign.execution?.dispatcher?.can_resume === true;
  $("campaign-detail").innerHTML =
    `<div class="card-top"><h3>${esc(name(campaign))}</h3>${badge(campaign)}</div>
    <div class="detail-id">${esc(campaign.campaign_id)}</div>
    <div class="detail-label"><span>Verified results</span><strong>${unavailable(campaign) ? "Unavailable" : `${number(verified(campaign))} / ${number(total(campaign))}`}</strong></div>
    <div class="status-list">${Object.entries(counts)
      .filter(([, count]) => count)
      .map(
        ([key, count]) =>
          `<span class="status-count">${number(count)} ${esc(pretty(key))}</span>`,
      )
      .join("")}</div>
    <div class="detail-table"><div><span>Model study</span><strong>${esc(campaign.model?.element || "—")}</strong></div>
    <div><span>Results</span><strong>${eligible(campaign) ? "Ready to retrieve" : "Awaiting complete verification"}</strong></div>
    ${resources.max_concurrent_jobs ? `<div><span>Maximum parallel jobs</span><strong>${number(resources.max_concurrent_jobs)}</strong></div>` : ""}
    ${resources.time_limit_s ? `<div><span>Per-job time limit</span><strong>${Math.round(resources.time_limit_s / 60)} min</strong></div>` : ""}
    ${campaign.observed_utc ? `<div><span>Observed</span><strong>${esc(campaign.observed_utc)}</strong></div>` : ""}</div>
    ${campaign.status_error || campaign.scheduler_error ? `<div class="notice error">${esc(campaign.status_error || campaign.scheduler_error)}</div>` : ""}
    ${campaign.cancel_requested ? '<div class="notice">Cancellation requested. Unstarted cases are retained records; they are not scheduled jobs.</div>' : campaign.paused ? `<div class="notice">Campaign paused. ${esc(typeof campaign.paused === "string" ? campaign.paused : campaign.paused.reason || "Review the campaign before resuming work.")}</div>` : ""}${executionSummary(campaign)}`;
  renderCases(campaign);
  $("campaign-actions").innerHTML =
    `<p class="subtle">${esc(name(campaign))} · ${number(total(campaign))} simulation runs</p><div class="actions">
    <button id="detail-refresh" class="small">Refresh status</button>
    <button id="detail-retrieve" class="small primary" ${eligible(campaign) ? "" : "disabled"}>Retrieve data</button>
    ${canSubmit ? '<button id="detail-submit" class="small primary">Submit campaign</button>' : ""}
    ${canResume && !canSubmit ? '<button id="detail-resume" class="small primary">Resume scheduling</button>' : ""}
    <button id="detail-cancel" class="small quiet danger" ${campaign.complete || unavailable(campaign) ? "disabled" : ""}>Cancel campaign</button></div>`;
  $("detail-refresh").onclick = () => run("detail-refresh", loadStatus);
  if ($("detail-resume"))
    $("detail-resume").onclick = () =>
      run("detail-resume", async () => {
        await api("submit", { campaign_id: campaign.campaign_id });
        message("Campaign scheduling resumed.");
        await refreshCampaigns();
        await loadStatus();
      });
  $("detail-retrieve").onclick = () => {
    state.retrievalCampaign = campaign.campaign_id;
    showPage("retrieve");
    emit("campaigns:updated");
  };
  if ($("detail-submit"))
    $("detail-submit").onclick = () =>
      run("detail-submit", async () => {
        const identifier = campaign.campaign_id;
        if (
          !confirm(
            `Submit ${number(total(campaign))} simulation runs to Slurm? Its jobs continue when Cameo closes.`,
          )
        )
          return;
        diagnostics(await api("submit", { campaign_id: identifier }));
        message("Campaign submitted to Slurm.");
        await refreshCampaigns();
      });
  $("detail-cancel").onclick = () =>
    run("detail-cancel", async () => {
      const identifier = campaign.campaign_id;
      if (!confirm("Cancel only this campaign’s recorded Slurm jobs?")) return;
      diagnostics(await api("cancel", { campaign_id: identifier }));
      message(
        "Cancellation requested. Existing verified results remain available.",
      );
      await refreshCampaigns();
    });
}

export async function loadStatus() {
  const identifier = state.selected;
  if (!identifier || !state.connected) return;
  if (identifier.startsWith("group:")) {
    renderStatus();
    return;
  }
  const result = await api(
    `status?campaign_id=${encodeURIComponent(identifier)}`,
  );
  if (identifier !== state.selected) return;
  state.status = result;
  diagnostics(result);
  renderStatus();
}
export async function refreshCampaigns() {
  if (!state.connected) {
    renderCampaigns();
    return;
  }
  if (state.loadingCampaigns) return;
  state.loadingCampaigns = true;
  try {
    const result = await api("campaigns");
    state.campaigns = result.campaigns || [];
    state.campaignGroups = result.groups || [];
    state.status = null;
    renderCampaigns();
    emit("campaigns:updated");
    $("last-refresh").textContent =
      `Updated ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
    if (state.page === "campaigns") await loadStatus();
  } finally {
    state.loadingCampaigns = false;
  }
}
export function initializeCampaigns() {
  $("campaign-search").oninput = () => {
    state.campaignSearch = $("campaign-search").value;
    renderCampaigns();
  };
  $("campaign-filter").onchange = () => {
    state.campaignFilter = $("campaign-filter").value;
    renderCampaigns();
    if (state.selected) run(null, loadStatus);
  };
  $("refresh-campaigns").onclick = () =>
    run("refresh-campaigns", refreshCampaigns);
  registerWorkspace("campaigns", refreshCampaigns);
  renderCampaigns();
}
