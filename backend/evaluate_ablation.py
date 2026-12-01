"""Ablation evaluation script for PersonaScript AI (IEEE paper benchmarks)."""

import asyncio
import csv
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.config import LLMSettings
from app.services.generator import generate_script
from app.services.knowledge_memory import chunk_text, compute_result_similarity
from app.services.style_memory import analyze_writing_style

REFERENCE_DOCS = [
    {
        "filename": "creator_workflow_script.txt",
        "source_type": "script",
        "text": (
            "Have you ever spent hours staring at a blank screen before hitting record? "
            "Most creators burn out because they start every script from zero. "
            "In my workflow, I capture ideas daily, group them by audience problem, and keep sentences punchy. "
            "When you ground your script in past notes, you stay consistent and save half your editing time."
        ),
    },
    {
        "filename": "retention_playbook.txt",
        "source_type": "text",
        "text": (
            "Strong video retention starts in the first five seconds with a relatable mistake. "
            "Avoid textbook explanations; talk like you are helping a friend over coffee. "
            "Back up every claim with one real example from your own projects, then close with a single clear action."
        ),
    },
]

TEST_TOPICS = [
    "How creators can avoid burnout with a repeatable writing system",
    "Structuring a 5-second YouTube hook without clickbait",
    "Turning rough daily notes into high-retention video scripts",
    "Why conversational pacing beats textbook explanations on camera",
    "Using past project examples to build audience trust",
]


def _retrieve_from_memory(chunks: list[dict], query: str, top_k: int = 4) -> list[dict]:
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    corpus = [c["content"] for c in chunks]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    mat = vec.fit_transform(corpus + [query])
    lex = cosine_similarity(mat[-1], mat[:-1]).flatten()

    scores = lex
    if len(corpus) >= 3 and mat.shape[1] >= 4:
        n_comp = min(8, len(corpus) - 1, mat.shape[1] - 1)
        if n_comp >= 2:
            lsa = TruncatedSVD(n_components=n_comp, random_state=42).fit_transform(mat)
            lsa_scores = cosine_similarity(lsa[-1:], lsa[:-1]).flatten()
            scores = 0.65 * lex + 0.35 * lsa_scores

    ranked = scores.argsort()[::-1][:top_k]
    return [{**chunks[int(i)], "score": round(float(scores[int(i)]), 3)} for i in ranked]


def _avg_sent_len(text: str) -> float:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.split()) >= 2]
    return round(sum(len(s.split()) for s in sents) / max(len(sents), 1), 1)


async def run_evaluation() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)

    full_style = analyze_writing_style([d["text"] for d in REFERENCE_DOCS], custom_rules=["Keep hooks punchy"])
    empty_style = analyze_writing_style([])

    all_chunks = []
    for idx, doc in enumerate(REFERENCE_DOCS, start=1):
        for c_idx, ch in enumerate(chunk_text(doc["text"], chunk_size=350, overlap=50)):
            all_chunks.append(
                {
                    "chunk_id": len(all_chunks) + 1,
                    "source_id": idx,
                    "filename": doc["filename"],
                    "source_type": doc["source_type"],
                    "chunk_index": c_idx,
                    "content": ch,
                }
            )

    llm_settings = LLMSettings(provider="demo")
    configs = [
        ("Baseline (No Memory)", False, False),
        ("Knowledge-Only (RAG)", False, True),
        ("Style-Only", True, False),
        ("PersonaScript AI (Full)", True, True),
    ]

    rows = []
    summary = {name: {"ref_sim": [], "style_match": [], "len_err": [], "ms": []} for name, _, _ in configs}
    target_len = float(full_style["avg_sentence_length"])

    for topic in TEST_TOPICS:
        retrieved = _retrieve_from_memory(all_chunks, topic, top_k=4)
        for name, use_style, use_rag in configs:
            style_arg = full_style if use_style else empty_style
            chunks_arg = retrieved if use_rag else []
            rules_arg = ["Keep hooks punchy"] if use_style else []

            t0 = time.perf_counter()
            _, content = await generate_script(
                topic=topic,
                script_format="YouTube Video",
                length="Medium",
                style_profile=style_arg,
                custom_rules=rules_arg,
                chunks=chunks_arg,
                llm_settings=llm_settings,
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

            # Evaluate against full ground-truth references and creator style
            sim = compute_result_similarity(content, retrieved, full_style)
            len_err = round(abs(_avg_sent_len(content) - target_len), 2)

            rows.append(
                {
                    "configuration": name,
                    "topic": topic,
                    "reference_similarity_pct": sim["reference_similarity_pct"],
                    "style_match_pct": sim["style_match_pct"],
                    "sentence_length_mae": len_err,
                    "latency_ms": elapsed_ms,
                }
            )
            summary[name]["ref_sim"].append(sim["reference_similarity_pct"])
            summary[name]["style_match"].append(sim["style_match_pct"])
            summary[name]["len_err"].append(len_err)
            summary[name]["ms"].append(elapsed_ms)

    csv_path = out_dir / "evaluation_results.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    md_lines = [
        "# PersonaScript AI — Ablation Benchmark Results",
        "",
        f"Evaluated across **{len(TEST_TOPICS)} creator topics** (target avg sentence length: **{target_len} words**).",
        "",
        "| Configuration | Avg Ref Similarity (%) | Avg Style Match (%) | Sentence Length MAE (words) | Avg Latency (ms) |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, _, _ in configs:
        s = summary[name]
        avg_ref = round(sum(s["ref_sim"]) / len(s["ref_sim"]), 1)
        avg_sty = round(sum(s["style_match"]) / len(s["style_match"]), 1)
        avg_err = round(sum(s["len_err"]) / len(s["len_err"]), 2)
        avg_ms = round(sum(s["ms"]) / len(s["ms"]), 2)
        md_lines.append(f"| {name} | {avg_ref} | {avg_sty} | {avg_err} | {avg_ms} |")

    md_path = out_dir / "evaluation_summary.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print("\n".join(md_lines))


if __name__ == "__main__":
    asyncio.run(run_evaluation())
