<!-- START:STRUCTURE -->
# Estrutura do projeto struct

## Árvore
├── 📁 checklist/
│   ├── 📁 add_file_name_in_header/
│   │   └── 📄 README.md
│   └── 📁 create_embedding/
│       └── 📄 README.md
├── 📁 projects/
│   ├── 📁 laravel/
│   ├── 📁 next/
│   └── 📁 rust/
├── 📁 struct_cli/
│   ├── 📁 assets/
│   │   ├── 📄 __init__.py
│   │   └── 📄 default_struct.yml
│   ├── 📄 __init__.py
│   ├── 📄 __main__.py
│   ├── 📄 chunk.py
│   ├── 📄 config.py
│   ├── 📄 deps.py
│   ├── 📄 filtering.py
│   ├── 📄 gui.py
│   ├── 📄 index.py
│   ├── 📄 render_md.py
│   ├── 📄 scan.py
│   ├── 📄 utils.py
│   └── 📄 viewer.py
├── 📄 .gitignore
├── 📄 build_struct.bat
├── 📄 README.md
├── 📄 requirements.txt
├── 📄 struct.chunks.jsonl.status.json
├── 📄 struct_gui_launcher.py
└── 📄 struct_launcher.py

## Detecção de arquitetura (heurística)
Arquitetura não conclusiva pelos arquivos.

## Notas (custom + heurísticas)
- .gitignore — asdsa
- checklist/add_file_name_in_header — asdsa
- checklist/add_file_name_in_header/README.md — Instruções do projeto.
- checklist/create_embedding — asdsa
- checklist/create_embedding/README.md — Instruções do projeto.
- README.md — Instruções do projeto.
- struct_cli/index.py — asdsa
- struct_cli/render_md.py — asdsa
- struct_cli/scan.py — asdsa
- struct_cli/utils.py — asdsa
- struct_cli/viewer.py — asdsa
- struct_gui_launcher.py — asdsa
- struct_launcher.py — asdsa

## Usado no projeto (auto)
### Python – requirements.txt
- pyyaml==6.0.2

## Files (selecionados)
- struct.chunks.jsonl.status.json
- struct_cli/__init__.py
- struct_cli/__main__.py
- struct_cli/assets/__init__.py
- struct_cli/assets/default_struct.yml
- struct_cli/chunk.py
- struct_cli/config.py
- struct_cli/deps.py
- struct_cli/filtering.py
- struct_cli/gui.py
- struct_cli/index.py
- struct_cli/render_md.py
- struct_cli/scan.py
- struct_cli/utils.py
- struct_cli/viewer.py
- struct_gui_launcher.py
- struct_launcher.py

### struct.chunks.jsonl.status.json
```json
{
  "out_file": "C:\\Users\\Pichau\\Desktop\\Abibibi\\General\\struct\\struct.chunks.jsonl",
  "total_files": 17,
  "done_files": 17,
  "written_rows": 66,
  "bytes_read": 47103,
  "elapsed_sec": 0.016,
  "eta_sec": 0.0,
  "last_file": "struct_launcher.py",
  "errors": 0,
  "chunk": {
    "max_chars": 2000,
    "overlap": 200
  }
}
```

### struct_cli/__init__.py
```python
# struct_cli/__init__.py

__all__ = []
```

