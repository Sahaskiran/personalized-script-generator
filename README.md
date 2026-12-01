# PersonaScript AI

**Personalized AI Agent for Reference-Grounded Script Generation Using Creator-Specific Writing Styles**

PersonaScript AI is a full-stack web application that helps content creators, writers, and freelancers generate original scripts in their own unique voice—grounded directly in their uploaded reference materials.

Instead of producing generic AI text from scratch, PersonaScript AI maintains two specialized memories for each creator persona:
- **Style Memory**: Learns the creator's tone, sentence pacing, vocabulary richness, signature phrases, hook style, and representative few-shot voice excerpts.
- **Knowledge Memory**: Indexes uploaded scripts, `.txt`/`.md` notes, `.pdf` documents, local audio/video files, and **YouTube video URLs** into searchable chunks for Retrieval-Augmented Generation (RAG).

---

## Key Features

### 1. Reference Library (Knowledge Memory)
- **Multi-Format Ingestion**: Upload previous scripts, `.txt`/`.md` files, `.pdf` documents (`pypdf`), or local video/audio files (`.mp4`, `.mov`, `.mp3`, `.wav`).
- **Automatic Video Transcription**: Extracts audio from uploaded videos using **FFmpeg** and transcribes speech to text using **Whisper** (`faster-whisper`).
- **YouTube URL Import**: Paste any YouTube link to fetch its caption track (`youtube-transcript-api`) or fall back to `yt-dlp` + Whisper transcription.
- **Direct Script Pasting**: Paste previous scripts or notes directly into the library.

### 2. Style Profile (Style Memory)
- **Stylometric Analysis**: Automatically computes inferred tone, average sentence length & pacing, vocabulary richness, frequent words, signature phrases, and engagement cadence (questions, contractions, direct address, first-person storytelling).
- **Captured Voice Excerpts**: Saves representative opening lines as few-shot style examples.
- **Custom Style Rules**: Add explicit writing rules (e.g., *"Always open with a relatable real-world problem"*).
- **Multi-Persona Support**: Create and switch between different creator personas.

### 3. Script Studio (Reference-Grounded Generation)
- **Reference-Required Guardrail**: Prevents ungrounded generation until at least one reference is uploaded and selected.
- **Selective Reference Picking**: Choose specific references (or all) to ground each new script.
- **Format & Length Controls**: Generate scripts tailored for **YouTube Video**, **Short / Reel**, **Podcast**, or **Newsletter / Blog** in **Short**, **Medium**, or **Long** lengths.
- **Hybrid RAG Retrieval**: Combines TF-IDF lexical matching with Latent Semantic Analysis (`TruncatedSVD`) to retrieve relevant reference chunks.
- **Quick Refine Toolbar**: One-click **Punchier Hook**, **Shorten**, and **More Conversational** refinements.
- **Transparency & Grounding Metrics**: Displays **Reference → Result Similarity (%)**, **Style Memory Match (%)**, exact **matched key terms & excerpts** taken from each reference, and pacing comparison at the bottom of every generated script.
- **Flexible LLM Providers**: Configure **OpenAI**, **Google Gemini**, **Ollama (local)**, or use the built-in **Local Demo Mode** with zero API keys.

---

## Tech Stack

- **Backend**: Python 3.12, FastAPI, Uvicorn, SQLite, `pypdf`, `scikit-learn` (TF-IDF + `TruncatedSVD`), `faster-whisper`, `youtube-transcript-api`, `yt-dlp`, FFmpeg
- **Frontend**: React 18, Vite 6, Tailwind CSS v4, Lucide Icons

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point & LLM settings routes
│   │   ├── config.py                # Paths & provider defaults
│   │   ├── database.py              # SQLite schema (personas, sources, chunks, scripts)
│   │   ├── routers/
│   │   │   ├── personas.py          # Persona & Style Memory endpoints
│   │   │   ├── sources.py           # File, text, & YouTube URL ingestion endpoints
│   │   │   └── scripts.py           # RAG generation, refinement, & CRUD endpoints
│   │   └── services/
│   │       ├── ingestion.py         # PDF, text, FFmpeg+Whisper, & YouTube pipeline
│   │       ├── style_memory.py      # Stylometric NLP & voice excerpt extractor
│   │       ├── knowledge_memory.py  # Chunking, hybrid RAG, & similarity scoring
│   │       └── generator.py         # Script generation & refinement agent
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.jsx                  # Sidebar navigation & persona switcher
    │   ├── api/client.js            # REST API client
    │   └── components/
    │       ├── ScriptStudio.jsx     # Composer, editor, Quick Refine, & similarity breakdown
    │       ├── ReferenceLibrary.jsx # Drag-and-drop uploader, paste, & YouTube import
    │       ├── StyleProfile.jsx     # Style Memory dashboard & custom rules
    │       └── SettingsModal.jsx    # OpenAI / Gemini / Ollama / Demo settings
    └── package.json
```

---

## Running Locally

### Prerequisites
- **Python 3.12+**
- **Node.js 18+**
- **FFmpeg** installed and available on `PATH` (for video/audio processing)

### 1. Backend Setup
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\pip install -r backend\requirements.txt
backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

### 2. Frontend Setup
```powershell
npm --prefix frontend install
npm --prefix frontend run dev
```

Open **http://localhost:5173** in your browser.
