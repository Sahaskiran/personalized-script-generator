"""Knowledge Memory service: chunking and RAG retrieval over uploaded references."""

import re
from typing import Any
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..database import get_conn


def chunk_text(text: str, chunk_size: int = 750, overlap: int = 120) -> list[str]:
    """Split text into overlapping chunks respecting paragraph/sentence boundaries."""
    cleaned = re.sub(r"\n{3,}", "\n\n", text.strip())
    if not cleaned:
        return []

    paragraphs = [p.strip() for p in cleaned.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = f"{current}\n\n{para}".strip()
        else:
            if current:
                chunks.append(current)
            if len(para) <= chunk_size:
                current = para
            else:
                # Split long paragraph by sentences
                sentences = re.split(r"(?<=[.!?])\s+", para)
                buf = ""
                for sent in sentences:
                    if len(buf) + len(sent) + 1 <= chunk_size:
                        buf = f"{buf} {sent}".strip()
                    else:
                        if buf:
                            chunks.append(buf)
                        buf = sent[:chunk_size]
                current = buf

    if current:
        chunks.append(current)

    # Add light overlap from the end of the previous chunk for context continuity
    if overlap > 0 and len(chunks) > 1:
        overlapped: list[str] = [chunks[0]]
        for idx in range(1, len(chunks)):
            tail = chunks[idx - 1][-overlap:].strip()
            merged = f"...{tail}\n{chunks[idx]}" if tail else chunks[idx]
            overlapped.append(merged)
        return overlapped

    return chunks


def retrieve_relevant_chunks(
    persona_id: int,
    query: str,
    top_k: int = 5,
    source_ids: list[int] | None = None,
) -> list[dict[str, Any]]:
    """Retrieve top-k reference chunks from Knowledge Memory using TF-IDF + LSA."""
    with get_conn() as conn:
        if source_ids:
            placeholders = ",".join("?" for _ in source_ids)
            rows = conn.execute(
                f"""
                SELECT c.id AS chunk_id, c.source_id, c.chunk_index, c.content,
                       s.filename, s.source_type
                FROM chunks c
                JOIN sources s ON s.id = c.source_id
                WHERE c.persona_id = ? AND s.status = 'indexed' AND c.source_id IN ({placeholders})
                ORDER BY c.source_id, c.chunk_index
                """,
                (persona_id, *source_ids),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT c.id AS chunk_id, c.source_id, c.chunk_index, c.content,
                       s.filename, s.source_type
                FROM chunks c
                JOIN sources s ON s.id = c.source_id
                WHERE c.persona_id = ? AND s.status = 'indexed'
                ORDER BY c.source_id, c.chunk_index
                """,
                (persona_id,),
            ).fetchall()

    if not rows:
        return []

    corpus = [r["content"] for r in rows]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    try:
        tfidf_matrix = vectorizer.fit_transform(corpus + [query])
    except ValueError:
        # Fallback if vocabulary is empty (e.g., only stopwords)
        return [
            {
                "chunk_id": r["chunk_id"],
                "source_id": r["source_id"],
                "filename": r["filename"],
                "source_type": r["source_type"],
                "content": r["content"],
                "score": 0.1,
            }
            for r in rows[:top_k]
        ]

    doc_vecs = tfidf_matrix[:-1]
    query_vec = tfidf_matrix[-1]
    lexical_scores = cosine_similarity(query_vec, doc_vecs).flatten()

    # Hybrid semantic boost via Latent Semantic Analysis (TruncatedSVD) when corpus >= 3 chunks
    scores = lexical_scores
    if len(corpus) >= 3 and tfidf_matrix.shape[1] >= 4:
        try:
            n_comp = min(16, len(corpus) - 1, tfidf_matrix.shape[1] - 1)
            if n_comp >= 2:
                svd = TruncatedSVD(n_components=n_comp, random_state=42)
                lsa_matrix = svd.fit_transform(tfidf_matrix)
                lsa_scores = cosine_similarity(lsa_matrix[-1:], lsa_matrix[:-1]).flatten()
                scores = 0.65 * lexical_scores + 0.35 * lsa_scores
        except Exception:
            scores = lexical_scores

    ranked_indices = scores.argsort()[::-1][:top_k]
    results: list[dict[str, Any]] = []
    for idx in ranked_indices:
        r = rows[int(idx)]
        results.append(
            {
                "chunk_id": r["chunk_id"],
                "source_id": r["source_id"],
                "filename": r["filename"],
                "source_type": r["source_type"],
                "content": r["content"],
                "score": round(float(scores[int(idx)]), 3),
            }
        )
    return results


def compute_result_similarity(
    generated_text: str,
    chunks: list[dict[str, Any]],
    style_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute blended lexical + concept-coverage similarity between generated script and references."""
    ref_similarity_pct = 0.0
    per_reference: list[dict[str, Any]] = []

    if generated_text.strip() and chunks:
        ref_texts = [c["content"] for c in chunks]
        gen_tokens = set(re.findall(r"[a-z]{3,}", generated_text.lower()))
        try:
            vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
            mat = vec.fit_transform(ref_texts + [generated_text])
            gen_vec = mat[-1]
            sims = cosine_similarity(gen_vec, mat[:-1]).flatten()

            for idx, c in enumerate(chunks):
                ref_tokens = [t for t in re.findall(r"[a-z]{3,}", c["content"].lower()) if t not in {"that", "this", "with", "from", "your", "have", "what", "when", "they", "will", "just", "into", "more", "about", "there", "their", "which", "would", "could"}]
                # Focus on top salient terms (up to 25) so long PDFs/transcripts are scored fairly
                salient_ref = set(dict.fromkeys(ref_tokens[:25]))
                shared_tokens = sorted(salient_ref & gen_tokens, key=len, reverse=True)[:8]
                coverage = (len(salient_ref & gen_tokens) / max(len(salient_ref), 1)) if salient_ref else 0.0
                blended = 0.4 * float(sims[idx]) + 0.6 * coverage

                # Pick the single sentence from the chunk with highest token overlap with generated_text
                ref_sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", c["content"].strip()) if len(s.split()) >= 4]
                best_sent = ref_sents[0] if ref_sents else c["content"][:180]
                best_overlap = -1
                for s in ref_sents:
                    s_toks = set(re.findall(r"[a-z]{3,}", s.lower()))
                    ov = len(s_toks & gen_tokens)
                    if ov > best_overlap:
                        best_overlap = ov
                        best_sent = s

                per_reference.append(
                    {
                        "filename": c["filename"],
                        "similarity_pct": round(min(99.0, blended * 100), 1),
                        "matched_terms": shared_tokens,
                        "matched_excerpt": best_sent[:220],
                    }
                )

            combined_ref = "\n".join(ref_texts)
            combined_tokens_list = [t for t in re.findall(r"[a-z]{3,}", combined_ref.lower()) if t not in {"that", "this", "with", "from", "your", "have", "what", "when", "they", "will", "just", "into", "more", "about", "there", "their", "which", "would", "could"}]
            salient_combined = set(dict.fromkeys(combined_tokens_list[:40]))
            combined_coverage = (
                (len(salient_combined & gen_tokens) / max(len(salient_combined), 1))
                if salient_combined
                else 0.0
            )
            combined_mat = vec.transform([combined_ref, generated_text])
            tfidf_sim = float(cosine_similarity(combined_mat[1], combined_mat[0])[0][0])
            ref_similarity_pct = round(min(99.0, (0.4 * tfidf_sim + 0.6 * combined_coverage) * 100), 1)
        except ValueError:
            ref_similarity_pct = 0.0

    # Style similarity: compare avg sentence length + frequent word overlap
    style_match_pct = 0.0
    matched_style_words: list[str] = []
    gen_avg_len = 0.0
    target_len = 0.0
    if generated_text.strip() and style_profile and style_profile.get("has_data"):
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", generated_text) if len(s.split()) >= 2]
        gen_avg_len = round(sum(len(s.split()) for s in sents) / max(len(sents), 1), 1)
        target_len = float(style_profile.get("avg_sentence_length") or gen_avg_len)
        len_diff = abs(gen_avg_len - target_len)
        pacing_score = max(0.0, 1.0 - (len_diff / max(target_len, 10.0)))

        top_words = {w["word"].lower() for w in style_profile.get("top_words", [])}
        gen_words = set(re.findall(r"[a-z']+", generated_text.lower()))
        matched_style_words = sorted(top_words & gen_words)[:8]
        vocab_overlap = (len(matched_style_words) / max(len(top_words), 1)) if top_words else 0.5

        style_match_pct = round(min(99.0, (pacing_score * 0.65 + vocab_overlap * 0.35) * 100), 1)

    return {
        "reference_similarity_pct": ref_similarity_pct,
        "style_match_pct": style_match_pct,
        "per_reference": per_reference,
        "style_details": {
            "matched_words": matched_style_words,
            "generated_avg_sentence_len": gen_avg_len,
            "target_avg_sentence_len": target_len,
        },
    }
