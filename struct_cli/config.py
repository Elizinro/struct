# struct_cli/config.py

from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from importlib import resources
import yaml

ASSET_PKG = "struct_cli.assets"
ASSET_NAME = "default_struct.yml"

@dataclass
class Config:
    includes: list[str] = field(default_factory=list)
    excludes: list[str] = field(default_factory=list)
    selected_exts: list[str] = field(default_factory=lambda: [".rs",".ts",".tsx",".py",".json",".toml",".yml",".yaml",".sh",".tf",".js",".jsx",".css",".php"])
    max_bytes_per_file: int = 250_000
    chunk_max_chars: int = 2000
    chunk_overlap: int = 200
    redact_secrets: bool = True
    # novos: podem vir do YAML; se None, a CLI decide
    inline_files: bool | None = None
    emit_index: bool | None = None
    emit_chunks: bool | None = None

def _ensure_struct_yaml(root: Path) -> Path:
    # Preferir struct.yml; aceitar struct.yaml legado
    yml = root / "struct.yml"
    yaml_p = root / "struct.yaml"
    if yml.exists():
        return yml
    if yaml_p.exists():
        return yaml_p
    # criar primeiro struct.yml
    try:
        data = resources.files(ASSET_PKG).joinpath(ASSET_NAME).read_text(encoding="utf-8")
    except Exception:
        data = (
            "includes: []\n"
            "excludes: ['.git/','node_modules/','target/','.venv/','dist/','build/','struct.index.jsonl','struct.chunks.jsonl','struct.md','struct.yml','estrutura.index.jsonl','estrutura.chunks.jsonl','estrutura.md','struct.yaml']\n"
            "selected_exts: ['.rs','.ts','.tsx','.py','.json','.toml','.yml','.yaml','.sh','.tf','.js','.jsx','.css','.php']\n"
            "inline_files: false\n"
            "emit_index: true\n"
            "emit_chunks: true\n"
            "max_bytes_per_file: 250000\n"
            "chunk:\n  max_chars: 2000\n  overlap: 200\n"
            "redact_secrets: true\n"
        )
    yml.write_text(data, encoding="utf-8")
    return yml

def load_config(root: Path, ns=None) -> Config:
    cfg = Config()
    confp = _ensure_struct_yaml(root)
    data = yaml.safe_load(confp.read_text(encoding="utf-8")) or {}
    cfg.includes = list(data.get("includes", cfg.includes))
    cfg.excludes = list(data.get("excludes", cfg.excludes))
    cfg.selected_exts = list(data.get("selected_exts", cfg.selected_exts))
    cfg.max_bytes_per_file = int(data.get("max_bytes_per_file", cfg.max_bytes_per_file))
    chunk = data.get("chunk", {})
    cfg.chunk_max_chars = int(chunk.get("max_chars", cfg.chunk_max_chars))
    cfg.chunk_overlap   = int(chunk.get("overlap", cfg.chunk_overlap))
    cfg.redact_secrets  = bool(data.get("redact_secrets", cfg.redact_secrets))
    # booleans opcionais vindos do config
    if "inline_files" in data: cfg.inline_files = bool(data["inline_files"])
    if "emit_index"  in data: cfg.emit_index  = bool(data["emit_index"])
    if "emit_chunks" in data: cfg.emit_chunks = bool(data["emit_chunks"])
    return cfg