# struct_cli/index.py

from __future__ import annotations
from pathlib import Path
from typing import Set, List
from .utils import sha256_bytes, read_text_raw, lang_for_file, write_jsonl

SKIP_NAMES = {
    "struct.index.jsonl","struct.chunks.jsonl","struct.md","struct.yml","struct.yaml", "struct.notes.json"
}
OUT_INDEX_NAME = "struct.index.jsonl"

def _module_of(path: str) -> str:
    parts = path.split("/")
    if len(parts) >= 2 and parts[0] == "src":
        return parts[1]
    if len(parts) >= 1:
        return parts[0]
    return "root"

def _tags_of(path: str) -> List[str]:
    tags=[]
    lower = path.lower()
    if "controller" in lower: tags.append("controller")
    if "usecase" in lower or "usecases" in lower: tags.append("usecase")
    if "repo" in lower or "repository" in lower: tags.append("repository")
    if "service" in lower: tags.append("service")
    if "routes" in lower or "router" in lower: tags.append("routes")
    return tags

def build_index_jsonl(root: Path, paths: Set[str], ignores: List[str], negs: List[str], cfg) -> Path:
    rows=[]
    sel_exts = {e.lower() for e in (cfg.selected_exts or [])}
    for rel in sorted(paths):
        absf = (root / rel)
        if absf.is_dir():
            continue
        if absf.name in SKIP_NAMES:
            continue
        if sel_exts and absf.suffix.lower() not in sel_exts:
            continue
        try:
            st = absf.stat()
            if st.st_size > cfg.max_bytes_per_file:
                continue
        except Exception:
            continue

        # 1 leitura só
        try:
            data = absf.read_bytes()
        except Exception:
            continue
        size = len(data)
        digest = sha256_bytes(data)
        # linhas (barato): tenta UTF-8, senão latin-1
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("latin-1")
        lines = text.count("\n") + (1 if text else 0)

        rows.append({
            "path": rel,
            "lang": lang_for_file(absf),
            "module": _module_of(rel),
            "size": size,
            "lines": lines,
            "sha256": digest,
            "tags": _tags_of(rel)
        })
    outp = root / OUT_INDEX_NAME
    write_jsonl(outp, rows)
    return outp