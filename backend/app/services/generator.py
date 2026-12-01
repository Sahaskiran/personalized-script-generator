"""Reference-grounded script generation agent using Style Memory + Knowledge Memory."""

import re
from typing import Any
import httpx

from ..config import DEFAULT_MODELS, LLMSettings

FORMAT_GUIDES = {
    "YouTube Video": "Include [HOOK], [INTRO], structured [BODY] sections with smooth transitions, and a clear [OUTRO / CTA].",
    "Short / Reel": "Keep it fast-paced under 60 seconds: a 3-second pattern-interrupt [HOOK], punchy [VALUE], and quick [CTA].",
    "Podcast": "Conversational spoken-word flow with [OPENING THOUGHT], [DEEP DIVE] talking points, and [CLOSING TAKEAWAY].",
    "Newsletter / Blog": "Scannable written structure with a compelling subject/headline, engaging opener, key takeaways, and sign-off.",
}

LENGTH_GUIDES = {
    "Short": "around 150-250 words",
    "Medium": "around 450-700 words",
    "Long": "around 900-1300 words",
}


def _build_prompts(
    topic: str,
    script_format: str,
    length: str,
    style_profile: dict[str, Any],
    custom_rules: list[str],
    chunks: list[dict[str, Any]],
) -> tuple[str, str]:
    style_summary = style_profile.get("style_summary", "Clear, engaging creator voice.")
    sig_phrases = ", ".join(style_profile.get("signature_phrases", [])[:6]) or "none specified"
    top_words = ", ".join(w["word"] for w in style_profile.get("top_words", [])[:8]) or "none specified"
    rules_text = "\n".join(f"- {r}" for r in custom_rules) if custom_rules else "- None added"
    examples = style_profile.get("style_examples", [])
    examples_text = (
        "\n".join(f'Example {i + 1}: "{ex}"' for i, ex in enumerate(examples))
        if examples
        else "None yet"
    )

    format_guide = FORMAT_GUIDES.get(script_format, FORMAT_GUIDES["YouTube Video"])
    length_guide = LENGTH_GUIDES.get(length, LENGTH_GUIDES["Medium"])

    system_prompt = f"""You are PersonaScript AI, a ghostwriter that writes original scripts in a specific creator's exact voice.

=== STYLE MEMORY (CREATOR VOICE) ===
- Summary: {style_summary}
- Tone: {style_profile.get("inferred_tone", "Conversational")}
- Sentence Pacing: {style_profile.get("sentence_pacing", "Balanced")} (avg {style_profile.get("avg_sentence_length", 14)} words/sentence)
- Hook Style: {style_profile.get("hook_style", "Engaging opening")}
- Signature Phrases to weave in naturally (if fitting): {sig_phrases}
- Frequent Vocabulary: {top_words}
- Few-Shot Voice Excerpts (match this rhythm & phrasing):
{examples_text}
- Creator's Custom Style Rules:
{rules_text}

=== OUTPUT REQUIREMENTS ===
- Format: {script_format} — {format_guide}
- Target Length: {length_guide}
- High Reference Grounding: Base your core arguments, examples, key facts, and domain terminology directly on the KNOWLEDGE MEMORY excerpts below so the script stays tightly aligned with the creator's reference material. Do not invent fake citations."""

    if chunks:
        context_blocks = "\n\n".join(
            f"[Reference {idx + 1} | {c['filename']} ({c['source_type']})]\n{c['content']}"
            for idx, c in enumerate(chunks)
        )
    else:
        context_blocks = "No reference materials uploaded yet. Rely on the topic prompt and creator style."

    user_prompt = f"""Topic / Prompt: {topic}

=== KNOWLEDGE MEMORY (RETRIEVED REFERENCES) ===
{context_blocks}

Write a complete, ready-to-record {script_format} script on this topic in the creator's voice. Start with a `# Title` line."""

    return system_prompt, user_prompt


