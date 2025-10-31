"""Minimal FastAPI wrapper for Module 11.

Skip fancy UI; keep a simple HTTP gateway that mirrors the CLI behavior so you
can poke it with curl or a lightweight frontend later.
"""

from __future__ import annotations

import copy
import os
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from app.config_loader import load_yaml_with_env
from app.ingest import ingest as run_ingest
from app.rag_answer import answer_query
from app.store import VectorStore

CONFIG_PATH = os.getenv("RAG_CONFIG_PATH", "configs/rag.yaml")

app = FastAPI(title="Phase 1 Local Assistant", version="0.1.0")


@app.on_event("startup")
def _load_config() -> None:
    cfg = load_yaml_with_env(CONFIG_PATH)
    app.state.cfg = cfg


class AskRequest(BaseModel):
    question: str
    rewrite: bool = True
    debug: bool = False


class AskResponse(BaseModel):
    answer: Dict[str, Any]
    retrieval: Dict[str, Any]
    guardrails: Dict[str, Any]
    timings: Dict[str, Any] = Field(default_factory=dict)


class IngestResponse(BaseModel):
    files: int
    chunks: int


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Phase 1 Local Assistant</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 40px; background: #f4f5f7; }
    main { max-width: 720px; margin: 0 auto; background: #fff; padding: 32px; border-radius: 12px; box-shadow: 0 12px 30px rgba(15, 23, 42, 0.12); }
    h1 { margin-top: 0; }
    label { font-weight: 600; display: block; margin-bottom: 8px; }
    textarea { width: 100%; min-height: 120px; padding: 12px; border-radius: 8px; border: 1px solid #cbd5f5; font-size: 1rem; resize: vertical; }
    button { background: #2563eb; color: #fff; border: none; padding: 12px 20px; border-radius: 8px; font-size: 1rem; cursor: pointer; margin-top: 12px; }
    button:disabled { opacity: 0.5; cursor: wait; }
    .answer-card { margin-top: 32px; padding: 20px; background: #eef2ff; border-radius: 12px; border: 1px solid #c7d2fe; }
    pre { background: rgba(15,23,42,0.08); padding: 12px; border-radius: 8px; overflow-x: auto; }
    .meta { color: #475569; font-size: 0.9rem; }
  </style>
</head>
<body>
  <main>
    <h1>Phase 1 Local Assistant</h1>
    <p class="meta">Ask a question grounded in your local corpus. Responses are cached and guardrailed.</p>
    <label for="question">Question</label>
    <textarea id="question" placeholder="e.g. What are the pillars of accountability leadership?"></textarea>
    <div>
      <label><input type="checkbox" id="rewrite" checked /> Use query rewrite</label>
      <label><input type="checkbox" id="debug" /> Include debug payload</label>
    </div>
    <button id="askBtn">Ask Assistant</button>
    <section id="result" class="answer-card" style="display:none;">
      <h2>Answer</h2>
      <p id="answer-text"></p>
      <div class="meta" id="meta-info"></div>
      <h3>Raw Payload</h3>
      <pre id="raw-json"></pre>
    </section>
  </main>
  <script>
    const askBtn = document.getElementById("askBtn");
    const questionEl = document.getElementById("question");
    const rewriteEl = document.getElementById("rewrite");
    const debugEl = document.getElementById("debug");
    const resultCard = document.getElementById("result");
    const answerText = document.getElementById("answer-text");
    const metaInfo = document.getElementById("meta-info");
    const rawJson = document.getElementById("raw-json");

    async function ask() {
      const question = questionEl.value.trim();
      if (!question) {
        alert("Please enter a question.");
        return;
      }
      askBtn.disabled = true;
      answerText.textContent = "Thinking...";
      metaInfo.textContent = "";
      rawJson.textContent = "";
      resultCard.style.display = "block";
      try {
        const resp = await fetch("/ask", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            question,
            rewrite: rewriteEl.checked,
            debug: debugEl.checked
          }),
        });
        if (!resp.ok) {
          const detail = await resp.json().catch(() => ({}));
          throw new Error(detail.detail || resp.statusText);
        }
        const data = await resp.json();
        answerText.textContent = data.answer.answer || "(abstained)";
        metaInfo.textContent = [
          `Confidence: ${data.answer.confidence}`,
          `Abstained: ${data.answer.abstained}`,
          data.timings ? `Answer ms: ${data.timings.answer_ms}` : ""
        ].filter(Boolean).join(" • ");
        rawJson.textContent = JSON.stringify(data, null, 2);
      } catch (error) {
        answerText.textContent = `Error: ${error.message}`;
        metaInfo.textContent = "";
        rawJson.textContent = "";
      } finally {
        askBtn.disabled = false;
      }
    }

    askBtn.addEventListener("click", ask);
    questionEl.addEventListener("keydown", (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") {
        ask();
      }
    });
  </script>
</body>
</html>"""


@app.get("/favicon.ico")
def favicon() -> Response:
    return Response(status_code=204)


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    cfg = copy.deepcopy(app.state.cfg)
    if not req.rewrite:
        cfg.setdefault("query_rewrite", {})["enabled"] = False

    store = VectorStore(cfg)
    result = answer_query(req.question, cfg, store, debug=req.debug)

    return AskResponse(
        answer=result.get("answer", {}),
        retrieval=result.get("retrieval", {}),
        guardrails=result.get("guardrails", {}),
        timings=result.get("timings", {}),
    )


@app.post("/ingest", response_model=IngestResponse)
def ingest() -> IngestResponse:
    cfg = copy.deepcopy(app.state.cfg)
    try:
        files, chunks = run_ingest(cfg)
    except Exception as exc:  # pragma: no cover - bubble up gracefully
        raise HTTPException(status_code=500, detail=str(exc))

    # Reload config to capture any new env references or paths
    app.state.cfg = load_yaml_with_env(CONFIG_PATH)
    return IngestResponse(files=files, chunks=chunks)
