"""Ingestion service for scripts, text files, PDFs, and video/audio via FFmpeg + Whisper."""

import os
from pathlib import Path
import re
import subprocess
import uuid
from pypdf import PdfReader

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from ..config import LLMSettings, UPLOADS_DIR

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".srt", ".vtt"}
PDF_EXTENSIONS = {".pdf"}
DOCX_EXTENSIONS = {".docx"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"}

_whisper_model = None


def detect_source_type(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext in PDF_EXTENSIONS:
        return "pdf"
    if ext in DOCX_EXTENSIONS:
        return "docx"
    if ext in VIDEO_EXTENSIONS:
        return "video"
    if ext in AUDIO_EXTENSIONS:
        return "audio"
    if ext in TEXT_EXTENSIONS:
        return "script" if "script" in filename.lower() else "text"
    return "text"


def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel

        _whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
    return _whisper_model


def extract_text_from_pdf(file_path: Path) -> str:
    reader = PdfReader(str(file_path))
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text.strip())
    return "\n\n".join(pages)


def extract_text_from_docx(file_path: Path) -> str:
    from docx import Document

    doc = Document(str(file_path))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    return "\n\n".join(paragraphs)


def extract_text_from_file(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8", errors="ignore").strip()


def extract_audio_from_video(video_path: Path, audio_path: Path) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg audio extraction failed: {result.stderr[-400:]}")


def transcribe_audio_whisper(audio_path: Path, llm_settings: LLMSettings | None = None) -> str:
    """Transcribe audio to text using local faster-whisper (or OpenAI Whisper API if configured)."""
    try:
        model = _get_whisper_model()
        segments, _ = model.transcribe(str(audio_path), beam_size=5)
        transcript = " ".join(seg.text.strip() for seg in segments if seg.text.strip())
        if transcript:
            return transcript
    except Exception as local_err:
        if llm_settings and llm_settings.provider == "openai" and llm_settings.api_key:
            import httpx

            with open(audio_path, "rb") as f:
                resp = httpx.post(
                    "https://api.openai.com/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {llm_settings.api_key}"},
                    files={"file": (audio_path.name, f, "audio/wav")},
                    data={"model": "whisper-1"},
                    timeout=120.0,
                )
            resp.raise_for_status()
            return resp.json().get("text", "").strip()
        raise RuntimeError(f"Whisper transcription failed: {local_err}") from local_err

    return ""


def process_uploaded_file(file_path: Path, filename: str, llm_settings: LLMSettings | None = None) -> tuple[str, str]:
    """Return (source_type, extracted_text) for any supported upload."""
    source_type = detect_source_type(filename)

    if source_type == "pdf":
        text = extract_text_from_pdf(file_path)
    elif source_type == "docx":
        text = extract_text_from_docx(file_path)
    elif source_type == "video":
        audio_path = file_path.with_suffix(".wav")
        try:
            extract_audio_from_video(file_path, audio_path)
            text = transcribe_audio_whisper(audio_path, llm_settings)
        finally:
            if audio_path.exists():
                audio_path.unlink(missing_ok=True)
    elif source_type == "audio":
        text = transcribe_audio_whisper(file_path, llm_settings)
    else:
        text = extract_text_from_file(file_path)

    if not text.strip():
        raise ValueError("No readable text could be extracted from this file.")

    return source_type, text.strip()


def extract_youtube_video_id(url: str) -> str | None:
    patterns = [
        r"(?:v=|\/v\/|youtu\.be\/|\/embed\/|\/shorts\/)([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def process_youtube_url(url: str, llm_settings: LLMSettings | None = None) -> tuple[str, str]:
    """Fetch a YouTube video's title and transcript (captions first, yt-dlp + Whisper fallback)."""
    video_id = extract_youtube_video_id(url)
    if not video_id:
        raise ValueError("Invalid YouTube URL. Please paste a valid youtube.com or youtu.be link.")

    title = f"YouTube Video ({video_id})"
    # Try fetching video title via yt-dlp metadata (non-fatal)
    try:
        import yt_dlp

        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True}) as ydl:
            info = ydl.extract_info(url, download=False)
            if info and info.get("title"):
                title = info["title"].strip()
    except Exception:
        pass

    # 1. Fast path: YouTube captions / transcript (any available language, preferring English)
    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        ytt = YouTubeTranscriptApi()
        transcript_text = ""
        if hasattr(ytt, "list"):
            transcript_list = ytt.list(video_id)
            chosen = None
            try:
                chosen = transcript_list.find_transcript(["en", "en-US", "en-GB"])
            except Exception:
                for t in transcript_list:
                    chosen = t
                    break
            if chosen is not None:
                fetched = chosen.fetch()
                transcript_text = " ".join(
                    (seg.text if hasattr(seg, "text") else seg.get("text", "")).strip()
                    for seg in fetched
                )
        elif hasattr(YouTubeTranscriptApi, "get_transcript"):
            segments = YouTubeTranscriptApi.get_transcript(video_id)
            transcript_text = " ".join(seg.get("text", "").strip() for seg in segments if seg.get("text"))

        if transcript_text.strip():
            return title, transcript_text.strip()
    except Exception:
        pass

    # 2. Fallback: Download audio with yt-dlp and transcribe with Whisper
    temp_stem = UPLOADS_DIR / f"yt_{uuid.uuid4().hex[:8]}"
    audio_path = Path(f"{temp_stem}.wav")
    try:
        import yt_dlp

        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": str(temp_stem) + ".%(ext)s",
            "quiet": True,
            "no_warnings": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "wav",
                    "preferredquality": "192",
                }
            ],
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        if not audio_path.exists():
            raise RuntimeError("Audio download did not produce a WAV file.")

        transcript = transcribe_audio_whisper(audio_path, llm_settings)
        if not transcript.strip():
            raise ValueError("Whisper returned an empty transcript for this YouTube video.")
        return title, transcript.strip()
    except Exception as exc:
        raise RuntimeError(f"Could not extract transcript from YouTube URL: {exc}") from exc
    finally:
        for leftover in UPLOADS_DIR.glob(f"{temp_stem.name}*"):
            leftover.unlink(missing_ok=True)
