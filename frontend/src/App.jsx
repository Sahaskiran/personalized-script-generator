import { useCallback, useEffect, useState } from "react";
import {
  Dna,
  FolderOpen,
  PenTool,
  Plus,
  Settings,
  Sparkles,
} from "lucide-react";
import { api } from "./api/client";
import ScriptStudio from "./components/ScriptStudio";
import ReferenceLibrary from "./components/ReferenceLibrary";
import StyleProfile from "./components/StyleProfile";
import SettingsModal from "./components/SettingsModal";

const TABS = [
  { id: "studio", label: "Script Studio", icon: PenTool },
  { id: "library", label: "Reference Library", icon: FolderOpen },
  { id: "style", label: "Style Profile", icon: Dna },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("studio");
  const [personas, setPersonas] = useState([]);
  const [activePersonaId, setActivePersonaId] = useState(null);
  const [sources, setSources] = useState([]);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [providerLabel, setProviderLabel] = useState("demo");

  const [creatingPersona, setCreatingPersona] = useState(false);
  const [newPersonaName, setNewPersonaName] = useState("");
  const [backendError, setBackendError] = useState("");

  const loadPersonas = useCallback(async () => {
    try {
      const list = await api.getPersonas();
      setPersonas(list);
      setActivePersonaId((prev) => prev || list[0]?.id || null);
      setBackendError("");
    } catch (err) {
      setBackendError(err.message);
    }
  }, []);

  const loadSources = useCallback(async (personaId) => {
    if (!personaId) return;
    try {
      const list = await api.getSources(personaId);
      setSources(list);
    } catch (err) {
      setBackendError(err.message);
    }
  }, []);

  useEffect(() => {
    loadPersonas();
    api.getSettings().then((s) => setProviderLabel(s.provider)).catch(() => {});
  }, [loadPersonas]);

  useEffect(() => {
    if (activePersonaId) {
      loadSources(activePersonaId);
    }
  }, [activePersonaId, loadSources]);

  const activePersona = personas.find((p) => p.id === activePersonaId) || personas[0];

  async function handleCreatePersona(e) {
    e.preventDefault();
    if (!newPersonaName.trim()) return;
    const created = await api.createPersona({ name: newPersonaName.trim() });
    setNewPersonaName("");
    setCreatingPersona(false);
    await loadPersonas();
    setActivePersonaId(created.id);
  }

  async function handleSourcesOrPersonaChange() {
    await Promise.all([loadSources(activePersonaId), loadPersonas()]);
  }

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      {/* Clean Sidebar */}
      <aside className="flex w-64 shrink-0 flex-col border-r border-slate-200 bg-white px-4 py-6">
        <div className="mb-6 flex items-center gap-2.5 px-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-xs">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-slate-900">PersonaScript AI</h1>
            <p className="text-[11px] text-slate-400">Style &amp; Reference Studio</p>
          </div>
        </div>

        {/* Persona Selector */}
        <div className="mb-6 rounded-xl border border-slate-200 bg-slate-50/70 p-3">
          <div className="mb-1.5 flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Creator Persona
            </span>
            <button
              type="button"
              onClick={() => setCreatingPersona((v) => !v)}
              className="rounded p-0.5 text-slate-500 hover:bg-slate-200/70 hover:text-slate-800"
              title="New Persona"
            >
              <Plus className="h-3.5 w-3.5" />
            </button>
          </div>

          <select
            value={activePersonaId || ""}
            onChange={(e) => setActivePersonaId(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800 focus:border-indigo-500 focus:outline-none"
          >
            {personas.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>

          {creatingPersona && (
            <form onSubmit={handleCreatePersona} className="mt-2 flex gap-1.5">
              <input
                type="text"
                value={newPersonaName}
                onChange={(e) => setNewPersonaName(e.target.value)}
                placeholder="Persona name..."
                className="min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs focus:border-indigo-500 focus:outline-none"
              />
              <button
                type="submit"
                className="rounded-lg bg-indigo-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-indigo-700"
              >
                Add
              </button>
            </form>
          )}
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1">
          {TABS.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-xs font-medium transition ${
                  active
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-600 hover:bg-slate-100/80 hover:text-slate-900"
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4" />
                  {tab.label}
                </span>
                {tab.id === "library" && (
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] text-slate-600">
                    {sources.length}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Settings Footer */}
        <div className="border-t border-slate-100 pt-4">
          <button
            type="button"
            onClick={() => setSettingsOpen(true)}
            className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100"
          >
            <span className="flex items-center gap-2">
              <Settings className="h-4 w-4" />
              LLM Settings
            </span>
            <span className="rounded-md bg-slate-100 px-1.5 py-0.5 text-[10px] uppercase text-slate-500">
              {providerLabel}
            </span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-y-auto px-6 py-8 lg:px-10">
        <div className="mx-auto max-w-6xl">
          {backendError && (
            <div className="mb-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-800">
              Backend connection notice: {backendError}
            </div>
          )}

          {activeTab === "studio" && (
            <ScriptStudio persona={activePersona} sources={sources} />
          )}
          {activeTab === "library" && (
            <ReferenceLibrary
              personaId={activePersona?.id}
              sources={sources}
              onSourcesChange={handleSourcesOrPersonaChange}
            />
          )}
          {activeTab === "style" && (
            <StyleProfile
              persona={activePersona}
              onPersonaUpdated={handleSourcesOrPersonaChange}
            />
          )}
        </div>
      </main>

      <SettingsModal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        onSaved={(cfg) => setProviderLabel(cfg.provider)}
      />
    </div>
  );
}