### struct_cli/__main__.py
```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse, sys, json, re
from pathlib import Path

from .config import load_config
from .scan import (
    list_dir_tree, infer_architecture, load_notes, save_notes, build_notes,
    load_ignore_file, DEFAULT_NOTES_FILE,
    build_files_block_md
)
from .deps import build_used_block
from .render_md import render_section, write_marked_section
from .index import build_index_jsonl
from .chunk import build_chunks_jsonl
from .filtering import run_filters
from .viewer import print_file_with_lines

def _resolve_bool(ns_val, cfg_val: bool|None, default: bool) -> bool:
    # ns_val pode ser True/False/None (BooleanOptionalAction)
    if ns_val is not None:
        return bool(ns_val)
    if cfg_val is not None:
        return bool(cfg_val)
    return default

def cmd_generate(ns: argparse.Namespace) -> int:
    root = Path(ns.dir).resolve()
    cfg  = load_config(root, ns)

    # ignores
    git_ig, git_neg = ([], [])
    doc_ig, doc_neg = ([], [])
    if not ns.no_gitignore:
        git_ig, git_neg = load_ignore_file(root / ".gitignore")
    if not ns.no_dockerignore:
        doc_ig, doc_neg = load_ignore_file(root / ".dockerignore")
    ignores = list(dict.fromkeys([*git_ig, *doc_ig, *cfg.excludes]))
    negs    = list(dict.fromkeys([*git_neg, *doc_neg, *cfg.includes]))

    tree_text, paths = list_dir_tree(root, ignores, negs)
    arch_text = infer_architecture(paths)

    # notas — migração de legado se necessário
    notes_path = root / ns.notes_file
    notes = load_notes(notes_path)
    changed = False
    for rel in paths:
        if rel not in notes:
            notes[rel] = ""
            changed = True
    stale = [k for k in list(notes.keys()) if k not in paths]
    if stale:
        for k in stale:
            del notes[k]
        changed = True
    if changed:
        save_notes(notes_path, notes)

    notes_list, pending = build_notes(paths, notes)
    used_block = build_used_block(root)

    inline_files = _resolve_bool(ns.inline_files, cfg.inline_files, False)
    if inline_files:
        files_block = build_files_block_md(paths, root, cfg)
    else:
        files_block = "_Arquivos listados no índice (use --emit-index para gerar struct.index.jsonl)._"

    section = render_section(
        root.name, tree_text, arch_text, notes_list, pending, used_block, files_block, notes_file=ns.notes_file
    )
    write_marked_section(root / ns.out, section, overwrite=True)

    do_index  = _resolve_bool(ns.emit_index,  cfg.emit_index,  True)
    do_chunks = _resolve_bool(ns.emit_chunks, cfg.emit_chunks, False)

    if do_index:
        build_index_jsonl(root, paths, ignores, negs, cfg)
    if do_chunks:
        build_chunks_jsonl(root, paths, cfg, out_path=root / "struct.chunks.jsonl")

    print(f"✅ Estrutura atualizada em: {ns.out}")
    if ignores: print(f"• Ignorando: {ignores}")
    if negs:    print(f"• Negações: {negs}")
    if changed: print(f"• Notas sincronizadas em: {notes_path.name}")
    if do_index:  print("• Gerado: struct.index.jsonl")
    if do_chunks: print("• Gerado: struct.chunks.jsonl")
    return 0

def cmd_filter(ns: argparse.Namespace) -> int:
    root = Path(ns.dir).resolve()
    out = run_filters(
        root,
        module=ns.module,
        exts=(ns.ext.split(",") if ns.ext else None),
        glob=ns.path,
        contains=ns.contains,
        regex=ns.regex,
        since=ns.since,
        only_changed=ns.changed,
        json_out=ns.json
    )
    if ns.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for p in out:
            print(p)
    return 0

def cmd_view(ns: argparse.Namespace) -> int:
    root = Path(ns.dir).resolve()
    path = (root / ns.path).resolve()
    start, end = None, None
    if ns.lines:
        m = re.match(r"(\d+):(\d+)", ns.lines)
        if m:
            start, end = int(m.group(1)), int(m.group(2))
    print_file_with_lines(path, start, end)
    return 0

def cmd_embed(ns: argparse.Namespace) -> int:
    root = Path(ns.dir).resolve()
    cfg = load_config(root, ns)
    files = None
    if ns.filter:
        res = run_filters(
            root,
            module=ns.module,
            exts=(ns.ext.split(",") if ns.ext else None),
            glob=ns.path,
            contains=ns.contains,
            regex=ns.regex,
            since=ns.since,
            only_changed=ns.changed,
            json_out=False
        )
        files = [str(Path(f)) for f in res]

    out_file = root / ns.out
    build_chunks_jsonl(
        root, None, cfg, out_path=out_file,
        max_chars=ns.max_chars, overlap=ns.overlap,
        files_whitelist=files
    )
    print(f"✅ Chunks salvos em: {out_file}")
    return 0

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser("struct", description="Gera struct.md, índice e chunks para RAG.")
    sp = ap.add_subparsers(dest="cmd", required=True)

    Bool = argparse.BooleanOptionalAction

    g = sp.add_parser("generate", help="Gera struct.md, índice e chunks.")
    g.add_argument("--dir", default=".", help="Diretório raiz")
    g.add_argument("--out", default="struct.md", help="Arquivo Markdown de saída")
    g.add_argument("--notes-file", default=DEFAULT_NOTES_FILE, help="Arquivo de notas custom")
    g.add_argument("--no-dockerignore", action="store_true")
    g.add_argument("--no-gitignore", action="store_true")
    # tri-state: se ausente, usamos config.yml; se nem lá tiver, usamos default
    g.add_argument("--emit-index", action=Bool, default=None, help="Gerar (ou não) struct.index.jsonl")
    g.add_argument("--emit-chunks", action=Bool, default=None, help="Gerar (ou não) struct.chunks.jsonl")
    g.add_argument("--inline-files", action=Bool, default=None, help="Colar conteúdo de arquivos no MD")
    g.set_defaults(func=cmd_generate)

    f = sp.add_parser("filter", help="Filtra arquivos via índice / heurística.")
    f.add_argument("--dir", default=".", help="Diretório raiz")
    f.add_argument("--module", help="Ex.: api, domains, infra...")
    f.add_argument("--ext", help="Ex.: rs,ts,py (separado por vírgula)")
    f.add_argument("--path", dest="path", help="Glob: ex. 'src/**/usecases/*.rs'")
    f.add_argument("--contains", help="Texto a buscar (case-insensitive)")
    f.add_argument("--regex", help="Regex a buscar")
    f.add_argument("--since", help="Desde (git): ex. HEAD~10, '2024-01-01'")
    f.add_argument("--changed", action="store_true", help="Somente arquivos alterados (git)")
    f.add_argument("--json", action="store_true", help="Saída JSON")
    f.set_defaults(func=cmd_filter)

    v = sp.add_parser("view", help="Exibe arquivo com numeração de linhas.")
    v.add_argument("--dir", default=".")
    v.add_argument("--path", required=True)
    v.add_argument("--lines", help="Faixa, ex.: 1:200")
    v.set_defaults(func=cmd_view)

    e = sp.add_parser("embed", help="Exporta chunks para embeddings (JSONL).")
    e.add_argument("--dir", default=".")
    e.add_argument("--out", default="struct.chunks.jsonl")
    e.add_argument("--max-chars", type=int, default=2000)
    e.add_argument("--overlap", type=int, default=200)
    e.add_argument("--filter", action="store_true", help="Aplicar filtros abaixo")
    e.add_argument("--module")
    e.add_argument("--ext")
    e.add_argument("--path")
    e.add_argument("--contains")
    e.add_argument("--regex")
    e.add_argument("--since")
    e.add_argument("--changed", action="store_true")
    e.set_defaults(func=cmd_embed)

    return ap

def main(argv=None) -> int:
    ap = build_parser()
    ns = ap.parse_args(argv)
    return ns.func(ns)

if __name__ == "__main__":
    sys.exit(main())
```

