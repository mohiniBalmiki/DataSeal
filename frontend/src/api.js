const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options) {
  const res = await fetch(BASE + path, options);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `Request failed (${res.status})`);
  return body;
}

function form(files, fields) {
  const fd = new FormData();
  [...files].forEach((f) => fd.append("files", f));
  Object.entries(fields).forEach(([k, v]) => v !== "" && v != null && fd.append(k, v));
  return fd;
}

export const registerVersion = (id, files, fields) =>
  request(`/datasets/${encodeURIComponent(id)}/versions`, { method: "POST", body: form(files, fields) });
export const verifyDataset = (id, files, version) =>
  request(`/datasets/${encodeURIComponent(id)}/verify`, { method: "POST", body: form(files, { version }) });
export const getHistory = (id) => request(`/datasets/${encodeURIComponent(id)}/versions`);
export const listDatasets = () => request("/datasets");
