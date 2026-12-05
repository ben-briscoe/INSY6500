import { state } from "./state.js";
import { api } from "./api.js";
import { $, diagnostics, message, run } from "./dom.js";
import { updateActions } from "./study.js";
import { refreshCampaigns, renderCampaigns } from "./campaigns.js";
import { renderRetrievalChoices } from "./retrieval.js";

export function setConnection(connection) {
  state.connected = Boolean(connection.connected);
  $("connection-label").textContent = state.connected ? "Connected" : "Not connected";
  $("connection-dot").classList.toggle("online", state.connected);
  $("connection-target").textContent = connection.host
    ? `${connection.user ? connection.user + " @ " : ""}${connection.host}`
    : "";
  $("connect").hidden = state.connected;
  $("disconnect").hidden = !state.connected;
  updateActions();
}

export async function checkConnection() {
  const connection = await api("connection");
  setConnection(connection);
  return connection;
}

export function initializeConnection() {
  const dialog = $("ssh-login"), form = $("ssh-login-form"), username = $("ssh-username");
  $("connect").onclick = () => run("connect", async () => {
    const connection = await checkConnection();
    if (connection.connected) {
      message("The existing SSH connection is ready.");
      return;
    }
    username.value = connection.user || "";
    $("ssh-login-host").textContent = connection.host || "Configured cluster";
    $("ssh-profile-user").textContent = connection.configured_user || connection.user || "";
    dialog.showModal();
    username.focus();
    username.select();
  });
  $("ssh-login-cancel").onclick = () => dialog.close();
  form.onsubmit = (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    run("ssh-login-continue", async () => {
      const result = await api("connect", { user: username.value.trim() });
      diagnostics(result);
      dialog.close();
      $("auto-refresh").checked = true;
      await checkConnection();
      message(result.status === "already-connected"
        ? "The existing SSH connection is ready."
        : "Enter your password in the local SSH window. The connection status updates after login.");
    });
  };
  $("disconnect").onclick = () => run("disconnect", async () => {
    diagnostics(await api("disconnect", {}));
    setConnection({ connected: false });
    $("auto-refresh").checked = false;
    renderCampaigns();
    renderRetrievalChoices();
    message("SSH connection closed. Submitted jobs continue on the cluster.");
  });
  $("check-connection").onclick = () => run("check-connection", async () => {
    const connection = await checkConnection();
    if (connection.connected) {
      await refreshCampaigns();
      message("Connected to the cluster.");
    } else message("Sign in using Secure login, then check again.");
  });
}
