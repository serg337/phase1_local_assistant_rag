# app/query_rewrite.py
from __future__ import annotations
import json
import os
from typing import Dict

import httpx


_SCHEMA = {
    "type": "object",
    "properties": {"rewritten": {"type": "string"}},
    "required": ["rewritten"],
    "additionalProperties": False
}


PROMPT = (
    "You improve short user queries for RAG retrieval without adding new facts. "
    "Rewrite the query to include key nouns and synonyms, remove pronouns, and keep it under 24 words."
)


def rewrite(query: str, cfg: Dict) -> str:
    if not cfg.get("query_rewrite", {}).get("enabled", True):
        return query


    base = (
        cfg.get("endpoints", {}).get("vllm_base_url")
        or cfg.get("vllm", {}).get("base_url")
        or os.getenv("VLLM_BASE_URL")
        or "http://127.0.0.1:8000"
    )
    path = (
        cfg.get("endpoints", {}).get("openai_compat", {}).get("chat_completions")
        or cfg.get("endpoints", {}).get("chat_completions")
        or cfg.get("vllm", {}).get("endpoints", {}).get("chat_completions")
        or "/v1/chat/completions"
    )
    url = base.rstrip("/") + "/" + path.lstrip("/")

    model = (
        cfg.get("query_rewrite", {}).get("model")
        or cfg.get("answer", {}).get("model")
        or cfg.get("models", {}).get("chat")
        or os.getenv("RAG_CHAT_MODEL")
    )
    if not model:
        print("[rewrite] No model configured; returning original query.")
        return query

    try:
        with httpx.Client(timeout=30) as cx:
            r = cx.post(
                url,
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": PROMPT},
                        {"role": "user", "content": query},
                    ],
                    "temperature": cfg.get("query_rewrite", {}).get("temperature", 0.2),
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {"name": "qrewriter", "strict": True, "schema": _SCHEMA},
                    },
                    "max_tokens": cfg.get("query_rewrite", {}).get("max_tokens", 128),
                },
            )
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"]
    except httpx.HTTPError as exc:
        print(f"[rewrite] HTTP error calling rewrite endpoint: {exc}")
        return query

    try:
        data = json.loads(content)
        return data.get("rewritten", query) or query
    except Exception as exc:
        print(f"[rewrite] Failed to parse rewrite response: {exc}")
        return query
