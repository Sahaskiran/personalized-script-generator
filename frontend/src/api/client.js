const API_BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      message = data.detail || data.message || message;
    } catch {
      // ignore non-json error body
    }
    throw new Error(message);
  }
  return res.json();
}

export const api = {
  getPersonas: () => request("/personas"),
  createPersona: (payload) =>
    request("/personas", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  updateCustomRules: (personaId, custom_rules) =>
    request(`/personas/${personaId}/rules`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ custom_rules }),
    }),
  reanalyzePersona: (personaId) =>
    request(`/personas/${personaId}/reanalyze`, { method: "POST" }),

  getSources: (personaId) => request(`/sources?persona_id=${personaId}`),
  uploadSource: (personaId, file) => {
    const form = new FormData();
    form.append("persona_id", String(personaId));
    form.append("file", file);
    return request("/sources/upload", { method: "POST", body: form });
  },
  addTextSource: (payload) =>
    request("/sources/text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  addYoutubeSource: (payload) =>
    request("/sources/youtube", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  deleteSource: (sourceId) =>
    request(`/sources/${sourceId}`, { method: "DELETE" }),

  getScripts: (personaId) => request(`/scripts?persona_id=${personaId}`),
  generateScript: (payload) =>
    request("/scripts/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  updateScript: (scriptId, payload) =>
    request(`/scripts/${scriptId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  refineScript: (scriptId, action) =>
    request(`/scripts/${scriptId}/refine`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action }),
    }),
  deleteScript: (scriptId) =>
    request(`/scripts/${scriptId}`, { method: "DELETE" }),

  getSettings: () => request("/settings"),
  updateSettings: (payload) =>
    request("/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};
