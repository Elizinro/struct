# struct_cli/chunk.py

from __future__ import annotations
from pathlib import Path
from typing import Iterable, List, Optional, Set
from .utils import read_text_raw, write_jsonl, lang_for_file, sha256_bytes, redact_secrets

def chunk_text(text: str, max_chars=2000, overlap=200) -> List[str]:
    i, n = 0, len(text)
    out=[]
    while i < n:
        j = min(n, i + max_chars)
        k = text.rfind("\n\n", i, j)
        if k == -1: k = text.rfind("\n", i, j)
        if k == -1: k = j
        out.append(text[i:k])
        i = max(k - overlap, k)
    return out

def _module_of(rel: str) -> str:
    parts = rel.split("/")
    if len(parts) >= 2 and parts[0] == "src": return parts[1]
    return parts[0] if parts else "root"

def build_chunks_jsonl(root: Path,
                       paths: Optional[Set[str]],
                       cfg,
                       out_path: Path,
                       max_chars: Optional[int]=None,
                       overlap: Optional[int]=None,
                       files_whitelist: Optional[List[str]]=None) -> Path:
    rows=[]
    if paths is None:
        # full scan by walking
        paths = set()
        for p in root.rglob("*"):
            if p.is_file():
                rel = str(p.relative_to(root)).replace("\\","/")
                paths.add(rel)
    mx = max_chars or cfg.chunk_max_chars
    ov = overlap   or cfg.chunk_overlap
    for rel in sorted(paths):
        absf = (root / rel)
        if not absf.is_file(): continue
        if files_whitelist and str(absf) not in [str(root / f) for f in files_whitelist]:
            continue
        try:
            text = read_text_raw(absf)
        except Exception:
            continue
        if cfg.redact_secrets:
            text = redact_secrets(text)
        chunks = chunk_text(text, mx, ov)
        for idx, c in enumerate(chunks):
            rows.append({
                "chunk_id": f"{rel}#{idx}",
                "path": rel,
                "lang": lang_for_file(absf),
                "module": _module_of(rel),
                "start_line": None,
                "end_line": None,
                "chunk_index": idx,
                "chunk_total": len(chunks),
                "sha256": sha256_bytes(absf.read_bytes()),
                "tags": [],
                "content": c
            })
    write_jsonl(out_path, rows)
    return out_path