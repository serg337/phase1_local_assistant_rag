# app/ingest.py
"""
Ingest source files, chunk, embed, and upsert into the local vector store.
Also writes a synchronized JSONL cache for BM25: store.chunk_cache (rag.yaml).

Inputs (configs/rag.yaml):
  ingest.data_dir
  ingest.file_glob[]
  ingest.chunking.size
  ingest.chunking.overlap
  store.chroma.path
  store.chunk_cache

Output:
  - Upserts to Chroma via app.store.VectorStore
  - Writes JSONL at store.chunk_cache with records:
      { "doc_id", "chunk_id", "text", "source", "rel_path", "metadata": {...} }

CLI:
  python -m app.ingest --config configs/rag.yaml
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

from app.store import VectorStore
from app.cache import invalidate_all

# Prefer the env-expanding loader from Module 2; fallback to plain YAML if missing
try:
    from app.config_loader import load_yaml_with_env as _load_cfg
except Exception:
    import yaml

    def _load_cfg(path: str) -> Dict[str, Any]:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

# Optional, best-effort PDF extraction
try:
    import PyPDF2  # type: ignore
    _HAS_PDF = True
except Exception:
    _HAS_PDF = False


# ----------------------------
# Small config helpers
# ----------------------------
def _cfg_get(cfg: Dict[str, Any], path: str, default: Any = None) -> Any:
    node = cfg
    for key in path.split("."):
        if not isinstance(node, dict) or key not in node:
            return default
        node = node[key]
    return node


# ----------------------------
# File loaders
# ----------------------------
def read_text_file(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")


def read_srt_file(p: Path) -> str:
    # Strip timestamps and sequence numbers; keep dialog lines
    ts = re.compile(r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}")
    lines = []
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.strip().isdigit():
            continue
        if ts.search(line):
            continue
        if line.strip():
            lines.append(line.strip())
    return "\n".join(lines)


def read_pdf_file(p: Path) -> str:
    if not _HAS_PDF:
        return ""
    try:
        text_parts: List[str] = []
        with p.open("rb") as fh:
            reader = PyPDF2.PdfReader(fh)
            for page in reader.pages:
                text_parts.append(page.extract_text() or "")
        return "\n".join(text_parts)
    except Exception:
        return ""


def load_document(p: Path) -> str:
    ext = p.suffix.lower()
    if ext in {".md", ".txt"}:
        return read_text_file(p)
    if ext == ".srt":
        return read_srt_file(p)
    if ext == ".pdf":
        return read_pdf_file(p)
    # Unknown types ignored
    return ""


# ----------------------------
# Chunking
# ----------------------------
def chunk_text(text: str, size: int, overlap: int) -> List[str]:
    """
    Simple, robust character-window chunking with overlap.
    Keeps boundaries clean for mixed prose.
    """
    text = text.strip()
    if not text:
        return []
    size = max(200, int(size))        # avoid tiny shards
    overlap = max(0, int(overlap))
    chunks: List[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(n, start + size)
        # expand to nearest paragraph boundary if possible
        cut = text[start:end]
        if end < n:
            # try to break at last newline/period within last 200 chars
            window = cut[-200:]
            best = max(window.rfind("\n\n"), window.rfind("\n"), window.rfind(". "))
            if best != -1:
                end = start + (len(cut) - (len(window) - best))
                cut = text[start:end]
        chunks.append(cut.strip())
        if end >= n:
            break
        start = max(0, end - overlap)
    return [c for c in chunks if c]


# ----------------------------
# Ingest core
# ----------------------------
def discover_files(root: Path, patterns: Iterable[str]) -> List[Path]:
    files: List[Path] = []
    for pat in patterns:
        # support recursive globs like **/*.md
        for m in glob.iglob(str(root / pat), recursive=True):
            p = Path(m)
            if p.is_file():
                files.append(p)
    # de-dup while preserving order
    seen = set()
    out: List[Path] = []
    for f in files:
        if f.resolve() not in seen:
            seen.add(f.resolve())
            out.append(f)
    return out


def build_records_for_file(
    p: Path,
    project_root: Path,
    cfg: Dict[str, Any],
) -> List[Dict[str, Any]]:
    rel_path = str(p.relative_to(project_root))
    doc_id = p.stem  # e.g., "accountability_leadership"
    text = load_document(p)
    if not text.strip():
        return []

    size = int(
        _cfg_get(
            cfg,
            "ingest.chunking.size",
            _cfg_get(cfg, "ingestion.chunk_size", 800),
        )
    )
    overlap = int(
        _cfg_get(
            cfg,
            "ingest.chunking.overlap",
            _cfg_get(cfg, "ingestion.chunk_overlap", 120),
        )
    )
    chunks = chunk_text(text, size=size, overlap=overlap)

    now = dt.datetime.now().isoformat(timespec="seconds")
    out: List[Dict[str, Any]] = []
    for i, ch in enumerate(chunks):
        chunk_id = int(i)
        rel_norm = rel_path.replace(os.sep, "/")
        chunk_uid = f"{rel_norm}::chunk::{chunk_id}"
        meta = {
            "doc_id": doc_id,
            "chunk_id": chunk_id,
            "rel_path": rel_path,
            "source": rel_path,
            "created_at": now,
        }
        out.append(
            {
                "id": chunk_uid,
                "text": ch,
                "metadata": meta,
            }
        )
    return out


def upsert_to_vectorstore(vs: VectorStore, records: List[Dict[str, Any]]) -> int:
    """
    Try a few common API shapes to remain compatible with your existing VectorStore.
    Returns number of chunks upserted.
    """
    if not records:
        return 0

    # Preferred: VectorStore.upsert(records)
    if hasattr(vs, "upsert"):
        vs.upsert(records)  # type: ignore[attr-defined]
        return len(records)

    # Alternative: add_texts(texts, metadatas)
    texts = [r["text"] for r in records]
    metadatas = [r["metadata"] for r in records]
    if hasattr(vs, "add_texts"):
        vs.add_texts(texts=texts, metadatas=metadatas)  # type: ignore[attr-defined]
        return len(records)

    # If neither is available, raise a clear error
    raise RuntimeError("VectorStore has no 'upsert' or 'add_texts' method.")


def write_chunk_cache(cache_path: Path, records: List[Dict[str, Any]]) -> int:
    """
    JSONL shape expected by app.bm25.BM25Index loader.
    Each line includes: doc_id, chunk_id, text, source, rel_path, metadata.
    """
    if not records:
        return 0

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with cache_path.open("w", encoding="utf-8") as f:
        for r in records:
            m = r.get("metadata", {}) or {}
            row = {
                "doc_id": m.get("doc_id"),
                "chunk_id": m.get("chunk_id"),
                "text": r.get("text", ""),
                "source": m.get("source") or m.get("rel_path"),
                "rel_path": m.get("rel_path"),
                "metadata": m,
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(records)


def ingest(cfg: Dict[str, Any]) -> Tuple[int, int]:
    """
    Returns: (num_files, num_chunks)
    """
    project_root = Path(_cfg_get(cfg, "PROJECT_ROOT", _cfg_get(cfg, "project_root", "."))).resolve()
    data_dir = Path(
        _cfg_get(
            cfg,
            "ingest.data_dir",
            _cfg_get(cfg, "ingestion.data_raw_dir", "./data/raw"),
        )
    ).resolve()
    patterns = _cfg_get(cfg, "ingest.file_glob", None)
    if not patterns:
        exts = _cfg_get(cfg, "ingestion.allowed_ext", [".md", ".pdf", ".srt", ".txt"])
        patterns = [f"**/*{ext}" for ext in exts]
    cache_path = Path(_cfg_get(cfg, "store.chunk_cache", "./data/chunk_cache.jsonl")).resolve()

    files = discover_files(data_dir, patterns)
    if not files:
        print(f"No files found under {data_dir} matching {patterns}")
        return (0, 0)

    # Build all chunk records
    all_records: List[Dict[str, Any]] = []
    for p in files:
        recs = build_records_for_file(p, project_root=project_root, cfg=cfg)
        all_records.extend(recs)

    if not all_records:
        print("No chunks produced. Check file formats and chunking settings.")
        return (len(files), 0)

    # Upsert into vector store
    vs = VectorStore(cfg)
    upserted = upsert_to_vectorstore(vs, all_records)

    # Write BM25 cache
    cached = write_chunk_cache(cache_path, all_records)

    invalidate_all()
    print(f"Ingested {upserted} chunks from {len(files)} files into Chroma.")
    print(f"Wrote {cached} chunk rows to cache: {cache_path}")
    return (len(files), upserted)


# ----------------------------
# CLI
# ----------------------------
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", "-c", default="configs/rag.yaml")
    args = ap.parse_args()

    cfg = _load_cfg(args.config)
    ingest(cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
