# struct_cli/config.py

from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from importlib.resources import files
import sys

try:
    import yaml  # PyYAML deve estar empacotado no .exe
except Exception as e:
    # Em último caso segue sem YAML (usa defaults)
    yaml = None

DEFAULT_CFG_BASENAME = "struct.yml"
ASSET_DEFAULT_NAME = "default_struct.yml"

@dataclass
class Config:
    includes: list[str] = field(default_factory=list)
    excludes: list[str] = field(default_factory=list)
    selected_exts: list[str] = field(default_factory=lambda: [
        ".rs", ".ts", ".tsx", ".py", ".json", ".toml",
        ".yml", ".yaml", ".sh", ".tf", ".js", ".jsx", ".css", ".php"
    ])
    max_bytes_per_file: int = 250_000
    chunk_max_chars: int = 2000
    chunk_overlap: int = 200
    redact_secrets: bool = True

def _read_asset_default() -> str:
    try:
        return files("struct_cli.assets").joinpath(ASSET_DEFAULT_NAME).read_text(encoding="utf-8")
    except Exception:
        # fallback mínimo
        return (
            "includes: []\n"
            "excludes: ['.git/', 'node_modules/', 'target/', '.venv/']\n"
            "selected_exts: ['.rs','.ts','.tsx','.py','.json','.toml','.yml','.yaml','.sh','.tf','.js','.jsx','.css','.php']\n"
            "max_bytes_per_file: 250000\n"
            "chunk:\n"
            "  max_chars: 2000\n"
            "  overlap: 200\n"
            "redact_secrets: true\n"
        )

def _find_or_create_config_path(root: Path) -> Path:
    # 1) Se já existir, usa
    for name in ("struct.yml", "struct.yaml"):
        p = root / name
        if p.exists():
            return p
    # 2) Cria struct.yml com o default
    dest = root / DEFAULT_CFG_BASENAME
    dest.write_text(_read_asset_default(), encoding="utf-8")
    return dest

def load_config(root: Path, ns=None) -> Config:
    cfg = Config()
    confp = _find_or_create_config_path(root)

    if yaml is None:
        # Sem PyYAML no ambiente — mantém defaults
        return cfg

    try:
        data = yaml.safe_load(confp.read_text(encoding="utf-8")) or {}
    except Exception:
        data = {}

    # Mapear chaves
    cfg.includes = list(dict.fromkeys(data.get("includes", cfg.includes)))
    cfg.excludes = list(dict.fromkeys(data.get("excludes", cfg.excludes)))
    cfg.selected_exts = list(dict.fromkeys(data.get("selected_exts", cfg.selected_exts)))
    cfg.max_bytes_per_file = int(data.get("max_bytes_per_file", cfg.max_bytes_per_file))

    chunk = data.get("chunk", {}) or {}
    cfg.chunk_max_chars = int(chunk.get("max_chars", cfg.chunk_max_chars))
    cfg.chunk_overlap   = int(chunk.get("overlap", cfg.chunk_overlap))

    cfg.redact_secrets  = bool(data.get("redact_secrets", cfg.redact_secrets))
    return cfg