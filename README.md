# PersonaScript AI

**Personalized AI Agent for Reference-Grounded Script Generation Using Creator-Specific Writing Styles**

## Features
- **Reference Library (Knowledge Memory)**: Upload previous scripts, `.txt`/`.md` files, `.pdf` documents, or video/audio files (`.mp4`, `.mov`, `.mp3`, `.wav` — automatically transcribed via **FFmpeg + Whisper**).
- **Style Memory**: Analyzes uploaded content to learn your tone, sentence pacing, vocabulary richness, signature phrases, and hook style, plus supports custom style rules.
- **Script Studio**: Generates original scripts grounded in your Knowledge Memory (RAG) and written in your Style Memory voice, with editable output, citations, and `.md` export.
- **Flexible LLM Providers**: Supports **OpenAI**, **Google Gemini**, **Ollama (local)**, and a built-in **Local Demo Mode** out of the box.

## Running Locally

### 1. Backend (FastAPI)
```powershell
backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

### 2. Frontend (React + Vite)
```powershell
npm --prefix frontend run dev
```

Open `http://localhost:5173` in your browser.
