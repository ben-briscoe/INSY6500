import { state } from "./state.js";
import { $, esc, run } from "./dom.js";

const configurations = {
  start: {
    title: "Start campaign",
    inspector: "Layout configuration",
    tabs: [
      ["layout", "Layout"],
      ["conditions", "Conditions"],
      ["run", "Run"],
    ],
  },
  campaigns: {
    title: "Current campaign statuses",
    inspector: "Campaign details",
    tabs: [
      ["campaign", "Campaign"],
      ["cases", "Cases"],
    ],
  },
  retrieve: {
    title: "Retrieve data",
    inspector: "Result details",
    tabs: [
      ["destination", "Destination"],
      ["archive", "Archive"],
    ],
  },
};
const refreshers = new Map();
export function registerWorkspace(name, refresh) {
  refreshers.set(name, refresh);
}
export function setInspectorCollapsed(collapsed) {
  $("workspace-layout").dataset.inspectorCollapsed = String(collapsed);
  const toggle = $("toggle-inspector");
  const label = collapsed ? "Expand inspector" : "Collapse inspector";
  toggle.setAttribute("aria-expanded", String(!collapsed));
  toggle.setAttribute("aria-label", label);
  toggle.title = label;
  toggle.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="${collapsed ? "M15 5l-7 7 7 7V5Z" : "M9 5l7 7-7 7V5Z"}" /></svg>`;
}
export function inspectorTab(tab) {
  state.inspectorTabs[state.page] = tab;
  setInspectorCollapsed(false);
  renderInspector();
}
export function renderInspector() {
  const configuration = configurations[state.page];
  const selected = state.inspectorTabs[state.page];
  $("inspector-title").textContent = configuration.inspector;
  $("inspector-tabs").innerHTML = configuration.tabs
    .map(
      ([key, label]) =>
        `<button role="tab" data-inspector-select="${key}" aria-selected="${key === selected}">${esc(label)}</button>`,
    )
    .join("");
  document.querySelectorAll("[data-inspector-workspace]").forEach((pane) => {
    pane.hidden =
      pane.dataset.inspectorWorkspace !== state.page ||
      pane.dataset.inspectorTab !== selected;
  });
  document
    .querySelectorAll("[data-inspector-select]")
    .forEach((button, index) => {
      button.onclick = () => inspectorTab(button.dataset.inspectorSelect);
      button.onkeydown = (event) => {
        if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
        event.preventDefault();
        const offset = event.key === "ArrowRight" ? 1 : -1;
        inspectorTab(
          configuration.tabs[
            (index + offset + configuration.tabs.length) %
              configuration.tabs.length
          ][0],
        );
        document
          .querySelector(
            `[data-inspector-select="${state.inspectorTabs[state.page]}"]`,
          )
          ?.focus();
      };
    });
}
export function showPage(page) {
  state.page = page;
  for (const name of Object.keys(configurations))
    $(`page-${name}`).hidden = name !== page;
  document.querySelectorAll("[data-page]").forEach((button) => {
    button.classList.toggle("active", button.dataset.page === page);
    if (button.dataset.page === page)
      button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  $("breadcrumb").textContent = configurations[page].title;
  renderInspector();
  const refresh = refreshers.get(page);
  if (refresh) run(null, refresh);
}
export function initializeWorkspaceShell() {
  document.querySelectorAll("[data-page]").forEach((button) => {
    button.onclick = () => showPage(button.dataset.page);
  });
  const shell = $("workspace-layout"),
    handle = $("inspector-resize");
  let width = Number(localStorage.getItem("ao-inspector-width")) || 410;
  function resize(next) {
    const rail = document.querySelector(".rail").getBoundingClientRect().width;
    const maximum = Math.max(
      320,
      Math.min(650, window.innerWidth - rail - 350),
    );
    width = Math.max(320, Math.min(maximum, next));
    shell.style.setProperty("--inspector-width", `${width}px`);
    handle.setAttribute("aria-valuenow", Math.round(width));
    handle.setAttribute("aria-valuemin", 320);
    handle.setAttribute("aria-valuemax", Math.round(maximum));
  }
  resize(width);
  handle.onpointerdown = (event) => {
    event.preventDefault();
    handle.setPointerCapture(event.pointerId);
    const startX = event.clientX,
      initialWidth = width;
    handle.onpointermove = (move) =>
      resize(initialWidth + startX - move.clientX);
    handle.onpointerup = () => {
      handle.onpointermove = null;
      localStorage.setItem("ao-inspector-width", width);
    };
  };
  handle.onkeydown = (event) => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    event.preventDefault();
    resize(width + (event.key === "ArrowLeft" ? 16 : -16));
    localStorage.setItem("ao-inspector-width", width);
  };
  $("toggle-inspector").onclick = () => {
    setInspectorCollapsed(shell.dataset.inspectorCollapsed !== "true");
  };
  setInspectorCollapsed(shell.dataset.inspectorCollapsed === "true");
  window.addEventListener("resize", () => resize(width));
  renderInspector();
}