### struct_cli/assets/__init__.py
```python
__all__ = []
```

### struct_cli/assets/default_struct.yml
```yaml
includes: []
excludes:
  - .git/
  - node_modules/
  - target/
  - .venv/
  - dist/
  - build/
  - struct.index.jsonl
  - struct.chunks.jsonl
  - struct.notes.json
  - struct.md
  - struct.yml
  - "*.png"
  - "*.jpg"
  - "*.jpeg"
  - "*.gif"
  - "*.webp"
  - "*.ico"
  - "*.pdf"
  - "*.zip"
  - "*.7z"
  - "*.gz"
  - "*.rar"
  - "*.mp3"
  - "*.mp4"
  - "*.mov"
  - "*.avi"
  - "*.wav"
  - "*.exe"
  - "*.dll"
  - "*.so"
  - "*.dylib"
selected_exts: [ .rs, .py, .ts, .js, .tsx, .jsx, .json, .yml, .yaml, .toml, .tf, .sh, .css, .php ]
inline_files: true
emit_index:  true
emit_chunks: true
max_bytes_per_file: 250000
chunk:
  max_chars: 2000
  overlap: 200
redact_secrets: true
```

### struct_cli/chunk.py
```python
# struct_cli/chunk.py

from __future__ import annotations
from pathlib import Path
from typing import List, Optional, Set
import json, sys, time, traceback

from .utils import lang_for_file, sha256_bytes, redact_secrets

SKIP_NAMES = {
    "struct.index.jsonl","struct.chunks.jsonl","struct.md","struct.yml","struct.yaml",
    "struct.notes.json"
}

def chunk_text(text: str, max_chars=2000, overlap=200) -> List[str]:
    # sane defaults
    if max_chars <= 0:
        max_chars = 1
    if overlap < 0:
        overlap = 0

    n = len(text)
    if n == 0:
        return []

    out: List[str] = []
    i = 0
    while i < n:
        j = min(n, i + max_chars)

        # NÃO procure a partir de 'i' (pode voltar i); use i+1
        k = text.rfind("\n\n", i + 1, j)
        if k == -1:
            k = text.rfind("\n", i + 1, j)

        if k == -1 or k <= i:
            k = j

        # segurança extra: se ainda assim não avançar, force 1 char
        if k <= i:
            k = min(n, i + 1)

        # fatia
        chunk = text[i:k]
        if chunk:  # evita appendar vazio
            out.append(chunk)

        # calcula próximo início com overlap, garantindo avanço
        next_i = max(0, k - overlap)
        if next_i <= i:
            next_i = k
        i = next_i

    return out

def _module_of(rel: str) -> str:
    parts = rel.split("/")
    if len(parts) >= 2 and parts[0] == "src": return parts[1]
    return parts[0] if parts else "root"

def _fmt_bytes(n: int) -> str:
    units = ["B","KB","MB","GB","TB"]; i = 0; f = float(n)
    while f >= 1024 and i < len(units)-1: f /= 1024.0; i += 1
    return f"{f:.1f} {units[i]}"

def build_chunks_jsonl(root: Path,
                       paths: Optional[Set[str]],
                       cfg,
                       out_path: Path,
                       max_chars: Optional[int]=None,
                       overlap: Optional[int]=None,
                       files_whitelist: Optional[List[str]]=None,
                       progress: bool=True,
                       status_every: float=1.0) -> Path:
    """
    Escreve streaming o struct.chunks.jsonl + telemetria:
      - stderr com progresso (files/rows/bytes/elapsed/eta)
      - <out>.status.json com os contadores
      - <out>.errors.log com stacktrace por arquivo problemático
    """
    # ATENÇÃO: se 'paths' vier None, ele varre tudo sem .gitignore/.dockerignore.
    # Passe 'paths' do __main__ (já filtrado) para não ficar lento.
    if paths is None:
        paths = set()
        for p in root.rglob("*"):
            if p.is_file():
                rel = str(p.relative_to(root)).replace("\\","/")
                paths.add(rel)

    out_abs = out_path.resolve()
    mx = max_chars or cfg.chunk_max_chars
    ov = overlap   or cfg.chunk_overlap

    sel_exts = {e.lower() for e in (cfg.selected_exts or [])}
    wl_abs = set(str((root / f).resolve()) for f in (files_whitelist or []))

    # filtra candidatos
    candidates = []
    for rel in sorted(paths):
        absf = (root / rel)
        if not absf.is_file():              continue
        if wl_abs and str(absf.resolve()) not in wl_abs: continue
        if absf.name in SKIP_NAMES:         continue
        if sel_exts and absf.suffix.lower() not in sel_exts: continue
        try:
            st = absf.stat()
            if st.st_size > cfg.max_bytes_per_file: continue
        except Exception:
            continue
        if absf.resolve() == out_abs:       continue
        candidates.append(rel)

    total = len(candidates)
    print(f"[chunks] preparando {total} arquivos…", file=sys.stderr, flush=True)

    # --- counters (INICIALIZADOS!) ---
    t0 = time.monotonic()
    last_tick = 0.0
    done_files = 0
    written_rows = 0
    bytes_read = 0
    err_count = 0
    last_file = None

    status_path = out_path.with_suffix(out_path.suffix + ".status.json")
    errors_path = out_path.with_suffix(out_path.suffix + ".errors.log")

    def write_status(force=False):
        nonlocal last_tick
        if not progress: return
        now = time.monotonic()
        if not force and (now - last_tick) < status_every:
            return
        elapsed = now - t0
        speed_f = (done_files / elapsed) if elapsed > 0 else 0.0
        eta = ((total - done_files) / speed_f) if speed_f > 0 else None
        data = {
            "out_file": str(out_path),
            "total_files": total,
            "done_files": done_files,
            "written_rows": written_rows,
            "bytes_read": bytes_read,
            "elapsed_sec": round(elapsed, 3),
            "eta_sec": round(eta, 1) if eta is not None else None,
            "last_file": last_file,
            "errors": err_count,
            "chunk": {"max_chars": mx, "overlap": ov},
        }
        try:
            with open(status_path, "w", encoding="utf-8") as sf:
                json.dump(data, sf, ensure_ascii=False, indent=2)
        except Exception:
            pass
        last_tick = now
        print(
            f"[chunks] {done_files}/{total} files | rows={written_rows} | "
            f"bytes={_fmt_bytes(bytes_read)} | elapsed={elapsed:.1f}s"
            + (f" | eta={eta:.1f}s" if eta is not None else ""),
            file=sys.stderr, flush=True
        )

    # zera saída e logs
    out_path.write_text("", encoding="utf-8")
    try:
        with open(errors_path, "w", encoding="utf-8") as ef:
            ef.write("")
    except Exception:
        pass

    # escrita streaming
    with out_path.open("a", encoding="utf-8") as f:
        for rel in candidates:
            last_file = rel
            absf = root / rel
            try:
                data = absf.read_bytes()
                bytes_read += len(data)
            except Exception as e:
                err_count += 1
                msg = f"[error] read_bytes: {rel} :: {e.__class__.__name__}: {e}"
                print(msg, file=sys.stderr, flush=True)
                try:
                    with open(errors_path, "a", encoding="utf-8") as ef:
                        ef.write(msg + "\n" + "".join(traceback.format_exc()) + "\n")
                except Exception:
                    pass
                write_status()
                continue

            # decode com fallback
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                text = data.decode("latin-1")

            if getattr(cfg, "redact_secrets", True):
                text = redact_secrets(text)

            digest = sha256_bytes(data)
            try:
                chunks = chunk_text(text, mx, ov)
            except Exception as e:
                err_count += 1
                msg = f"[error] chunk_text: {rel} :: {e.__class__.__name__}: {e}"
                print(msg, file=sys.stderr, flush=True)
                try:
                    with open(errors_path, "a", encoding="utf-8") as ef:
                        ef.write(msg + "\n" + "".join(traceback.format_exc()) + "\n")
                except Exception:
                    pass
                write_status()
                continue

            for idx, c in enumerate(chunks):
                row = {
                    "chunk_id": f"{rel}#{idx}",
                    "path": rel,
                    "lang": lang_for_file(absf),
                    "module": _module_of(rel),
                    "start_line": None,
                    "end_line": None,
                    "chunk_index": idx,
                    "chunk_total": len(chunks),
                    "sha256": digest,
                    "tags": [],
                    "content": c
                }
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                written_rows += 1

            done_files += 1
            write_status()

    write_status(force=True)
    print(f"[chunks] pronto: {out_path}", file=sys.stderr, flush=True)
    return out_path
```

