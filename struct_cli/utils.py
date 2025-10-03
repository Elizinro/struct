# struct_cli/utils.py

from __future__ import annotations
import fnmatch, hashlib, json, re
from pathlib import Path
from typing import List, Tuple, Dict

DEFAULT_IGNORES = {
    "__pycache__", ".DS_Store", ".git", ".idea", ".vscode",
    "node_modules", "target", ".venv", ".ruff_cache",
    ".pytest_cache", "dist", "build", "coverage"
}

LANG_BY_EXT: Dict[str, str] = {
    ".py":"python",".rs":"rust",".ts":"ts",".tsx":"tsx",".js":"js",".jsx":"jsx",
    ".json":"json",".toml":"toml",".yml":"yaml",".yaml":"yaml",".md":"markdown",
    ".css":"css",".tf":"terraform",".sh":"shell",".php":"php"
}

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def pick_fence(content: str) -> str:
    max_run = 0; run = 0
    for ch in content:
        if ch=="`": run += 1; max_run = max(max_run, run)
        else: run = 0
    return "`" * max(3, max_run+1)

def read_text_raw(path: Path) -> str:
    data = path.read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")

def lang_for_file(path: Path) -> str:
    return LANG_BY_EXT.get(path.suffix.lower(), "")

def write_jsonl(path: Path, rows):
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

def load_ignore_file(path: Path) -> Tuple[List[str], List[str]]:
    ig, neg = [], []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            r = line.strip()
            if not r or r.startswith("#"): continue
            if r.startswith("!"): neg.append(r[1:].strip())
            else: ig.append(r)
    return ig, neg

def _has_wildcards(pat: str) -> bool:
    return any(ch in pat for ch in "*?[]")

def match_any(patterns: List[str], rel: str) -> bool:
    rel = rel.replace("\\", "/").lstrip("./")
    base = rel.split("/")[-1]
    for pat in patterns:
        if not pat: continue
        p = pat.strip().lstrip("./")
        if p.endswith("/"):
            d = p.rstrip("/")
            if rel == d or rel.startswith(d + "/") or f"/{d}/" in ("/" + rel + "/"):
                return True
            continue
        if fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(base, p):
            return True
        if not _has_wildcards(p):
            if rel == p or rel.startswith(p + "/") or f"/{p}/" in ("/" + rel + "/"):
                return True
    return False

def should_ignore(rel: str, ignores: List[str], neg: List[str]) -> bool:
    rel = rel.replace("\\", "/").lstrip("./")
    if match_any(neg, rel): return False
    if match_any(ignores, rel): return True
    if match_any(list(DEFAULT_IGNORES), rel): return True
    return False

SECRET_PAT = re.compile(r"(?i)(aws_|jwt|secret|token|apikey|private_key|ssh-rsa|BEGIN (?:RSA|EC) PRIVATE KEY)[^\n]{8,}")

def redact_secrets(text: str) -> str:
    return SECRET_PAT.sub("[REDACTED]", text)