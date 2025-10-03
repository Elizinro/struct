# struct_cli/filtering.py

from __future__ import annotations
from pathlib import Path
import json, subprocess, re
from typing import Optional


def _load_index(root: Path) -> list[dict]:
    for candidate in ("struct.index.jsonl"):
        p = root / candidate
        if p.exists():
            out=[]
            for line in p.read_text(encoding="utf-8").splitlines():
                if not line.strip(): continue
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
            return out
    return []

def _git_changed(root: Path, since: Optional[str], only_changed: bool) -> set[str]:
    files=set()
    try:
        if only_changed:
            cmd = ["git","diff","--name-only"]
        elif since:
            cmd = ["git","diff","--name-only", since]
        else:
            return files
        res = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=False)
        for ln in res.stdout.splitlines():
            if ln.strip():
                files.add(ln.replace("\\","/"))
    except Exception:
        pass
    return files

def run_filters(root: Path, module=None, exts=None, glob=None, contains=None, regex=None, since=None, only_changed=False, json_out=False):
    idx = _load_index(root)
    if not idx:
        # fallback: walk basic
        for p in root.rglob("*.*"):
            rel = str(p.relative_to(root)).replace("\\","/")
            idx.append({"path": rel, "module": rel.split("/")[1] if rel.startswith("src/") and len(rel.split("/"))>1 else rel.split("/")[0], "lang": p.suffix.lstrip(".")})
    changed = _git_changed(root, since, only_changed)
    out=[]
    rx = re.compile(regex, re.I) if regex else None
    for it in idx:
        p = it["path"]
        if module and it.get("module") != module: continue
        if exts:
            if not any(p.lower().endswith("." + e.strip().lower()) for e in exts): continue
        if glob:
            import fnmatch
            if not fnmatch.fnmatch(p, glob): continue
        if changed and p not in changed: continue
        if contains:
            try:
                text = (root / p).read_text(encoding="utf-8", errors="ignore")
                if contains.lower() not in text.lower(): continue
            except Exception:
                continue
        if rx:
            try:
                text = (root / p).read_text(encoding="utf-8", errors="ignore")
                if not rx.search(text): continue
            except Exception:
                continue
        out.append(it if json_out else p)
    return out