### struct_cli/config.py
```python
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
```

### struct_cli/deps.py
```python
# struct_cli/deps.py

from __future__ import annotations
from pathlib import Path
import json, re

def parse_package_json(path: Path) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    lines = []
    for key in ("dependencies","devDependencies","peerDependencies","optionalDependencies"):
        deps = data.get(key) or {}
        if deps:
            lines.append(f"### Node – {key}")
            for name in sorted(deps.keys(), key=str.lower):
                ver = str(deps[name])
                lines.append(f"- {name} {ver}")
    return lines

def _cargo_extract_kv(rest: str) -> str:
    v = re.search(r'version\s*=\s*"([^"]+)"', rest)
    if v: return f'@{v.group(1)}'
    g = re.search(r'git\s*=\s*"([^"]+)"', rest)
    if g: return f'(git:{g.group(1)})'
    p = re.search(r'path\s*=\s*"([^"]+)"', rest)
    if p: return f'(path:{p.group(1)})'
    return ""

def parse_cargo_toml(path: Path) -> list[str]:
    if not path.exists(): return []
    out = []; current = None
    valid = {"dependencies","dev-dependencies","build-dependencies"}
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"): continue
        m = re.match(r"\[([^\]]+)\]", s)
        if m:
            sec = m.group(1).strip()
            current = sec if sec in valid else None
            if current: out.append(f"### Rust – {current}")
            continue
        if not current or "=" not in s: continue
        name, rest = s.split("=",1)
        name = name.strip().strip('"'); rest = rest.strip()
        if name=="package": continue
        if rest.startswith('"'):
            ver = rest.strip().strip('"')
            out.append(f"- {name} @{ver}")
        elif rest.startswith("{"): out.append(f"- {name} {_cargo_extract_kv(rest)}".rstrip())
        else: out.append(f"- {name} {rest}")
    return out

def parse_requirements(path: Path) -> list[str]:
    if not path.exists(): return []
    out = ["### Python – requirements.txt"]
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"): continue
        if s.startswith("-r ") or s.startswith("--requirement "):
            out.append(f"- (include) {s}"); continue
        out.append(f"- {s}")
    return out

def parse_pyproject(path: Path) -> list[str]:
    if not path.exists(): return []
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []; current=None; buf=None
    interesting = {
        "tool.poetry.dependencies":"Python – Poetry dependencies",
        "tool.poetry.dev-dependencies":"Python – Poetry dev-dependencies",
        "tool.poetry.group.dev.dependencies":"Python – Poetry group.dev.dependencies",
        "project":"Python – PEP 621 project",
    }
    def flush():
        nonlocal buf
        if buf is not None and buf:
            out.append("### Python – project.dependencies")
            for it in buf:
                s = it.strip().strip('"').strip("'").rstrip(",")
                if s: out.append(f"- {s}")
        buf=None
    import re
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#"): continue
        m = re.match(r"\[([^\]]+)\]", s)
        if m:
            flush(); sec = m.group(1).strip()
            current = sec if sec in interesting else None
            continue
        if current == "project":
            if s.startswith("dependencies"):
                if "[" in s and "]" in s:
                    arr = s[s.find("[")+1:s.rfind("]")]
                    items = [x.strip() for x in arr.split(",")]
                    if items:
                        out.append("### Python – project.dependencies")
                        for it in items:
                            clean = it.strip().strip('"').strip("'")
                            out.append(f"- {clean}")
                elif s.endswith("["):
                    buf=[]
                continue
            if buf is not None:
                if s=="]": flush()
                else: buf.append(s)
                continue
        if current and current.startswith("tool.poetry"):
            if "=" in s:
                name, rest = s.split("=",1)
                name = name.strip().strip('"'); rest = rest.strip()
                if name.lower()=="python": continue
                human = rest.strip().strip('"').strip("'")
                if human.startswith("{") or human.startswith("["):
                    human = human.replace("{","").replace("}","").replace("[","").replace("]","").strip()
                header = interesting[current]
                if not out or not out[-1].startswith("### ") or header not in out[-1]:
                    out.append(f"### {header}")
                out.append(f"- {name} {human}")
    flush(); return out

def build_used_block(root: Path) -> str:
    sections: list[str] = []
    pkg = root / "package.json"
    cargo = root / "Cargo.toml"
    req  = root / "requirements.txt"
    pypr = root / "pyproject.toml"
    if pkg.exists():  sections.extend(parse_package_json(pkg))
    if cargo.exists():sections.extend(parse_cargo_toml(cargo))
    if req.exists():  sections.extend(parse_requirements(req))
    if pypr.exists(): sections.extend(parse_pyproject(pypr))
    if not sections:
        return "_Nenhum manifesto de dependências detectado (package.json / Cargo.toml / requirements.txt / pyproject.toml)._"
    return "\n".join(sections)
```

