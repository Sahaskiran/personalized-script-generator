import { useRef, useState } from "react";
import {
  FileText,
  Film,
  Link2,
  Loader2,
  Music,
  Plus,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { api } from "../api/client";

const TYPE_BADGE = {
  script: "bg-indigo-50 text-indigo-700",
  pdf: "bg-rose-50 text-rose-700",
  docx: "bg-blue-50 text-blue-700",
  video: "bg-amber-50 text-amber-700",
  audio: "bg-purple-50 text-purple-700",
  text: "bg-slate-100 text-slate-700",
};

export default function ReferenceLibrary({ personaId, sources, onSourcesChange }) {
  const fileInputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadLabel, setUploadLabel] = useState("");
  const [error, setError] = useState("");

  const [showPaste, setShowPaste] = useState(false);
  const [pasteTitle, setPasteTitle] = useState("");
  const [pasteContent, setPasteContent] = useState("");

  const [showYoutube, setShowYoutube] = useState(false);
  const [youtubeUrl, setYoutubeUrl] = useState("");

  async function handleFiles(fileList) {
    const files = Array.from(fileList || []);
    if (!files.length || !personaId) return;

    setUploading(true);
    setError("");
    try {
      for (const file of files) {
        const isMedia = /\.(mp4|mov|mkv|webm|avi|mp3|wav|m4a)$/i.test(file.name);
        setUploadLabel(
          isMedia
            ? `Extracting audio & transcribing "${file.name}" with Whisper...`
            : `Indexing "${file.name}" into Knowledge & Style Memory...`
        );
        await api.uploadSource(personaId, file);
      }
      await onSourcesChange();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
      setUploadLabel("");
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handlePasteSubmit(e) {
    e.preventDefault();
    if (!pasteTitle.trim() || !pasteContent.trim()) return;
    setUploading(true);
    setError("");
    setUploadLabel("Indexing pasted script...");
    try {
      await api.addTextSource({
        persona_id: personaId,
        title: pasteTitle.trim(),
        content: pasteContent.trim(),
        source_type: "script",
      });
      setPasteTitle("");
      setPasteContent("");
      setShowPaste(false);
      await onSourcesChange();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
      setUploadLabel("");
    }
  }

  async function handleYoutubeSubmit(e) {
    e.preventDefault();
    if (!youtubeUrl.trim()) return;
    setUploading(true);
    setError("");
    setUploadLabel("Fetching YouTube transcript (or transcribing audio with Whisper)...");
    try {
      await api.addYoutubeSource({
        persona_id: personaId,
        url: youtubeUrl.trim(),
      });
      setYoutubeUrl("");
      setShowYoutube(false);
      await onSourcesChange();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
      setUploadLabel("");
    }
  }

  async function handleDelete(sourceId) {
    try {
      await api.deleteSource(sourceId);
      await onSourcesChange();
    } catch (err) {
      setError(err.message);
    }
  }

  function renderIcon(type) {
    if (type === "video") return <Film className="h-4 w-4 text-amber-600" />;
    if (type === "audio") return <Music className="h-4 w-4 text-purple-600" />;
    return <FileText className="h-4 w-4 text-indigo-600" />;
  }

  return (
    <div className="space-y-6">
      {/* Upload Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`rounded-2xl border-2 border-dashed bg-white p-8 text-center transition ${
          dragging ? "border-indigo-500 bg-indigo-50/40" : "border-slate-200"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".txt,.md,.pdf,.docx,.mp4,.mov,.mkv,.webm,.mp3,.wav,.m4a"
          onChange={(e) => handleFiles(e.target.files)}
          className="hidden"
        />

        {uploading ? (
          <div className="flex flex-col items-center py-2">
            <Loader2 className="mb-3 h-8 w-8 animate-spin text-indigo-600" />
            <p className="text-sm font-medium text-slate-800">{uploadLabel}</p>
            <p className="mt-1 text-xs text-slate-500">This may take a moment for video/audio files.</p>
          </div>
        ) : (
          <div className="flex flex-col items-center">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
              <UploadCloud className="h-6 w-6" />
            </div>
            <h2 className="text-base font-semibold text-slate-900">Upload Reference Materials</h2>
            <p className="mt-1 max-w-md text-xs text-slate-500">
              Drop previous scripts, PDFs, Word docs (.docx), text files, or videos (.mp4, .mov, .mp3, .wav). Videos are automatically transcribed with Whisper.
            </p>
            <div className="mt-4 flex flex-wrap items-center justify-center gap-2.5">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-700"
              >
                Choose Files
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowPaste((v) => !v);
                  setShowYoutube(false);
                }}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <Plus className="h-3.5 w-3.5" />
                Paste Script / Text
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowYoutube((v) => !v);
                  setShowPaste(false);
                }}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <Link2 className="h-3.5 w-3.5" />
                YouTube URL
              </button>
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      {/* Optional YouTube URL Form */}
      {showYoutube && (
        <form
          onSubmit={handleYoutubeSubmit}
          className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
        >
          <h3 className="text-sm font-semibold text-slate-900">Import from YouTube Video URL</h3>
          <p className="text-xs text-slate-500">
            Paste any YouTube video link to extract its transcript into Knowledge &amp; Style Memory.
          </p>
          <div className="flex gap-2">
            <input
              type="url"
              value={youtubeUrl}
              onChange={(e) => setYoutubeUrl(e.target.value)}
              placeholder="https://www.youtube.com/watch?v=..."
              className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none"
            />
            <button
              type="button"
              onClick={() => setShowYoutube(false)}
              className="rounded-xl px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!youtubeUrl.trim() || uploading}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              Import Video
            </button>
          </div>
        </form>
      )}

      {/* Optional Paste Script Form */}
      {showPaste && (
        <form
          onSubmit={handlePasteSubmit}
          className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
        >
          <h3 className="text-sm font-semibold text-slate-900">Paste Previous Script or Notes</h3>
          <input
            type="text"
            value={pasteTitle}
            onChange={(e) => setPasteTitle(e.target.value)}
            placeholder="Title (e.g., My AI Productivity Video Script)"
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none"
          />
          <textarea
            value={pasteContent}
            onChange={(e) => setPasteContent(e.target.value)}
            rows={6}
            placeholder="Paste your script or reference text here..."
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowPaste(false)}
              className="rounded-lg px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!pasteTitle.trim() || !pasteContent.trim() || uploading}
              className="rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              Save to Memory
            </button>
          </div>
        </form>
      )}

      {/* Indexed Knowledge Memory List */}
      <div className="rounded-2xl border border-slate-200 bg-white shadow-xs">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
          <h3 className="text-sm font-semibold text-slate-900">
            Knowledge Memory ({sources.length})
          </h3>
          <span className="text-xs text-slate-400">Indexed for RAG retrieval &amp; style learning</span>
        </div>

        {sources.length === 0 ? (
          <div className="px-6 py-12 text-center text-xs text-slate-500">
            No reference materials uploaded yet. Add at least one script, PDF, or video to train your persona.
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {sources.map((src) => (
              <div key={src.id} className="flex items-start justify-between gap-4 px-5 py-4">
                <div className="flex min-w-0 flex-1 items-start gap-3">
                  <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-50">
                    {renderIcon(src.source_type)}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="truncate text-sm font-medium text-slate-900">{src.filename}</p>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-medium uppercase ${
                          TYPE_BADGE[src.source_type] || TYPE_BADGE.text
                        }`}
                      >
                        {src.source_type}
                      </span>
                    </div>
                    <p className="mt-1 line-clamp-2 text-xs text-slate-500">{src.preview}</p>
                    <p className="mt-1.5 text-[11px] text-slate-400">
                      {src.word_count.toLocaleString()} words · {src.chunk_count} memory chunks
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => handleDelete(src.id)}
                  className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                  title="Remove from Knowledge Memory"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
