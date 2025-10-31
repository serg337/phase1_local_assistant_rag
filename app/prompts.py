"""
Lightweight prompt helpers shared across the RAG answering surface.
Keeping this in one place means experiments with tone/structure stay out of
core pipeline code.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

DEFAULT_SYSTEM_PROMPT = """You are a careful assistant. Answer ONLY using the provided CONTEXT.
- If the context is insufficient, respond with an abstention.
- Keep the answer concise and grounded.
- Never fabricate sources; cite only those provided."""

DEFAULT_SCHEMA_HINT = (
    "Return ONLY valid JSON with this exact schema:\n"
    '{\n'
    '  "answer": string,\n'
    '  "citations": [{"source_id": string|null, "chunk_index": number|null, "rel_path": string|null}],\n'
    '  "confidence": "low" | "medium" | "high",\n'
    '  "abstained": boolean\n'
    '}\n'
    "Do not include extra fields. Do not include Markdown fences."
)

DEFAULT_ABSTAIN_CLAUSE = (
    "If the CONTEXT does not contain the answer or is too weak/ambiguous, set "
    '"abstained": true, "answer": "", "confidence": "low", and return.'
)


@dataclass
class PromptConfig:
    system: str = DEFAULT_SYSTEM_PROMPT
    separator: str = "\n\n---\n\n"
    header_template: str = "### Source: {doc_id} (chunk {chunk_id}) [{source}]"
    schema_hint: str = DEFAULT_SCHEMA_HINT
    abstain_clause: str = DEFAULT_ABSTAIN_CLAUSE


def load_prompt_config(cfg: Dict[str, Any]) -> PromptConfig:
    answer_cfg = cfg.get("answer", {}) or {}
    prompt_cfg = answer_cfg.get("prompt", {}) or {}
    return PromptConfig(
        system=prompt_cfg.get("system", DEFAULT_SYSTEM_PROMPT),
        separator=prompt_cfg.get("separator", "\n\n---\n\n"),
        header_template=prompt_cfg.get(
            "header_template", "### Source: {doc_id} (chunk {chunk_id}) [{source}]"
        ),
        schema_hint=prompt_cfg.get("schema_hint") or DEFAULT_SCHEMA_HINT,
        abstain_clause=prompt_cfg.get("abstain_clause") or DEFAULT_ABSTAIN_CLAUSE,
    )


def build_citations_index(citations: List[Dict[str, Any]]) -> str:
    if not citations:
        return "CITATIONS INDEX:\n- none"
    lines = ["CITATIONS INDEX:"]
    for c in citations:
        lines.append(
            f"- source_id={c.get('source_id')}, chunk_index={c.get('chunk_index')}, "
            f"rel_path={c.get('rel_path')}"
        )
    return "\n".join(lines)


def build_user_prompt(
    query: str,
    retrieval_payload: Dict[str, Any],
    prompt_cfg: PromptConfig,
) -> str:
    ctx = retrieval_payload.get("context", "")
    citations = retrieval_payload.get("citations", [])
    stats = retrieval_payload.get("stats", {}) or {}
    weak = bool(stats.get("weak", False))

    user = (
        f"QUESTION:\n{query}\n\n"
        f"{prompt_cfg.schema_hint}\n\n"
        f"{prompt_cfg.abstain_clause}\n\n"
        f"CONTEXT (use verbatim excerpts; do NOT invent):\n{ctx}\n\n"
        f"{build_citations_index(citations)}\n"
    )

    if not ctx.strip():
        user += "\nNO CONTEXT AVAILABLE. You must abstain per rules."
    if weak:
        user += "\nRETRIEVAL FLAG: weak evidence. Prefer abstention over guessing."
    return user
