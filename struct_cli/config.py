# /config.py

from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import yaml

@dataclass
class Config:
    includes: list[str] = field(default_factory=list)
    excludes: list[str] = field(default_factory=list)
    selected_exts: list[str] = field(default_factory=lambda: [".rs",".ts",".tsx",".py",".json",".toml",".yml",".yaml",".sh",".tf",".js",".jsx",".css",".php"])
    max_bytes_per_file: int = 250_000
    chunk_max_chars: int = 2000
    chunk_overlap: int = 200
    redact_secrets: bool = True

def load_config(root: Path, ns=None) -> Config:
    cfg = Config()
    confp = root / "struct.yaml"
    if confp.exists():
        data = yaml.safe_load(confp.read_text(encoding="utf-8")) or {}
        cfg.includes = list(data.get("includes", cfg.includes))
        cfg.excludes = list(data.get("excludes", cfg.excludes))
        cfg.selected_exts = list(data.get("selected_exts", cfg.selected_exts))
        cfg.max_bytes_per_file = int(data.get("max_bytes_per_file", cfg.max_bytes_per_file))
        chunk = data.get("chunk", {})
        cfg.chunk_max_chars = int(chunk.get("max_chars", cfg.chunk_max_chars))
        cfg.chunk_overlap   = int(chunk.get("overlap", cfg.chunk_overlap))
        cfg.redact_secrets  = bool(data.get("redact_secrets", cfg.redact_secrets))
    return cfg