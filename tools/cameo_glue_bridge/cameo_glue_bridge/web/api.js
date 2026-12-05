// Passwords belong to the local SSH terminal; only the SSH username crosses this API.
const tokenKey = `cameo-glue-token-${location.port}`;
let token = sessionStorage.getItem(tokenKey) || "";
const fragment = location.hash.slice(1);
if (/^[A-Za-z0-9_-]{8,}$/.test(fragment)) {
  token = fragment;
  sessionStorage.setItem(tokenKey, token);
  history.replaceState(null, "", location.pathname + location.search);
}

export async function api(path, data) {
  const response = await fetch(`/api/${path}`, {
    method: data === undefined ? "GET" : "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: data === undefined ? undefined : JSON.stringify(data),
  });
  let value;
  try {
    value = await response.json();
  } catch {
    throw Error("The console returned an unreadable response. Please retry.");
  }
  if (!response.ok) throw Error(value.error || response.statusText);
  return value;
}
