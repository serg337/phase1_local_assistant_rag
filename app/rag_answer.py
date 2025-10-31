"""
rag_answer.py — Phase 1 Local Assistant (RAG)
Purpose:
- Take a user query, run retrieval, and ask the local vLLM server to answer
- Enforce structured JSON output (answer, citations, confidence, abstained)
- Gracefully abstain when retrieval is weak or empty

Reads (configs/rag.yaml):
  vllm.base_url                  : "http://localhost:8000/v1"
  answer.model                   : model name string recognized by vLLM (e.g., "local-model")
  answer.max_tokens              : int (default 512)
  answer.temperature             : float (default 0.2)
  answer.top_p                   : float (optional)
  answer.schema                  : "answer_v1" (only schema supported in this file)
  retrieval.*                    : used indirectly via retrieve()

Inputs:
- query (str)

Outputs:
- dict matching AnswerSchema:
  {
    "answer": str,
    "citations": [{"source_id": str|null, "chunk_index": int|null, "rel_path": str|null}],
    "confidence": "low"|"medium"|"high",
    "abstained": bool
  }

Notes:
- We bias the model to JSON via OpenAI-compatible "response_format": {"type":"json_object"}.
- We also validate with Pydantic; if the model returns invalid JSON, we try a simple brace-extract fallback.
- Citations we pass in context are already structured; model can echo them back.
"""

from __future__ import annotations

import copy
import json
import os
import re
import time
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.config_loader import load_yaml_with_env
from app.prompts import PromptConfig, build_user_prompt, load_prompt_config
from app.guardrails import enforce_guardrails, load_guardrail_config
from app.cache import get_cache_manager
from app.query_rewrite import rewrite
from app.retrieve import retrieve
from app.store import VectorStore

# ----------------------------
# Config loader
# ----------------------------
def load_config(path: str = "configs/rag.yaml") -> Dict[str, Any]:
    """Load YAML config for the RAG pipeline."""
    return load_yaml_with_env(path)

def _resolve_endpoint(cfg: dict, kind: str) -> str:
    """
    kind: 'chat' | 'embeddings'
    Supports both:
      A) endpoints.vllm_base_url + endpoints.openai_compat.chat_completions
      B) vllm.base_url + vllm.endpoints.chat_completions
    """
    # Base URL (new style first, then legacy, then env, then default)
    base = (
        cfg.get("endpoints", {}).get("vllm_base_url")
        or cfg.get("vllm", {}).get("base_url")
        or os.getenv("VLLM_BASE_URL")
        or "http://127.0.0.1:8000"
    )

    # Path by kind (new style → legacy) with sane defaults
    if kind == "chat":
        path = (
            cfg.get("endpoints", {}).get("openai_compat", {}).get("chat_completions")
            or cfg.get("endpoints", {}).get("chat_completions")
            or cfg.get("vllm", {}).get("endpoints", {}).get("chat_completions")
            or "/v1/chat/completions"
        )
    elif kind == "embeddings":
        path = (
            cfg.get("endpoints", {}).get("openai_compat", {}).get("embeddings")
            or cfg.get("endpoints", {}).get("embeddings")
            or cfg.get("vllm", {}).get("endpoints", {}).get("embeddings")
            or "/v1/embeddings"
        )
    else:
        raise ValueError(f"Unknown endpoint kind: {kind}")

    return base.rstrip("/") + "/" + path.lstrip("/")

# ----------------------------
# Answer schema (Pydantic validation)
# ----------------------------
class Citation(BaseModel):
    source_id: Optional[str] = Field(default=None, description="Document source identifier")
    chunk_index: Optional[int] = Field(default=None, description="Chunk index within source")
    rel_path: Optional[str] = Field(default=None, description="Relative path under data/raw")


class AnswerSchema(BaseModel):
    answer: str = Field(default="", description="Grounded answer in plain text")
    citations: List[Citation] = Field(default_factory=list, description="Cited chunks")
    confidence: str = Field(default="low", description="low|medium|high")
    abstained: bool = Field(default=False, description="True when retrieval too weak")