### struct_cli/filtering.py
```python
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
```

### struct_cli/gui.py
```python
# struct_cli/gui.py

from __future__ import annotations
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from .__main__ import cmd_generate
import argparse

def main():
    win = tk.Tk()
    win.title("struct – GUI simples")
    win.geometry("520x200")

    dir_var = tk.StringVar(value=str(Path(".").resolve()))
    out_var = tk.StringVar(value="struct.md")
    emit_index = tk.BooleanVar(value=True)
    emit_chunks= tk.BooleanVar(value=True)

    def pick_dir():
        d = filedialog.askdirectory()
        if d: dir_var.set(d)

    def run_generate():
        ns = argparse.Namespace(
            dir=dir_var.get(), out=out_var.get(), notes_file="struct.notes.json",
            no_dockerignore=False, no_gitignore=False,
            emit_index=True if emit_index.get() else False,
            emit_chunks=True if emit_chunks.get() else False,
            inline_files=False
        )
        try:
            cmd_generate(ns)
            messagebox.showinfo("OK", "struct.md gerado com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    tk.Label(win, text="Diretório:").grid(row=0, column=0, sticky="e", padx=6, pady=6)
    tk.Entry(win, textvariable=dir_var, width=48).grid(row=0, column=1, padx=6)
    tk.Button(win, text="Escolher…", command=pick_dir).grid(row=0, column=2, padx=6)

    tk.Label(win, text="Saída .md:").grid(row=1, column=0, sticky="e", padx=6)
    tk.Entry(win, textvariable=out_var, width=48).grid(row=1, column=1, padx=6)

    tk.Checkbutton(win, text="Gerar struct.index.jsonl", variable=emit_index).grid(row=2, column=1, sticky="w", padx=6)
    tk.Checkbutton(win, text="Gerar struct.chunks.jsonl", variable=emit_chunks).grid(row=3, column=1, sticky="w", padx=6)

    tk.Button(win, text="Gerar", command=run_generate).grid(row=4, column=1, pady=12)
    win.mainloop()

if __name__ == "__main__":
    main()
```

