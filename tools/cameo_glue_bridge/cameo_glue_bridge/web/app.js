import { state, on } from "./state.js";
import { api } from "./api.js";
import { $, message, run } from "./dom.js";
import { initializeConnection, setConnection, checkConnection } from "./connection.js";
import { initializeWorkspaceShell, registerWorkspace } from "./workspace.js";
import { initializeLayouts, drawLayouts } from "./layouts.js";
import { initializeStudy, setStudy, updateActions } from "./study.js";
import {
  initializeCampaigns,
  refreshCampaigns,
  renderCampaigns,
} from "./campaigns.js";
import {
  initializeRetrieval,
  refreshTransfers,
  renderRetrievalChoices,
  renderTransfers,
} from "./retrieval.js";

async function initializeData() {
  const results = await Promise.allSettled([
    api("catalog"),
    api("connection"),
    api("study"),
    api("retrievals"),
  ]);
  if (results[0].status === "fulfilled") {
    const catalog = results[0].value;
    state.catalog = catalog.layouts || [];
    state.runtime = catalog.runtime || null;
    state.suggestedDestination = catalog.suggested_download_directory || "";
    if (catalog.loaded && catalog.definition) {
      setStudy(catalog.definition, catalog.path, catalog.layouts);
    } else {
      drawLayouts();
      $("study-state").textContent = "Choose a study";
    }
  } else {
    try {
      const current = await api("generic-current");
      if (current.loaded) setStudy(current.definition, current.path);
      else {
        drawLayouts();
        $("study-state").textContent = "Choose a study";
      }
    } catch (error) {
      drawLayouts();
      $("study-state").textContent = "Study unavailable";
      message(error.message, true);
    }
  }
  setConnection(
    results[1].status === "fulfilled" ? results[1].value : { connected: false },
  );
  if (results[2].status === "fulfilled") {
    const study = results[2].value;
    $("cameo-study").textContent = study.loaded
      ? `Selected: ${study.element}`
      : "No exported study selected in Cameo.";
    $("preview-current").disabled = !study.loaded;
    $("prepare-current").disabled = !study.loaded;
  }
  if (results[3].status === "fulfilled") {
    state.transfers = results[3].value.transfers || [];
    renderTransfers();
  }
  $("retrieve-destination").value =
    localStorage.getItem("ao-retrieval-destination") ||
    state.suggestedDestination ||
    "";
  if (state.connected) await run(null, refreshCampaigns);
  else renderCampaigns();
  renderRetrievalChoices();
  updateActions();
}

initializeWorkspaceShell();
initializeLayouts();
initializeStudy();
initializeCampaigns();
initializeRetrieval();
initializeConnection();
on("actions", updateActions);
registerWorkspace("campaigns", async () => {
  if (state.connected) await refreshCampaigns();
  else renderCampaigns();
});
registerWorkspace("retrieve", async () => {
  renderRetrievalChoices();
  await refreshTransfers();
});

// This polling loop performs read-only requests. Submission always has its own action.
setInterval(async () => {
  if (!$("auto-refresh").checked) return;
  try {
    const wasConnected = state.connected;
    await checkConnection();
    if (state.connected) {
      await refreshCampaigns();
      await refreshTransfers();
    } else if (wasConnected) {
      renderCampaigns();
      renderRetrievalChoices();
    }
  } catch {
    $("last-refresh").textContent = "Refresh unavailable";
  }
}, 15000);

initializeData().catch((error) => message(error.message, true));