def _demo_generate(
    topic: str,
    script_format: str,
    length: str,
    style_profile: dict[str, Any],
    custom_rules: list[str],
    chunks: list[dict[str, Any]],
) -> str:
    """Adapt retrieved reference context into a creator-voiced script when no external LLM key is set."""
    tone = style_profile.get("inferred_tone", "Conversational & Direct")
    sig_phrases = style_profile.get("signature_phrases", [])
    phrase_hint = f" — {sig_phrases[0]}" if sig_phrases else ""
    avg_len = style_profile.get("avg_sentence_length", 14)

    # Collect and adapt sentences from retrieved reference chunks into flowing script beats
    adapted_beats: list[str] = []
    source_names: list[str] = []
    max_sents = 3 if length == "Short" else (5 if length == "Medium" else 7)

    for c in chunks[:5]:
        if c["filename"] not in source_names:
            source_names.append(c["filename"])
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", c["content"].strip()) if len(s.split()) >= 4]
        for s in sents[:max_sents]:
            if s not in adapted_beats:
                adapted_beats.append(s)

    if adapted_beats:
        mid = max(1, len(adapted_beats) // 2)
        part_one = " ".join(adapted_beats[:mid])
        part_two = " ".join(adapted_beats[mid:]) or adapted_beats[0]
        sources_label = ", ".join(source_names[:3])
    else:
        part_one = f"When approaching {topic}, clarity and consistency matter most."
        part_two = "Upload or select a reference in Reference Library to ground this section in your own material."
        sources_label = "your prompt"

    rules_block = ""
    if custom_rules:
        rules_block = "\n\n> *Applied Style Rules: " + " | ".join(custom_rules) + "*"

    if script_format == "Short / Reel":
        return f"""# {topic}

**[HOOK - 0:00-0:04]**
{topic}{phrase_hint} — here is the key insight from {sources_label}.

**[CORE SCRIPT - 0:04-0:45]**
{part_one}

**[TAKEAWAY & CTA - 0:45-0:58]**
{part_two} Save this and try it in your next project.{rules_block}"""

    if script_format == "Podcast":
        return f"""# {topic}

**[OPENING THOUGHT]**
Welcome back! Today we're unpacking **{topic}**{phrase_hint}, drawing directly from {sources_label}.

**[DEEP DIVE]**
{part_one}

And when you look closer at how this plays out in practice: {part_two}

**[CLOSING TAKEAWAY]**
Keep your delivery natural in your **{tone}** voice (~{avg_len} words/sentence) and test one idea from this episode this week.{rules_block}"""

    if script_format == "Newsletter / Blog":
        return f"""# {topic}

**Subject / Intro:** Why **{topic}** matters right now{phrase_hint}.

Drawing on **{sources_label}**, here is the core idea worth keeping front and center:

{part_one}

### Putting It Into Practice
{part_two}

Reply and let me know how you're applying this in your own workflow.{rules_block}"""

    return f"""# {topic}

**[HOOK]**
{topic}{phrase_hint} — let's unpack what actually works based on {sources_label}.

**[CONTEXT & CORE STORY]**
{part_one}

**[KEY INSIGHTS IN ACTION]**
{part_two}

**[OUTRO & CTA]**
Delivered in your **{tone}** voice (~{avg_len} words/sentence). Put these insights to work in your next video, and drop a comment with what you want to explore next.{rules_block}"""


async def generate_script(
    topic: str,
    script_format: str,
    length: str,
    style_profile: dict[str, Any],
    custom_rules: list[str],
    chunks: list[dict[str, Any]],
    llm_settings: LLMSettings,
) -> tuple[str, str]:
    """Generate a script and return (title, full_markdown_content)."""
    provider = (llm_settings.provider or "demo").lower()
    model = llm_settings.model or DEFAULT_MODELS.get(provider, "local-style-engine")
    system_prompt, user_prompt = _build_prompts(
        topic, script_format, length, style_profile, custom_rules, chunks
    )

    if provider == "openai" and llm_settings.api_key:
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {llm_settings.api_key}"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.7,
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"].strip()

    elif provider == "gemini" and llm_settings.api_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={llm_settings.api_key}"
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                url,
                json={
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": 0.7},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["candidates"][0]["content"]["parts"][0]["text"].strip()

    elif provider == "ollama":
        base_url = llm_settings.ollama_url.rstrip("/")
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            resp.raise_for_status()
            content = resp.json()["message"]["content"].strip()

    else:
        content = _demo_generate(topic, script_format, length, style_profile, custom_rules, chunks)

    # Extract title from first `# Heading` line if present
    title = topic[:80]
    first_line = content.splitlines()[0].strip() if content.splitlines() else ""
    if first_line.startswith("#"):
        title = first_line.lstrip("#").strip()

    return title, content


REFINE_INSTRUCTIONS = {
    "punchier_hook": "Rewrite the opening [HOOK] to be a high-retention, pattern-interrupt opener while keeping all grounded reference facts intact.",
    "shorten": "Tighten the script by ~30% by removing filler while preserving every key grounded insight and CTA.",
    "conversational": "Make the tone warmer, more spoken-word, and conversational with shorter sentences and direct audience address.",
}


async def refine_script_content(
    content: str,
    action: str,
    style_profile: dict[str, Any],
    llm_settings: LLMSettings,
) -> str:
    """Refine an existing script draft using either the configured LLM or local deterministic rules."""
    instruction = REFINE_INSTRUCTIONS.get(action, REFINE_INSTRUCTIONS["punchier_hook"])
    provider = (llm_settings.provider or "demo").lower()
    model = llm_settings.model or DEFAULT_MODELS.get(provider, "local-style-engine")

    if provider in {"openai", "gemini", "ollama"} and (provider == "ollama" or llm_settings.api_key):
        sys_msg = (
            f"You are PersonaScript AI. Refine the user's script in this creator voice: "
            f"{style_profile.get('style_summary', 'Clear creator voice')}. Return only the updated markdown script."
        )
        usr_msg = f"Instruction: {instruction}\n\nScript:\n{content}"
        if provider == "openai":
            async with httpx.AsyncClient(timeout=90.0) as client:
                r = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {llm_settings.api_key}"},
                    json={"model": model, "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": usr_msg}]},
                )
                r.raise_for_status()
                return r.json()["choices"][0]["message"]["content"].strip()
        if provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={llm_settings.api_key}"
            async with httpx.AsyncClient(timeout=90.0) as client:
                r = await client.post(
                    url,
                    json={"systemInstruction": {"parts": [{"text": sys_msg}]}, "contents": [{"role": "user", "parts": [{"text": usr_msg}]}]},
                )
                r.raise_for_status()
                return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        if provider == "ollama":
            async with httpx.AsyncClient(timeout=120.0) as client:
                r = await client.post(
                    f"{llm_settings.ollama_url.rstrip('/')}/api/chat",
                    json={"model": model, "stream": False, "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": usr_msg}]},
                )
                r.raise_for_status()
                return r.json()["message"]["content"].strip()

    # Local Demo fallback refinement
    lines = content.splitlines()
    if action == "punchier_hook":
        for i, line in enumerate(lines):
            if "**[HOOK" in line and i + 1 < len(lines):
                lines[i + 1] = f"Stop scrolling—most creators miss this: {lines[i + 1].lstrip()}"
                break
        return "\n".join(lines)
    if action == "shorten":
        kept = [ln for ln in lines if not ln.strip().startswith("---")]
        return "\n".join(kept[: max(6, int(len(kept) * 0.75))])
    if action == "conversational":
        return content.replace("Here is what", "Look, here's what").replace("Let's break this down", "Let's walk through this together")
    return content