### struct_cli/index.py
```python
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
```

### struct_cli/render_md.py
```python
# struct_cli/render_md.py

from __future__ import annotations
import re

MARK_START = "<!-- START:STRUCTURE -->"
MARK_END   = "<!-- END:STRUCTURE -->"

def render_section(project: str, tree_text: str, arch_text: str,
                   notes: list[str], pend: list[str],
                   used_block: str, files_block: str, notes_file: str) -> str:
    notes_block = "\n".join(notes) if notes else "_Sem notas automáticas._"
    pend_block  = "\n".join(f"- {p}" for p in pend) if pend else "_Nenhum item pendente._"
    return f"""{MARK_START}
# Estrutura do projeto {project}

## Árvore
{tree_text}

## Detecção de arquitetura (heurística)
{arch_text}

## Notas (custom + heurísticas)
{notes_block}

## Usado no projeto (auto)
{used_block}

## Files (selecionados)
{files_block}

## Pendentes de descrição (edite {notes_file})
{pend_block}
{MARK_END}"""

def write_marked_section(out_file, section_text: str, overwrite: bool = True):
    """Se overwrite=True (padrão), zera e reescreve o arquivo inteiro.
       Se overwrite=False, substitui apenas o bloco START..END via regex."""
    if overwrite:
        out_file.write_text(section_text + "\n", encoding="utf-8")
        return

    # modo preservação (opcional): substitui somente a faixa marcada
    content = out_file.read_text(encoding="utf-8") if out_file.exists() else ""
    pattern = re.compile(re.escape(MARK_START) + r".*?" + re.escape(MARK_END), re.DOTALL)
    if pattern.search(content):
        newc = pattern.sub(section_text, content)
    else:
        newc = section_text + "\n"
    out_file.write_text(newc, encoding="utf-8")
```

