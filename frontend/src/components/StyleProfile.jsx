import { useState } from "react";
import { Plus, RefreshCw, Sparkles, X } from "lucide-react";
import { api } from "../api/client";

export default function StyleProfile({ persona, onPersonaUpdated }) {
  const [newRule, setNewRule] = useState("");
  const [saving, setSaving] = useState(false);

  const profile = persona?.style_profile || {};
  const rules = persona?.custom_rules || [];
  const metrics = profile.metrics || {};

  async function handleAddRule(e) {
    e.preventDefault();
    if (!newRule.trim() || !persona?.id) return;
    setSaving(true);
    try {
      await api.updateCustomRules(persona.id, [...rules, newRule.trim()]);
      setNewRule("");
      await onPersonaUpdated();
    } finally {
      setSaving(false);
    }
  }

  async function handleRemoveRule(index) {
    setSaving(true);
    try {
      const next = rules.filter((_, i) => i !== index);
      await api.updateCustomRules(persona.id, next);
      await onPersonaUpdated();
    } finally {
      setSaving(false);
    }
  }

  async function handleReanalyze() {
    if (!persona?.id) return;
    setSaving(true);
    try {
      await api.reanalyzePersona(persona.id);
      await onPersonaUpdated();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      {/* Voice Summary Card */}
      <div className="rounded-2xl border border-indigo-100 bg-gradient-to-br from-indigo-50/80 to-white p-6 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
              <Sparkles className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Style Memory — {persona?.name}
              </h2>
              <p className="text-xs text-slate-500">
                Learned automatically from your uploaded scripts, documents, and transcripts
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleReanalyze}
            disabled={saving}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${saving ? "animate-spin" : ""}`} />
            Refresh Analysis
          </button>
        </div>

        <p className="mt-4 rounded-xl border border-indigo-100/80 bg-white/80 p-4 text-sm leading-relaxed text-slate-700">
          {profile.style_summary || "Upload references in the Reference Library to build your Style Memory."}
        </p>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard
          label="Inferred Tone"
          value={profile.inferred_tone || "—"}
        />
        <MetricCard
          label="Sentence Pacing"
          value={profile.sentence_pacing || "—"}
          sub={profile.avg_sentence_length ? `${profile.avg_sentence_length} words / sentence` : ""}
        />
        <MetricCard
          label="Vocabulary Richness"
          value={profile.vocabulary_richness ? `${profile.vocabulary_richness} / 100` : "—"}
          sub={profile.total_words ? `${profile.total_words.toLocaleString()} words analyzed` : ""}
        />
        <MetricCard
          label="Opening / Hook Style"
          value={profile.hook_style || "—"}
        />
      </div>

      {/* Vocabulary & Engagement */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <h3 className="text-sm font-semibold text-slate-900">Signature Phrases &amp; Vocabulary</h3>
          <p className="mt-0.5 text-xs text-slate-500">Recurring expressions that define your voice</p>

          <div className="mt-4 space-y-4">
            <div>
              <p className="mb-2 text-xs font-medium text-slate-600">Signature Phrases</p>
              <div className="flex flex-wrap gap-2">
                {profile.signature_phrases?.length ? (
                  profile.signature_phrases.map((p) => (
                    <span
                      key={p}
                      className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700"
                    >
                      &ldquo;{p}&rdquo;
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-400">No phrases detected yet</span>
                )}
              </div>
            </div>

            <div>
              <p className="mb-2 text-xs font-medium text-slate-600">Frequent Words</p>
              <div className="flex flex-wrap gap-1.5">
                {profile.top_words?.length ? (
                  profile.top_words.map((item) => (
                    <span
                      key={item.word}
                      className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-700"
                    >
                      {item.word} <span className="text-slate-400">({item.count})</span>
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-400">No vocabulary data yet</span>
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <h3 className="text-sm font-semibold text-slate-900">Engagement &amp; Voice Cadence</h3>
          <p className="mt-0.5 text-xs text-slate-500">Stylometric signals captured from your content</p>

          <div className="mt-4 space-y-3.5">
            <ProgressRow label="Direct Audience Address (you / your)" value={metrics.direct_address_rate || 0} max={10} />
            <ProgressRow label="Conversational Contractions" value={metrics.contraction_rate || 0} max={10} />
            <ProgressRow label="First-Person Storytelling (I / we)" value={metrics.first_person_rate || 0} max={10} />
            <ProgressRow label="Question Frequency" value={metrics.question_rate || 0} max={40} />
          </div>
        </div>
      </div>

      {/* Captured Voice Excerpts (Few-Shot Style Memory) */}
      {profile.style_examples?.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <h3 className="text-sm font-semibold text-slate-900">Captured Voice Excerpts</h3>
          <p className="mt-0.5 text-xs text-slate-500">
            Representative openings used as few-shot style references during script generation
          </p>
          <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
            {profile.style_examples.map((ex, idx) => (
              <blockquote
                key={idx}
                className="rounded-xl border border-slate-100 bg-slate-50 p-3.5 text-xs italic leading-relaxed text-slate-700"
              >
                &ldquo;{ex}&rdquo;
              </blockquote>
            ))}
          </div>
        </div>
      )}

      {/* Custom Style Rules */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <h3 className="text-sm font-semibold text-slate-900">Custom Style Rules</h3>
        <p className="mt-0.5 text-xs text-slate-500">
          Add explicit preferences for the AI agent to follow alongside your learned Style Memory.
        </p>

        <form onSubmit={handleAddRule} className="mt-4 flex gap-2">
          <input
            type="text"
            value={newRule}
            onChange={(e) => setNewRule(e.target.value)}
            placeholder='e.g., "Always open with a relatable real-world problem" or "Avoid corporate jargon"'
            className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none"
          />
          <button
            type="submit"
            disabled={!newRule.trim() || saving}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Rule
          </button>
        </form>

        <div className="mt-3 flex flex-wrap gap-2">
          {rules.map((rule, idx) => (
            <span
              key={idx}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-700"
            >
              {rule}
              <button
                type="button"
                onClick={() => handleRemoveRule(idx)}
                className="text-slate-400 hover:text-rose-600"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

function MetricCard({ label, value, sub }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
      <p className="text-xs font-medium text-slate-500">{label}</p>
      <p className="mt-1.5 text-sm font-semibold text-slate-900">{value}</p>
      {sub && <p className="mt-1 text-[11px] text-slate-400">{sub}</p>}
    </div>
  );
}

function ProgressRow({ label, value, max }) {
  const pct = Math.min(100, Math.round((value / max) * 100));
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs">
        <span className="text-slate-600">{label}</span>
        <span className="font-medium text-slate-800">{value}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-slate-100">
        <div
          className="h-full rounded-full bg-indigo-600 transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
