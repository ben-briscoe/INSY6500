import { state, on, emit } from "./state.js";
import { $, esc, diagnostics, message, run, bytes, number, collectionTable, bindCollectionRows } from "./dom.js";
import { api } from "./api.js";
import { inspectorTab, registerWorkspace } from "./workspace.js";
import { name, total, eligible } from "./campaigns.js";

const PACKAGE_SIZE = 500;

function selectedCampaign() {
  return state.campaigns.find(
    (campaign) =>
      campaign.campaign_id === state.retrievalCampaign && eligible(campaign),
  );
}
function selectedRange(campaign = selectedCampaign()) {
  if (!campaign) return null;
  const start = Number($("retrieve-case-start").value) - 1,
    count = Number($("retrieve-case-count").value);
  return Number.isInteger(start) && Number.isInteger(count) && start >= 0 && count > 0 && start + count <= total(campaign)
    ? { case_start: start, case_count: count }
    : null;
}
function renderPackageControls(campaign) {
  const size = campaign ? total(campaign) : 0;
  if (!campaign) {
    $("retrieve-package").innerHTML = '<option value="">Choose a campaign first</option>';
    $("retrieve-case-start").value = "";
    $("retrieve-case-count").value = "";
    $("retrieval-range-summary").textContent = "";
    return;
  }
  if (state.retrievalSelection?.campaign_id !== campaign.campaign_id) {
    state.retrievalSelection = { campaign_id: campaign.campaign_id, case_start: 0, case_count: Math.min(PACKAGE_SIZE, size) };
  }
  const selection = state.retrievalSelection;
  const options = [];
  for (let start = 0; start < size; start += PACKAGE_SIZE) {
    const end = Math.min(start + PACKAGE_SIZE, size);
    options.push(`<option value="${start}">${size <= PACKAGE_SIZE ? "All runs" : `Package ${Math.floor(start / PACKAGE_SIZE) + 1}`} · ${number(start + 1)}–${number(end)} (${number(end - start)} runs)</option>`);
  }
  $("retrieve-package").innerHTML = options.join("") + '<option value="custom">Custom range</option>';
  $("retrieve-package").value = selection.case_start % PACKAGE_SIZE === 0 && selection.case_count === Math.min(PACKAGE_SIZE, size - selection.case_start)
    ? String(selection.case_start) : "custom";
  $("retrieve-case-start").value = selection.case_start + 1;
  $("retrieve-case-count").value = selection.case_count;
  $("retrieve-case-start").max = size;
  $("retrieve-case-count").max = size;
  updateRangeSummary();
}
function updateRangeSummary() {
  const campaign = selectedCampaign(), range = selectedRange(campaign);
  $("retrieval-range-summary").textContent = range
    ? `${number(range.case_count)} of ${number(total(campaign))} runs · ${number(range.case_start + 1)}–${number(range.case_start + range.case_count)}. Shared inputs are included in each package.`
    : campaign ? "Choose a whole-number range within this campaign." : "";
}
function updateRetrieveAction() {
  state.retrievalRangeValid = Boolean(selectedRange());
  $("retrieve").disabled =
    !state.connected ||
    !selectedCampaign() ||
    !selectedRange() ||
    !$("retrieve-destination").value.trim();
  emit("actions");
}
function renderContext() {
  const campaign = selectedCampaign();
  renderPackageControls(campaign);
  $("retrieval-context").innerHTML = campaign
    ? `<h3>${esc(name(campaign))}</h3>
    <p class="subtle">${number(total(campaign))} verified simulation runs</p><div class="detail-id">${esc(campaign.campaign_id)}</div>`
    : '<h3>Choose a completed campaign</h3><p class="subtle">Selecting a campaign does not start a transfer.</p>';
  $("retrieval-explanation").textContent = !state.connected
    ? "Connect to the cluster to find completed campaigns."
    : campaign
      ? "The compressed archive is transferred over SSH and verified before it is marked complete."
      : "Only campaigns with every result verified can be retrieved.";
  updateRetrieveAction();
}
function selectCampaign(identifier) {
  state.retrievalCampaign = identifier || null;
  renderRetrievalChoices();
  inspectorTab("destination");
}
export function renderRetrievalChoices() {
  const list = state.campaigns.filter(eligible);
  if (
    !list.some((campaign) => campaign.campaign_id === state.retrievalCampaign)
  ) {
    state.retrievalCampaign = list.length === 1 ? list[0].campaign_id : null;
  }
  $("retrieve-campaign").innerHTML = list.length
    ? '<option value="">Select a completed campaign</option>' +
      list
        .map(
          (campaign) =>
            `<option value="${esc(campaign.campaign_id)}">${esc(name(campaign))} · ${number(total(campaign))} verified runs</option>`,
        )
        .join("")
    : '<option value="">No completed campaigns</option>';
  $("retrieve-campaign").value = state.retrievalCampaign || "";
  $("retrieval-eligible").textContent = `${list.length} available`;
  $("completed-campaigns").innerHTML = !state.connected
    ? '<div class="empty"><h3>Connect to find completed campaigns</h3><p>Previously downloaded archives remain available in the transfer list.</p></div>'
    : !list.length
      ? '<div class="empty"><h3>No completed campaigns yet</h3><p>Check Current campaign statuses for progress or errors.</p></div>'
      : collectionTable({
        label: "Completed campaigns", rows: list, rowId: (campaign) => campaign.campaign_id,
        selectedId: state.retrievalCampaign,
        columns: [
          { id: "name", label: "Campaign", className: "collection-name" },
          { id: "runs", label: "Verified runs", className: "collection-number" },
          { id: "status", label: "Data" },
        ],
        cell: (campaign, column) => {
          if (column === "name") return `<strong class="collection-primary">${esc(name(campaign))}</strong><span class="collection-secondary identity">${esc(campaign.campaign_id.slice(0, 16))}</span>`;
          if (column === "runs") return number(total(campaign));
          return '<span class="tag good">Ready to retrieve</span>';
        },
      });
  bindCollectionRows($("completed-campaigns"), selectCampaign);
  renderContext();
}
function renderArchive() {
  const transfer = state.transfers.find(
    (record) => record.transfer_id === state.inspectedTransfer,
  );
  if (!transfer) {
    $("archive-inspector").innerHTML =
      '<div class="empty"><h3>Select a transfer</h3><p>Its destination, verification result and archive receipt appear here.</p></div>';
    return;
  }
  const done = transfer.status === "complete",
    failed = transfer.status === "failed";
  const label = done
    ? "Retrieved & verified"
    : failed
      ? "Transfer failed"
      : "Transferring";
  const path = transfer.archive_path || transfer.destination || "";
  $("archive-inspector").innerHTML =
    `<div class="card-top"><h3>Archive receipt</h3><span class="tag ${done ? "good" : failed ? "bad" : "neutral"}">${label}</span></div>
    <div class="detail-id">${esc(transfer.campaign_id || "")}</div>
    <div class="detail-table"><div><span>Received</span><strong>${bytes(transfer.received_bytes)}</strong></div>
    ${transfer.case_count ? `<div><span>Runs</span><strong>${number((transfer.case_start || 0) + 1)}–${number((transfer.case_start || 0) + transfer.case_count)}${transfer.total_case_count ? ` of ${number(transfer.total_case_count)}` : ""}</strong></div>` : ""}
    ${transfer.file_count !== undefined ? `<div><span>Files</span><strong>${number(transfer.file_count)}</strong></div>` : ""}
    ${transfer.uncompressed_bytes !== undefined ? `<div><span>Uncompressed size</span><strong>${bytes(transfer.uncompressed_bytes)}</strong></div>` : ""}
    <div><span>Destination</span><strong>${esc(transfer.destination || "—")}</strong></div></div>
    ${failed ? `<div class="notice error">${esc(transfer.error || "The transfer did not complete. Retry retrieval; cluster data are unchanged.")}</div>` : ""}
    <div class="path-row"><code>${esc(path)}</code><button id="copy-archive-path" class="small quiet">Copy path</button></div>
    ${done && transfer.archive_sha256 ? `<details class="subsection"><summary>Verification</summary><p class="subtle">SHA-256</p><div class="detail-id">${esc(transfer.archive_sha256)}</div><p class="subtle spacer">Receipt: ${esc(transfer.manifest_path || "—")}</p></details>` : ""}`;
  $("copy-archive-path").onclick = () =>
    run("copy-archive-path", async () => {
      await navigator.clipboard.writeText(path);
      message("Path copied.");
    });
}
export function renderTransfers() {
  if (
    !state.transfers.some(
      (record) => record.transfer_id === state.inspectedTransfer,
    )
  ) {
    state.inspectedTransfer = state.transfers[0]?.transfer_id || null;
  }
  $("transfer-list").innerHTML = !state.transfers.length
    ? '<div class="empty"><h3>No transfers yet</h3><p>Select a completed campaign and use Retrieve & verify.</p></div>'
    : collectionTable({
      label: "Data transfers", rows: state.transfers, rowId: (transfer) => transfer.transfer_id,
      selectedId: state.inspectedTransfer,
      columns: [
        { id: "name", label: "Campaign", className: "collection-name" },
        { id: "runs", label: "Runs" },
        { id: "received", label: "Received", className: "collection-number" },
        { id: "status", label: "Status" },
      ],
      cell: (transfer, column) => {
        const campaign = state.campaigns.find((record) => record.campaign_id === transfer.campaign_id);
        if (column === "name") return `<strong class="collection-primary">${esc(campaign ? name(campaign) : "Campaign archive")}</strong><span class="collection-secondary identity">${esc((transfer.campaign_id || "").slice(0, 16))}</span>`;
        if (column === "runs") return transfer.case_count ? `${number((transfer.case_start || 0) + 1)}–${number((transfer.case_start || 0) + transfer.case_count)}` : "All";
        if (column === "received") return bytes(transfer.received_bytes);
        const done = transfer.status === "complete", failed = transfer.status === "failed";
        return `<span class="tag ${done ? "good" : failed ? "bad" : "neutral"}">${done ? "Retrieved & verified" : failed ? "Transfer failed" : "Transferring"}</span>`;
      },
    });
  bindCollectionRows($("transfer-list"), (identifier) => {
      state.inspectedTransfer = identifier;
      renderTransfers();
      inspectorTab("archive");
  });
  renderArchive();
}
export async function refreshTransfers() {
  const result = await api("retrievals");
  state.transfers = result.transfers || [];
  renderTransfers();
  return result;
}
export function initializeRetrieval() {
  $("retrieve-campaign").onchange = () =>
    selectCampaign($("retrieve-campaign").value);
  $("retrieve-destination").oninput = updateRetrieveAction;
  $("retrieve-package").onchange = () => {
    const campaign = selectedCampaign();
    if (!campaign || $("retrieve-package").value === "custom") return;
    const start = Number($("retrieve-package").value);
    state.retrievalSelection = { campaign_id: campaign.campaign_id, case_start: start, case_count: Math.min(PACKAGE_SIZE, total(campaign) - start) };
    renderContext();
  };
  for (const id of ["retrieve-case-start", "retrieve-case-count"]) {
    $(id).oninput = () => {
      const campaign = selectedCampaign();
      if (campaign) state.retrievalSelection = { campaign_id: campaign.campaign_id, case_start: Number($("retrieve-case-start").value) - 1, case_count: Number($("retrieve-case-count").value) };
      $("retrieve-package").value = "custom";
      updateRangeSummary();
      updateRetrieveAction();
    };
  }
  $("refresh-transfers").onclick = () =>
    run("refresh-transfers", refreshTransfers);
  $("retrieve").onclick = () =>
    run("retrieve", async () => {
      const campaign = selectedCampaign();
      if (!state.connected || !campaign)
        throw Error("Select a verified-complete campaign while connected.");
      const range = selectedRange(campaign);
      if (!range) throw Error("Choose a whole-number range within this campaign.");
      const destination = $("retrieve-destination").value.trim();
      if (!/^(\/|[A-Za-z]:[\\/])/.test(destination))
        throw Error("Use an absolute local Linux or Windows destination.");
      const result = await api("retrieve", {
        campaign_id: campaign.campaign_id,
        destination,
        max_bytes: Number($("transfer-limit").value),
        ...range,
      });
      state.inspectedTransfer = result.transfer_id;
      localStorage.setItem("ao-retrieval-destination", destination);
      diagnostics(result);
      message("Transfer started. It continues in the background.");
      await refreshTransfers();
      inspectorTab("archive");
    });
  on("campaigns:updated", renderRetrievalChoices);
  registerWorkspace("retrieve", async () => {
    renderRetrievalChoices();
    await refreshTransfers();
  });
  renderRetrievalChoices();
  renderTransfers();
}