### struct_cli/scan.py
```python
# struct_cli/scan.py

from __future__ import annotations
from pathlib import Path
from typing import Tuple, Set, Dict, List
from .utils import should_ignore, load_ignore_file, read_text_raw, pick_fence, lang_for_file
from .utils import DEFAULT_IGNORES as _DEFAULT_IGNORES

DEFAULT_NOTES_FILE = "struct.notes.json"

NOTE_MAP = {
    "src":"Código-fonte principal do serviço.",
    "api":"Rotas/controllers (camada de entrega HTTP).",
    "routes":"Definições de rotas/routers.",
    "controllers":"Orquestram request → use cases.",
    "domains":"Módulos de domínio (DDD).",
    "usecases":"Casos de uso/regra de aplicação (DDD/Clean).",
    "entities":"Entidades do domínio.",
    "infra":"Infraestrutura (db, adapters/clients externos).",
    "repositories":"Persistência/acesso a dados.",
    "db":"Conexão/config do banco, migrações.",
    "security":"AuthN/AuthZ, JWT, CORS, middlewares.",
    "shared":"Tipos/utilitários compartilhados.",
    "migrations":"Migrações do banco.",
    "tests":"Testes automatizados.",
    "Dockerfile":"Imagem Docker do serviço.",
    "docker-compose.yml":"Orquestração local de contêineres.",
    "Caddyfile":"Config do reverse proxy Caddy.",
    "Cargo.toml":"Manifesto Rust (deps/metadata).",
    ".env":"Variáveis de ambiente (não versionar).",
    ".env.local":"Overrides locais (não versionar).",
    ".env.example":"Exemplo de env para onboarding.",
    "README.md":"Instruções do projeto."
}

def list_dir_tree(root: Path, ignores: List[str], neg: List[str]) -> Tuple[str, Set[str]]:
    lines, paths = [], set()
    def walk(d: Path, prefix: str, rel_dir: str):
        try:
            entries = sorted(d.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except PermissionError:
            return
        filtered = []
        for e in entries:
            rel = f"{rel_dir}/{e.name}" if rel_dir else e.name
            if should_ignore(rel, ignores, neg):
                continue
            filtered.append(e)
        total = len(filtered)
        for i, e in enumerate(filtered):
            last = (i == total - 1)
            conn = "└── " if last else "├── "
            rel = f"{rel_dir}/{e.name}" if rel_dir else e.name
            paths.add(rel.replace("\\", "/"))
            if e.is_dir():
                lines.append(f"{prefix}{conn}📁 {e.name}/")
                walk(e, prefix + ("    " if last else "│   "), rel)
            else:
                lines.append(f"{prefix}{conn}📄 {e.name}")
    walk(root, "", "")
    return "\n".join(lines), paths

def infer_architecture(paths: Set[str]) -> str:
    p = {x.lower() for x in paths}
    def has(name: str) -> bool:
        for seg in p:
            base = seg.split("/")[-1]
            if base == name or seg.endswith("/"+name) or seg.startswith(name+"/"): return True
        return False
    ddd = has("domains") and (has("usecases") or has("entities")) and (has("infra") or has("repositories"))
    hexg = (has("adapters") or has("ports")) and (has("application") and has("domain") and (has("infrastructure") or has("infra")))
    layered = (has("controllers") and (has("services") or has("service")) and has("repositories")) or (has("api") and has("services"))
    if ddd and hexg: return "DDD + Hexagonal (Ports & Adapters)."
    if ddd:         return "DDD / Clean Architecture."
    if hexg:        return "Arquitetura Hexagonal (Ports & Adapters)."
    if layered:     return "Arquitetura em camadas (Controller → Service → Repository)."
    return "Arquitetura não conclusiva pelos arquivos."

def load_notes(path: Path) -> Dict[str, str]:
    if path.exists():
        import json
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}

def save_notes(path: Path, notes: Dict[str, str]):
    import json
    path.write_text(json.dumps(notes, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

def build_notes(paths: Set[str], custom_notes: Dict[str, str]) -> Tuple[List[str], List[str]]:
    exibiveis, pendentes = [], []
    for rel in sorted(paths, key=str.lower):
        base = rel.split("/")[-1]
        if custom_notes.get(rel, "").strip():
            exibiveis.append(f"- {rel} — {custom_notes[rel].strip()}")
        elif base in NOTE_MAP:
            exibiveis.append(f"- {rel} — {NOTE_MAP[base]}")
        else:
            pendentes.append(rel)
    return exibiveis, pendentes

def collect_selected_files(paths: Set[str]) -> List[str]:
    # só lista — conteúdos vão para JSONL
    SELECTED_EXTS = {".rs",".py",".json",".ts",".js",".tsx",".jsx",".css",".tf",".sh",".php",".toml",".yml",".yaml"}
    EXCL = {"package.json","Cargo.toml","requirements.txt","package-lock.json","pnpm-lock.yaml","yarn.lock","poetry.lock","Pipfile.lock","estrutura.notes.json",".eslintrc.json","estrutura.md","README.md"}
    out: List[str] = []
    for rel in sorted(paths, key=str.lower):
        base = rel.split("/")[-1]
        ext = "." + base.split(".")[-1] if "." in base else ""
        if ext.lower() in SELECTED_EXTS and base not in EXCL:
            out.append(rel)
    return out

def build_files_block_md(paths: Set[str], base_dir: Path, cfg) -> str:
    """Gera sumário + conteúdo dos arquivos selecionados (respeita selected_exts e max_bytes)."""
    base = Path(base_dir)
    sel_exts = {e.lower() for e in (cfg.selected_exts or [])}
    skip_names = {"estrutura.index.jsonl", "estrutura.chunks.jsonl", "estrutura.md", "struct.yaml"}

    files = []
    for rel in sorted(paths, key=str.lower):
        p = (base / rel)
        if not p.is_file(): 
            continue
        if p.name in skip_names:
            continue
        if sel_exts and p.suffix.lower() not in sel_exts:
            continue
        try:
            if p.stat().st_size > cfg.max_bytes_per_file:
                continue
        except Exception:
            continue
        files.append(rel)

    if not files:
        return "_Nenhum arquivo com as extensões selecionadas._"

    summary = "\n".join(f"- {p}" for p in files)
    sections = []
    for rel in files:
        ap = (base / rel)
        try:
            content = read_text_raw(ap)
        except Exception as e:
            sections.append(f"### {rel}\n_Erro ao ler: {e}_\n")
            continue
        fence = pick_fence(content)
        lang = lang_for_file(ap)
        header = f"### {rel}\n"
        if lang:
            sections.append(f"{header}{fence}{lang}\n{content}\n{fence}\n")
        else:
            sections.append(f"{header}{fence}\n{content}\n{fence}\n")

    return f"{summary}\n\n" + "\n".join(sections)
```

