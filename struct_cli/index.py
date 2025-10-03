# struct_cli/index.py

from __future__ import annotations
from pathlib import Path
from typing import Set, List, Dict
from .utils import sha256_bytes, read_text_raw, lang_for_file, write_jsonl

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
    for rel in sorted(paths):
        absf = (root / rel)
        if absf.is_dir(): continue
        try:
            data = absf.read_bytes()
        except Exception:
            continue
        size = len(data)
        lang = lang_for_file(absf)
        lines = 0
        try:
            lines = read_text_raw(absf).count("\n")+1
        except Exception:
            pass
        rows.append({
            "path": rel, "lang": lang, "module": _module_of(rel),
            "size": size, "lines": lines, "sha256": sha256_bytes(data),
            "tags": _tags_of(rel)
        })
    outp = root / "estrutura.index.jsonl"
    write_jsonl(outp, rows)
    return outp