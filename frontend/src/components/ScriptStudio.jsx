import { useEffect, useState } from "react";
import {
  BookOpen,
  Check,
  Copy,
  Download,
  FileText,
  History,
  Save,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api } from "../api/client";

const FORMATS = ["YouTube Video", "Short / Reel", "Podcast", "Newsletter / Blog"];
const LENGTHS = ["Short", "Medium", "Long"];

export default function ScriptStudio({ persona, sources = [] }) {
  const [prompt, setPrompt] = useState("");
  const [format, setFormat] = useState("YouTube Video");
  const [length, setLength] = useState("Medium");
  const [selectedSourceIds, setSelectedSourceIds] = useState([]);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  const [scripts, setScripts] = useState([]);
  const [activeScript, setActiveScript] = useState(null);
  const [editTitle, setEditTitle] = useState("");
  const [editContent, setEditContent] = useState("");
  const [copied, setCopied] = useState(false);
  const [saving, setSaving] = useState(false);
  const [refining, setRefining] = useState("");
  const [showSources, setShowSources] = useState(true);

  useEffect(() => {
    setSelectedSourceIds(sources.map((s) => s.id));
  }, [sources]);

  useEffect(() => {
    if (!persona?.id) return;
    api
      .getScripts(persona.id)
      .then((list) => {
        setScripts(list);
        if (list.length > 0) {
          selectScript(list[0]);
        } else {
          setActiveScript(null);
          setEditTitle("");
          setEditContent("");
        }
      })
      .catch((err) => setError(err.message));
  }, [persona?.id]);

  function selectScript(script) {
    setActiveScript(script);
    setEditTitle(script.title);
    setEditContent(script.content);
  }

  function toggleSource(id) {
    setSelectedSourceIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  async function handleGenerate(e) {
    e.preventDefault();
    if (!prompt.trim() || !persona?.id) return;
    if (sources.length === 0) {
      setError("Please upload at least one reference in Reference Library before generating a script.");
      return;
    }
    if (selectedSourceIds.length === 0) {
      setError("Please select at least one reference from the list below to generate.");
      return;
    }
    setGenerating(true);
    setError("");
    try {
      const created = await api.generateScript({
        persona_id: persona.id,
        prompt: prompt.trim(),
        format,
        length,
        source_ids: selectedSourceIds,
      });
      setScripts((prev) => [created, ...prev]);
      selectScript(created);
      setPrompt("");
    } catch (err) {
      setError(err.message);
    } finally {
      setGenerating(false);
    }
  }

  async function handleSaveEdits() {
    if (!activeScript) return;
    setSaving(true);
    try {
      const updated = await api.updateScript(activeScript.id, {
        title: editTitle,
        content: editContent,
      });
      setScripts((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
      selectScript(updated);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleRefine(action) {
    if (!activeScript || refining) return;
    setRefining(action);
    setError("");
    try {
      const updated = await api.refineScript(activeScript.id, action);
      setScripts((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
      selectScript(updated);
    } catch (err) {
      setError(err.message);
    } finally {
      setRefining("");
    }
  }

  async function handleDelete(id) {
    try {
      await api.deleteScript(id);
      const next = scripts.filter((s) => s.id !== id);
      setScripts(next);
      if (activeScript?.id === id) {
        if (next.length > 0) selectScript(next[0]);
        else {
          setActiveScript(null);
          setEditTitle("");
          setEditContent("");
        }
      }
    } catch (err) {
      setError(err.message);
    }
  }

  function handleCopy() {
    if (!editContent) return;
    navigator.clipboard.writeText(editContent);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  function handleDownload() {
    if (!editContent) return;
    const blob = new Blob([editContent], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${(editTitle || "script").toLowerCase().replace(/[^a-z0-9]+/g, "-")}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const wordCount = editContent.trim() ? editContent.trim().split(/\s+/).length : 0;

  return (
    <div className="space-y-6">
      {/* Prompt Composer */}
      <form
        onSubmit={handleGenerate}
        className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
      >
        <div className="mb-3 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Generate New Script</h2>
            <p className="text-xs text-slate-500">
              Grounded in {selectedSourceIds.length} of {sources.length} reference{sources.length === 1 ? "" : "s"} &amp;{" "}
              <span className="font-medium text-indigo-600">{persona?.name}</span>&apos;s Style Memory
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={format}
              onChange={(e) => setFormat(e.target.value)}
              className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 focus:border-indigo-500 focus:outline-none"
            >
              {FORMATS.map((f) => (
                <option key={f} value={f}>
                  {f}
                </option>
              ))}
            </select>
            <select
              value={length}
              onChange={(e) => setLength(e.target.value)}
              className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 focus:border-indigo-500 focus:outline-none"
            >
              {LENGTHS.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex gap-3">
          <input
            type="text"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Enter a topic or idea (e.g., How AI agents automate creator workflows without losing authenticity)..."
            className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none"
          />
          <button
            type="submit"
            disabled={
              generating ||
              !prompt.trim() ||
              sources.length === 0 ||
              selectedSourceIds.length === 0
            }
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            {generating ? "Generating..." : "Generate"}
          </button>
        </div>

        {sources.length === 0 && (
          <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            Add at least one script, PDF, or video in the <strong>Reference Library</strong> before generating a script.
          </p>
        )}

        {/* Select Specific References */}
        {sources.length > 0 && (
          <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
            <span className="text-[11px] font-medium text-slate-500">Select References:</span>
            <button
              type="button"
              onClick={() =>
                setSelectedSourceIds(
                  selectedSourceIds.length === sources.length ? [] : sources.map((s) => s.id)
                )
              }
              className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition ${
                selectedSourceIds.length === sources.length
                  ? "bg-slate-800 text-white"
                  : "border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
              }`}
            >
              {selectedSourceIds.length === sources.length ? "All Selected" : "Select All"}
            </button>
            {sources.map((src) => {
              const selected = selectedSourceIds.includes(src.id);
              return (
                <button
                  key={src.id}
                  type="button"
                  onClick={() => toggleSource(src.id)}
                  className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium transition ${
                    selected
                      ? "border-indigo-300 bg-indigo-50 text-indigo-700"
                      : "border-slate-200 bg-white text-slate-500 hover:bg-slate-50"
                  }`}
                >
                  {selected && <Check className="h-3 w-3" />}
                  <span className="max-w-44 truncate">{src.filename}</span>
                </button>
              );
            })}
          </div>
        )}

        {error && (
          <p className="mt-3 rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</p>
        )}
      </form>

      {/* Workspace Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Editor */}
        <div className={showSources ? "lg:col-span-8" : "lg:col-span-12"}>
          <div className="rounded-2xl border border-slate-200 bg-white shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-5 py-3.5">
              <div className="flex flex-1 items-center gap-2">
                <FileText className="h-4 w-4 shrink-0 text-slate-400" />
                <input
                  type="text"
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  placeholder="Untitled Script"
                  disabled={!activeScript}
                  className="w-full bg-transparent text-sm font-semibold text-slate-900 focus:outline-none disabled:text-slate-400"
                />
              </div>

              <div className="flex items-center gap-1.5">
                <span className="mr-2 text-xs text-slate-400">{wordCount} words</span>
                <button
                  type="button"
                  onClick={handleSaveEdits}
                  disabled={!activeScript || saving}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                >
                  <Save className="h-3.5 w-3.5" />
                  {saving ? "Saving..." : "Save"}
                </button>
                <button
                  type="button"
                  onClick={handleCopy}
                  disabled={!editContent}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                >
                  {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                  {copied ? "Copied" : "Copy"}
                </button>
                <button
                  type="button"
                  onClick={handleDownload}
                  disabled={!editContent}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                >
                  <Download className="h-3.5 w-3.5" />
                  Export
                </button>
                <button
                  type="button"
                  onClick={() => setShowSources((v) => !v)}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium ${
                    showSources
                      ? "border-indigo-200 bg-indigo-50 text-indigo-700"
                      : "border-slate-200 text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  <BookOpen className="h-3.5 w-3.5" />
                  References
                </button>
              </div>
            </div>

            {activeScript ? (
              <>
                <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 bg-slate-50/50 px-5 py-2">
                  <span className="text-[11px] font-medium text-slate-400">Quick Refine:</span>
                  {[
                    { id: "punchier_hook", label: "Punchier Hook" },
                    { id: "shorten", label: "Shorten" },
                    { id: "conversational", label: "More Conversational" },
                  ].map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      disabled={Boolean(refining)}
                      onClick={() => handleRefine(item.id)}
                      className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700 disabled:opacity-50"
                    >
                      {refining === item.id ? "Refining..." : item.label}
                    </button>
                  ))}
                </div>
                <textarea
                  value={editContent}
                  onChange={(e) => setEditContent(e.target.value)}
                  rows={18}
                  className="w-full resize-y bg-white p-5 font-mono text-sm leading-relaxed text-slate-800 focus:outline-none"
                />
                {activeScript.style_notes?.similarity && (
                  <div className="space-y-4 rounded-b-2xl border-t border-slate-100 bg-slate-50/80 px-5 py-4 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-4">
                        <span className="text-slate-700">
                          Reference → Result Similarity:{" "}
                          <strong className="text-indigo-700">
                            {activeScript.style_notes.similarity.reference_similarity_pct}%
                          </strong>
                        </span>
                        <span className="text-slate-700">
                          Style Memory Match:{" "}
                          <strong className="text-emerald-700">
                            {activeScript.style_notes.similarity.style_match_pct}%
                          </strong>
                        </span>
                      </div>
                      <span className="text-[11px] text-slate-500">
                        Tone: {activeScript.style_notes.tone}
                      </span>
                    </div>

                    {/* What was taken from each reference */}
                    {activeScript.style_notes.similarity.per_reference?.length > 0 && (
                      <div className="space-y-2 border-t border-slate-200/70 pt-3">
                        <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                          Taken From References
                        </p>
                        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                          {activeScript.style_notes.similarity.per_reference.map((ref, idx) => (
                            <div
                              key={idx}
                              className="rounded-xl border border-slate-200/80 bg-white p-3"
                            >
                              <div className="mb-1 flex items-center justify-between gap-2">
                                <span className="truncate font-medium text-slate-800">
                                  {ref.filename}
                                </span>
                                <span className="shrink-0 rounded-full bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold text-indigo-700">
                                  {ref.similarity_pct}% sim
                                </span>
                              </div>
                              {ref.matched_excerpt && (
                                <p className="line-clamp-2 text-[11px] italic text-slate-600">
                                  &ldquo;{ref.matched_excerpt}&rdquo;
                                </p>
                              )}
                              {ref.matched_terms?.length > 0 && (
                                <div className="mt-2 flex flex-wrap gap-1">
                                  {ref.matched_terms.map((term) => (
                                    <span
                                      key={term}
                                      className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-700"
                                    >
                                      {term}
                                    </span>
                                  ))}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Style Memory Match Breakdown */}
                    {activeScript.style_notes.similarity.style_details && (
                      <div className="border-t border-slate-200/70 pt-3">
                        <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                          Memory Match Details
                        </p>
                        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-600">
                          <span>
                            Pacing:{" "}
                            <strong>
                              {activeScript.style_notes.similarity.style_details.generated_avg_sentence_len}
                            </strong>{" "}
                            words/sent (target:{" "}
                            {activeScript.style_notes.similarity.style_details.target_avg_sentence_len})
                          </span>
                          {activeScript.style_notes.similarity.style_details.matched_words?.length > 0 && (
                            <span className="flex flex-wrap items-center gap-1">
                              Matched creator words:
                              {activeScript.style_notes.similarity.style_details.matched_words.map((w) => (
                                <span
                                  key={w}
                                  className="rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] font-medium text-emerald-700"
                                >
                                  {w}
                                </span>
                              ))}
                            </span>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </>
            ) : (
              <div className="flex h-80 flex-col items-center justify-center px-6 text-center">
                <Sparkles className="mb-3 h-8 w-8 text-indigo-300" />
                <p className="text-sm font-medium text-slate-700">No script selected yet</p>
                <p className="mt-1 max-w-sm text-xs text-slate-500">
                  Enter a topic above to generate a script tailored to your writing style and grounded in your uploaded references.
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Grounded Sources & History */}
        {showSources && (
          <div className="space-y-4 lg:col-span-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="mb-3 flex items-center gap-2">
                <BookOpen className="h-4 w-4 text-indigo-600" />
                <h3 className="text-sm font-semibold text-slate-900">Grounded References</h3>
              </div>

              {activeScript?.citations?.length ? (
                <div className="space-y-2.5">
                  {activeScript.citations.map((c, idx) => (
                    <div
                      key={idx}
                      className="rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs"
                    >
                      <div className="mb-1 flex items-center justify-between gap-2">
                        <span className="truncate font-medium text-slate-800">{c.filename}</span>
                        <span className="shrink-0 rounded-full bg-indigo-50 px-2 py-0.5 text-[10px] font-medium text-indigo-700">
                          {c.result_similarity_pct !== undefined
                            ? `${c.result_similarity_pct}% result sim`
                            : `${Math.round((c.score || 0) * 100)}% match`}
                        </span>
                      </div>
                      <p className="line-clamp-3 leading-relaxed text-slate-600">{c.excerpt}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500">
                  {activeScript
                    ? "No reference chunks were retrieved for this draft. Upload files in the Reference Library for RAG grounding."
                    : "Retrieved reference excerpts will appear here once you generate a script."}
                </p>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="mb-3 flex items-center gap-2">
                <History className="h-4 w-4 text-slate-500" />
                <h3 className="text-sm font-semibold text-slate-900">Recent Scripts</h3>
              </div>

              {scripts.length === 0 ? (
                <p className="text-xs text-slate-500">Your generated scripts will be saved here.</p>
              ) : (
                <div className="max-h-64 space-y-1.5 overflow-y-auto pr-1">
                  {scripts.map((s) => (
                    <div
                      key={s.id}
                      onClick={() => selectScript(s)}
                      className={`group flex cursor-pointer items-center justify-between rounded-xl px-3 py-2 text-xs transition ${
                        activeScript?.id === s.id
                          ? "bg-indigo-50 text-indigo-900"
                          : "hover:bg-slate-50 text-slate-700"
                      }`}
                    >
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium">{s.title}</p>
                        <p className="text-[11px] text-slate-400">
                          {s.format} · {s.length}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDelete(s.id);
                        }}
                        className="ml-2 hidden rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 group-hover:block"
                        title="Delete script"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
