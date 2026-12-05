import { emit } from "./state.js";

export const $ = (id) => document.getElementById(id);
export const clone = (value) => JSON.parse(JSON.stringify(value));
export const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (character) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[character],
  );
export const pretty = (value) =>
  String(value)
    .replace(/[_-]+/g, " ")
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .replace(/^./, (character) => character.toUpperCase());
export const icon =
  '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="3" y="4" width="7" height="6" rx="1"/><rect x="14" y="14" width="7" height="6" rx="1"/><path d="M10 7h7v7M7 10v7h7"/></svg>';

export function diagnostics(value) {
  $("diagnostics").textContent = JSON.stringify(value, null, 2);
}
export function clearError() {
  $("error").hidden = true;
  $("error").textContent = "";
}
export function message(text, error = false) {
  if (error) {
    $("error").textContent = text;
    $("error").hidden = false;
  } else {
    $("toast").textContent = text;
    $("toast").hidden = false;
    clearTimeout(message.timer);
    message.timer = setTimeout(() => {
      $("toast").hidden = true;
    }, 4500);
  }
}
export async function run(button, work) {
  clearError();
  const element = typeof button === "string" ? $(button) : button;
  const wasDisabled = element?.disabled;
  if (element) {
    element.disabled = true;
    element.classList.add("is-busy");
    element.setAttribute("aria-busy", "true");
  }
  try {
    return await work();
  } catch (error) {
    message(error.message, true);
    diagnostics({ error: error.message });
  } finally {
    if (element) {
      element.classList.remove("is-busy");
      element.removeAttribute("aria-busy");
      element.disabled = wasDisabled;
    }
    emit("actions");
  }
}
export function bytes(value) {
  let size = Number(value) || 0;
  for (const unit of ["B", "KiB", "MiB", "GiB", "TiB"]) {
    if (size < 1024 || unit === "TiB")
      return `${size < 10 ? size.toFixed(1) : Math.round(size)} ${unit}`;
    size /= 1024;
  }
}
export function number(value) {
  return Number(value || 0).toLocaleString();
}

// Collections share one compact table presentation. Selecting a row previews it
// in the inspector; embedded controls retain their own explicit actions.
export function collectionTable({ label, columns, rows, rowId, selectedId, cell, rowClass = () => "" }) {
  return `<div class="collection-scroll" role="region" aria-label="${esc(label)}" tabindex="0">
    <table class="collection-table"><caption class="sr-only">${esc(label)}</caption>
      <thead><tr>${columns.map((column) => `<th scope="col"${column.className ? ` class="${esc(column.className)}"` : ""}>${esc(column.label)}</th>`).join("")}</tr></thead>
      <tbody>${rows.map((row) => {
        const identifier = rowId(row), selected = identifier === selectedId;
        return `<tr class="collection-row ${selected ? "selected" : ""} ${esc(rowClass(row))}" tabindex="0" data-collection-id="${esc(identifier)}" aria-selected="${selected}">${columns.map((column) => `<td${column.className ? ` class="${esc(column.className)}"` : ""}>${cell(row, column.id)}</td>`).join("")}</tr>`;
      }).join("")}</tbody>
    </table></div>`;
}

export function bindCollectionRows(container, select) {
  const rows = [...container.querySelectorAll("[data-collection-id]")];
  rows.forEach((row, index) => {
    row.onclick = (event) => {
      if (event.target.closest("button,input,select,a,label")) return;
      select(row.dataset.collectionId, row);
    };
    row.onkeydown = (event) => {
      if (event.target !== row) return;
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        select(row.dataset.collectionId, row);
        if (!row.isConnected) {
          [...container.querySelectorAll("[data-collection-id]")]
            .find((replacement) => replacement.dataset.collectionId === row.dataset.collectionId)?.focus();
        }
      } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        rows[Math.max(0, Math.min(rows.length - 1, index + (event.key === "ArrowDown" ? 1 : -1)))].focus();
      }
    };
  });
}
export function formatValue(value) {
  if (typeof value === "number") {
    return Math.abs(value) > 0 &&
      (Math.abs(value) < 0.001 || Math.abs(value) >= 100000)
      ? value.toExponential(3)
      : Number(value.toPrecision(7)).toString();
  }
  if (value === null || value === undefined) return "—";
  return typeof value === "object" ? "Attached values" : String(value);
}
export function parameterUnit(parameter) {
  return ["1", "dimensionless", "unitless", "none", "-"].includes(
    String(parameter.unit || "").toLowerCase(),
  )
    ? ""
    : String(parameter.unit || "");
}
export function parameterLabel(parameter) {
  let text = parameter.label || pretty(parameter.id);
  const suffix = parameterUnit(parameter)
    .replace(/[^a-zA-Z0-9]+/g, " ")
    .trim();
  if (suffix) {
    const words = text.split(" "),
      tokens = suffix.split(" ");
    if (
      words.slice(-tokens.length).join(" ").toLowerCase() ===
      tokens.join(" ").toLowerCase()
    ) {
      text = words.slice(0, -tokens.length).join(" ");
    }
  }
  return text;
}
