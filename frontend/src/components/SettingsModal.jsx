import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { api } from "../api/client";

const PROVIDERS = [
  { id: "demo", name: "Local Demo Mode (No API key needed)", defaultModel: "local-style-engine" },
  { id: "openai", name: "OpenAI (GPT-4o / GPT-4o-mini)", defaultModel: "gpt-4o-mini" },
  { id: "gemini", name: "Google Gemini", defaultModel: "gemini-2.0-flash" },
  { id: "ollama", name: "Ollama (Local LLM)", defaultModel: "llama3.2" },
];

export default function SettingsModal({ open, onClose, onSaved }) {
  const [provider, setProvider] = useState("demo");
  const [model, setModel] = useState("local-style-engine");
  const [apiKey, setApiKey] = useState("");
  const [ollamaUrl, setOllamaUrl] = useState("http://localhost:11434");
  const [hasKey, setHasKey] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open) return;
    api.getSettings().then((cfg) => {
      setProvider(cfg.provider || "demo");
      setModel(cfg.model || "local-style-engine");
      setOllamaUrl(cfg.ollama_url || "http://localhost:11434");
      setHasKey(cfg.has_api_key);
      setApiKey("");
    });
  }, [open]);

  if (!open) return null;

  function handleProviderChange(nextId) {
    setProvider(nextId);
    const found = PROVIDERS.find((p) => p.id === nextId);
    if (found) setModel(found.defaultModel);
  }

  async function handleSave(e) {
    e.preventDefault();
    setSaving(true);
    try {
      const saved = await api.updateSettings({
        provider,
        model,
        api_key: apiKey,
        ollama_url: ollamaUrl,
      });
      onSaved?.(saved);
      onClose();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-900">LLM Provider Settings</h2>
            <p className="text-xs text-slate-500">Choose how PersonaScript AI generates scripts</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Provider</label>
            <select
              value={provider}
              onChange={(e) => handleProviderChange(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none"
            >
              {PROVIDERS.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>

          {provider !== "demo" && (
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Model Name</label>
              <input
                type="text"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none"
              />
            </div>
          )}

          {(provider === "openai" || provider === "gemini") && (
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                API Key {hasKey && <span className="text-emerald-600">(Saved)</span>}
              </label>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder={hasKey ? "Leave blank to keep saved key" : "Paste your API key"}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none"
              />
            </div>
          )}

          {provider === "ollama" && (
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Ollama Base URL</label>
              <input
                type="text"
                value={ollamaUrl}
                onChange={(e) => setOllamaUrl(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none"
              />
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl px-4 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save Settings"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