# ----------------------------
# Prompt assembly
# ----------------------------
# ----------------------------
# Model call
# ----------------------------
def _ask_model(
    cfg: Dict[str, Any],
    model: str,
    system_msg: str,
    user_msg: str,
    max_tokens: int,
    temperature: float,
    top_p: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Call OpenAI-compatible /v1/chat/completions served by vLLM.
    We request JSON-like output via response_format=json_object for higher reliability.
    """
    payload: Dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
        "max_tokens": max(64, int(max_tokens)),
        "temperature": float(temperature),
        "response_format": {"type": "json_object"},
    }
    if top_p is not None:
        payload["top_p"] = float(top_p)

    url = _resolve_endpoint(cfg, "chat")
    with httpx.Client(timeout=90.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
        return {"raw": data, "text": content}


# ----------------------------
# JSON parsing & validation
# ----------------------------
_BRACE_RE = re.compile(r"\{.*\}", re.DOTALL)


def _parse_answer_json(text: str) -> Dict[str, Any]:
    """
    Try strict JSON parse first; fallback to naive brace extraction.
    """
    text = text.strip()
    # Direct attempt
    try:
        return json.loads(text)
    except Exception:
        pass
    # Fallback: extract the largest {...} block
    m = _BRACE_RE.search(text)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            pass
    # Last resort: minimal abstention
    return {
        "answer": "",
        "citations": [],
        "confidence": "low",
        "abstained": True,
    }


def _coerce_answer(payload: Dict[str, Any]) -> AnswerSchema:
    """
    Validate model output against AnswerSchema, defaulting to abstention on failure.
    """
    try:
        return AnswerSchema(**payload)
    except ValidationError as exc:
        print(f"[answer] Validation error: {exc}")
        return AnswerSchema(answer="", citations=[], confidence="low", abstained=True)


def _confidence_from_stats(stats: Dict[str, Any], cfg: Dict[str, Any], abstained: bool) -> str:
    conf_cfg = (cfg.get("answer", {}) or {}).get("confidence", {}) or {}
    thresholds = conf_cfg.get("thresholds", {}) or {}
    high = float(thresholds.get("high", 0.62))
    medium = float(thresholds.get("medium", 0.48))

    if abstained or bool(stats.get("weak")):
        return "low"

    try:
        avg_sim = float(stats.get("avg_sim", 0.0) or 0.0)
    except (TypeError, ValueError):
        avg_sim = 0.0

    if avg_sim >= high:
        return "high"
    if avg_sim >= medium:
        return "medium"
    return "low"


def answer_query(
    query: str,
    cfg: Dict[str, Any],
    vs: Optional[VectorStore] = None,
    debug: bool = False,
    prompt_cfg: Optional[PromptConfig] = None,
) -> Dict[str, Any]:
    """
    Full RAG answer flow: rewrite → retrieve → generate → validate.
    Returns a dict with the final answer payload plus helpful metadata.
    """
    store = vs or VectorStore(cfg)
    prompt_cfg = prompt_cfg or load_prompt_config(cfg)
    guard_cfg = load_guardrail_config(cfg)
    cache_manager = get_cache_manager(cfg)
    answer_cache = getattr(cache_manager, "answer_cache", None)
    rewrite_enabled = bool(cfg.get("query_rewrite", {}).get("enabled", True))
    cache_key = None
    if answer_cache is not None and not debug:
        cache_key = json.dumps({"query": query, "rewrite_enabled": rewrite_enabled}, sort_keys=True)
        cached_payload = answer_cache.get(cache_key)
        if cached_payload is not None:
            return copy.deepcopy(cached_payload)

    rewritten = rewrite(query, cfg)
    retrieval_payload = retrieve(rewritten, cfg, store)
    stats = retrieval_payload.get("stats", {}) or {}
    context = retrieval_payload.get("context", "")

    answer_cfg = cfg.get("answer", {}) or {}
    model_name = answer_cfg.get("model") or os.getenv("RAG_CHAT_MODEL")
    if not model_name:
        raise ValueError("answer.model must be set in configs/rag.yaml")
    max_tokens = int(answer_cfg.get("max_tokens", 512))
    temperature = float(answer_cfg.get("temperature", 0.2))
    top_p = answer_cfg.get("top_p")

    # If we have no context at all, abstain before calling the LLM.
    if not context.strip():
        abstain = AnswerSchema(answer="", citations=[], confidence="low", abstained=True)
        return {
            "answer": abstain.model_dump(),
            "query": {"original": query, "rewritten": rewritten},
            "retrieval": stats,
        }

    user_prompt = build_user_prompt(query, retrieval_payload, prompt_cfg)
    start_time = time.perf_counter()
    try:
        model_resp = _ask_model(
            cfg=cfg,
            model=model_name,
            system_msg=prompt_cfg.system,
            user_msg=user_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
        )
    except httpx.HTTPStatusError as exc:
        fallback = AnswerSchema(
            answer="",
            citations=[],
            confidence="low",
            abstained=True,
        )
        payload: Dict[str, Any] = {
            "answer": fallback.model_dump(),
            "query": {"original": query, "rewritten": rewritten},
            "retrieval": stats,
            "guardrails": {"triggered": False},
            "timings": {"answer_ms": round((time.perf_counter() - start_time) * 1000, 2)},
            "error": {
                "type": "llm_unreachable",
                "message": str(exc),
            },
        }
        if debug:
            payload["debug"] = {"prompt": {"system": prompt_cfg.system, "user": user_prompt}}
        return payload

    raw_payload = _parse_answer_json(model_resp.get("text", ""))
    answer_obj = _coerce_answer(raw_payload)

    # Force confidence label to align with retrieval signal.
    confidence = _confidence_from_stats(stats, cfg, answer_obj.abstained)

    # If retrieval flagged weak and the model tried to answer with empty text, force abstain.
    abstained = answer_obj.abstained
    if stats.get("weak") and not answer_obj.answer.strip():
        abstained = True

    final_answer = AnswerSchema(
        answer=answer_obj.answer.strip(),
        citations=answer_obj.citations,
        confidence=confidence,
        abstained=abstained,
    ).model_dump()

    # Guardrail pass
    guardrail_reason: Optional[str] = None
    answer_model = AnswerSchema(**final_answer)
    answer_model, guardrail_reason = enforce_guardrails(answer_model, stats, guard_cfg)
    final_answer = answer_model.model_dump()

    total_ms = round((time.perf_counter() - start_time) * 1000, 2)
    raw_model_data = model_resp.get("raw") if isinstance(model_resp, dict) else {}
    if isinstance(raw_model_data, dict):
        usage_info = raw_model_data.get("usage", {})
        completion_tokens = usage_info.get("completion_tokens", 0) if isinstance(usage_info, dict) else usage_info or 0
    else:
        completion_tokens = 0
    timings = {"answer_ms": total_ms}
    if completion_tokens and total_ms:
        timings["tokens_per_sec"] = round((completion_tokens / (total_ms / 1000.0)), 2)

    payload: Dict[str, Any] = {
        "answer": final_answer,
        "query": {"original": query, "rewritten": rewritten},
        "retrieval": stats,
        "timings": timings,
    }
    if guardrail_reason:
        payload["guardrails"] = {"triggered": True, "reason": guardrail_reason}
    else:
        payload["guardrails"] = {"triggered": False}
    if answer_cache is not None and cache_key is not None and not debug:
        answer_cache.set(cache_key, copy.deepcopy(payload))

    if debug:
        payload["debug"] = {
            "prompt": {
                "system": prompt_cfg.system,
                "user": user_prompt,
            },
            "language_model_raw": model_resp.get("raw"),
        }
    return payload


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Run the Phase 1 RAG answer pipeline.")
    ap.add_argument("query", help="User query to answer.")
    ap.add_argument(
        "--config",
        "-c",
        default="configs/rag.yaml",
        help="Path to RAG config YAML.",
    )
    ap.add_argument(
        "--no-rewrite",
        action="store_true",
        help="Disable query rewriting for this invocation.",
    )
    ap.add_argument(
        "--debug",
        action="store_true",
        help="Include prompt + raw model response in the output.",
    )
    args = ap.parse_args()

    cfg = load_config(args.config)
    prompt_cfg = load_prompt_config(cfg)
    if args.no_rewrite:
        cfg.setdefault("query_rewrite", {})["enabled"] = False

    store = VectorStore(cfg)
    result = answer_query(args.query, cfg, store, debug=args.debug, prompt_cfg=prompt_cfg)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
