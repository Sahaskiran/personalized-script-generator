"""Style Memory service: extracts and stores creator-specific writing patterns."""

from collections import Counter
import math
import re
from typing import Any

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else", "when", "at", "by",
    "for", "with", "about", "against", "between", "into", "through", "during", "before",
    "after", "above", "below", "to", "from", "up", "down", "in", "out", "on", "off",
    "over", "under", "again", "further", "once", "here", "there", "all", "any", "both",
    "each", "few", "more", "most", "other", "some", "such", "no", "nor", "not", "only",
    "own", "same", "so", "than", "too", "very", "can", "will", "just", "should", "now",
    "is", "am", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "having", "do", "does", "did", "doing", "i", "me", "my", "myself", "we", "our",
    "ours", "you", "your", "yours", "he", "him", "his", "she", "her", "hers", "it",
    "its", "they", "them", "their", "what", "which", "who", "whom", "this", "that",
    "these", "those", "as", "of", "also", "like", "get", "got", "going", "really",
}

CONTRACTIONS = ("'t", "'re", "'ve", "'ll", "'m", "'s", "'d")


def _split_sentences(text: str) -> list[str]:
    raw = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [s.strip() for s in raw if len(s.strip().split()) >= 2]


def _tokenize_words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z']+", text.lower())


def analyze_writing_style(texts: list[str], custom_rules: list[str] | None = None) -> dict[str, Any]:
    """Compute a comprehensive Style Memory profile from a creator's reference texts."""
    combined = "\n\n".join(t for t in texts if t.strip())
    if not combined.strip():
        return {
            "has_data": False,
            "total_words": 0,
            "total_sentences": 0,
            "avg_sentence_length": 0.0,
            "sentence_pacing": "Not enough data yet",
            "vocabulary_richness": 0.0,
            "inferred_tone": "Neutral (upload references to learn your voice)",
            "hook_style": "Standard opening",
            "top_words": [],
            "signature_phrases": [],
            "metrics": {
                "question_rate": 0.0,
                "exclamation_rate": 0.0,
                "direct_address_rate": 0.0,
                "first_person_rate": 0.0,
                "contraction_rate": 0.0,
            },
            "style_summary": "Upload scripts, documents, or videos to build your Style Memory.",
        }

    sentences = _split_sentences(combined)
    words = _tokenize_words(combined)
    total_words = len(words)
    total_sentences = max(len(sentences), 1)

    sent_lengths = [len(_tokenize_words(s)) for s in sentences] or [total_words]
    avg_len = round(sum(sent_lengths) / len(sent_lengths), 1)

    if avg_len < 11:
        pacing = "Punchy & Short"
    elif avg_len <= 18:
        pacing = "Balanced & Conversational"
    else:
        pacing = "Detailed & Flowing"

    # Vocabulary richness (Guiraud's root TTR normalized to 0-100 scale)
    unique_words = set(words)
    root_ttr = len(unique_words) / math.sqrt(max(total_words, 1))
    vocab_score = round(min(100.0, root_ttr * 8.5), 1)

    # Top meaningful words
    content_words = [w.strip("'") for w in words if w.strip("'") not in STOPWORDS and len(w.strip("'")) > 2]
    top_words = [{"word": w, "count": c} for w, c in Counter(content_words).most_common(12)]

    # Signature 2-word and 3-word phrases
    bigrams = []
    for i in range(len(words) - 1):
        w1, w2 = words[i].strip("'"), words[i + 1].strip("'")
        if len(w1) > 2 and len(w2) > 2 and not (w1 in STOPWORDS and w2 in STOPWORDS):
            bigrams.append(f"{w1} {w2}")
    signature_phrases = [p for p, c in Counter(bigrams).most_common(8) if c >= 2][:6]
    if not signature_phrases:
        signature_phrases = [p for p, _ in Counter(bigrams).most_common(5)]

    # Tone & engagement indicators
    question_count = combined.count("?")
    exclamation_count = combined.count("!")
    question_rate = round((question_count / total_sentences) * 100, 1)
    exclamation_rate = round((exclamation_count / total_sentences) * 100, 1)

    direct_address = sum(1 for w in words if w in {"you", "your", "you're", "you'll", "yours"})
    first_person = sum(1 for w in words if w in {"i", "we", "my", "our", "i'm", "we're"})
    contractions = sum(1 for w in words if any(c in w for c in CONTRACTIONS))

    direct_rate = round((direct_address / max(total_words, 1)) * 100, 1)
    first_person_rate = round((first_person / max(total_words, 1)) * 100, 1)
    contraction_rate = round((contractions / max(total_words, 1)) * 100, 1)

    tone_traits = []
    if direct_rate >= 2.0:
        tone_traits.append("Direct & Audience-Focused")
    if contraction_rate >= 1.5 or avg_len < 15:
        tone_traits.append("Conversational")
    else:
        tone_traits.append("Structured & Formal")
    if question_rate >= 12.0:
        tone_traits.append("Inquisitive")
    if exclamation_rate >= 10.0:
        tone_traits.append("High-Energy")
    if first_person_rate >= 2.5:
        tone_traits.append("Personal / Story-Driven")

    inferred_tone = " · ".join(tone_traits[:3]) if tone_traits else "Clear & Informative"

    # Hook detection & representative few-shot voice excerpts
    openings = [t.strip().splitlines()[0] for t in texts if t.strip() and t.strip().splitlines()]
    if any("?" in o for o in openings):
        hook_style = "Opens with engaging questions to pull the audience in"
    elif any(len(o.split()) <= 10 for o in openings):
        hook_style = "Opens with short, punchy hook statements"
    else:
        hook_style = "Opens with context-setting narrative introductions"

    style_examples: list[str] = []
    for t in texts:
        cleaned_t = re.sub(r"\s+", " ", t.strip())
        if len(cleaned_t.split()) >= 12:
            sents = _split_sentences(cleaned_t)
            excerpt = " ".join(sents[:3]).strip()
            if excerpt:
                style_examples.append(excerpt[:360])
        if len(style_examples) >= 2:
            break

    rules_note = ""
    if custom_rules:
        rules_note = " Custom rules: " + "; ".join(custom_rules) + "."

    summary = (
        f"Tone: {inferred_tone}. "
        f"Sentence pacing is {pacing.lower()} (~{avg_len} words/sentence). "
        f"{hook_style}. "
        f"Frequently uses phrases like {', '.join(signature_phrases[:4]) if signature_phrases else 'natural transitions'}."
        f"{rules_note}"
    )

    return {
        "has_data": True,
        "total_words": total_words,
        "total_sentences": len(sentences),
        "avg_sentence_length": avg_len,
        "sentence_pacing": pacing,
        "vocabulary_richness": vocab_score,
        "inferred_tone": inferred_tone,
        "hook_style": hook_style,
        "top_words": top_words,
        "signature_phrases": signature_phrases,
        "style_examples": style_examples,
        "metrics": {
            "question_rate": question_rate,
            "exclamation_rate": exclamation_rate,
            "direct_address_rate": direct_rate,
            "first_person_rate": first_person_rate,
            "contraction_rate": contraction_rate,
        },
        "style_summary": summary,
    }