### struct_cli/utils.py
```python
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
```

### struct_cli/viewer.py
```python
# struct_cli/viewer.py

from __future__ import annotations
from pathlib import Path

def print_file_with_lines(path: Path, start: int|None=None, end: int|None=None):
    text = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    n = len(text)
    a = start or 1
    b = end or n
    a = max(1, min(a, n)); b = max(1, min(b, n))
    width = len(str(b))
    for i in range(a-1, b):
        print(f"{str(i+1).rjust(width)}| {text[i]}")
```

### struct_gui_launcher.py
```python
# struct_gui_launcher.py

from struct_cli.gui import main

if __name__ == "__main__":
    main()
```

### struct_launcher.py
```python
# struct_launcher.py
import sys, os, traceback, tempfile

def _choose_dir() -> str | None:
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk(); root.withdraw()
        d = filedialog.askdirectory(title="Escolha a pasta do projeto")
        root.destroy()
        return d or None
    except Exception:
        return None

def _show_error(msg: str):
    # tenta messagebox; se não der, imprime no console
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk(); root.withdraw()
        messagebox.showerror("struct - erro", msg)
        root.destroy()
    except Exception:
        print(msg, file=sys.stderr)

def main():
    # 1) tenta extrair um diretório da linha de comando (drag&drop no EXE entra aqui)
    argv = sys.argv[1:]
    target_dir = None

    # --dir <pasta>
    if "--dir" in argv:
        i = argv.index("--dir")
        if i + 1 < len(argv):
            target_dir = argv[i + 1]

    if not target_dir:
        for a in argv:
            if not a.startswith("-"):
                target_dir = a
                break

    # 2) se não veio nada, pergunta via dialog
    if not target_dir:
        target_dir = _choose_dir()
        if not target_dir:
            # usuário cancelou: tenta abrir a GUI completa
            try:
                from struct_cli.gui import main as gui_main
                return gui_main()
            except Exception:
                return 0

    # 3) roda CLI direto para gerar tudo naquela pasta
    try:
        from struct_cli.__main__ import main as cli_main
        args = ["generate", "--dir", target_dir]
        return cli_main(args)
    except Exception:
        # log amigável
        log = os.path.join(tempfile.gettempdir(), "struct_error.log")
        with open(log, "w", encoding="utf-8") as f:
            traceback.print_exc(file=f)
        _show_error(f"Ocorreu um erro ao processar:\n{target_dir}\n\nVeja o log:\n{log}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
```


## Pendentes de descrição (edite struct.notes.json)
- build_struct.bat
- checklist
- projects
- projects/laravel
- projects/next
- projects/rust
- requirements.txt
- struct.chunks.jsonl.status.json
- struct_cli
- struct_cli/__init__.py
- struct_cli/__main__.py
- struct_cli/assets
- struct_cli/assets/__init__.py
- struct_cli/assets/default_struct.yml
- struct_cli/chunk.py
- struct_cli/config.py
- struct_cli/deps.py
- struct_cli/filtering.py
- struct_cli/gui.py
<!-- END:STRUCTURE -->
