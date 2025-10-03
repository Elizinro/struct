# struct-cli

> Minimal, modular CLI to **map project structure**, **filter files**, and **produce chunks for embeddings (RAG)** — with an **optional lightweight GUI**.

- `generate` — creates/updates `estrutura.md`, `estrutura.index.jsonl` (index) and `estrutura.chunks.jsonl` (chunks).
- `filter` — filter by module, extension, glob, text/regex or git changes.
- `view` — print any file with line numbers (handy for discussing code fragments).
- `embed` — output only chunks (ready for your embedding pipeline) with optional filters.
- `struct_gui` — simple Tkinter GUI to “push a button” and generate.

> 💡 **AI‑generated contributions are welcome.** All PRs are reviewed, tested and approved by maintainers.

---

## Table of contents

- [Features](#features)
- [Install from source](#install-from-source)
- [Quickstart](#quickstart)
- [Configuration (`struct.yaml`)](#configuration-structyaml)
- [Outputs](#outputs)
- [CLI commands](#cli-commands)
- [Chunk/Embedding strategy](#chunkembedding-strategy)
- [GUI](#gui)
- [Build Windows executables (PyInstaller)](#build-windows-executables-pyinstaller)
  - [Launchers (added)](#launchers-added)
  - [Build script snippet](#build-script-snippet)
  - [🧪 Quick check](#-quick-check)
  - [Troubleshooting](#troubleshooting)
  - [Optional: tolerant imports when running `__main__.py` directly](#optional-tolerant-imports-when-running-__main__py-directly)
- [Samples / Test matrix (multi‑language)](#samples--test-matrix-multi-language)
- [Contributing](#contributing)
- [Roadmap / Checklist](#roadmap--checklist)
- [License](#license)

---

## Features

- Zero-config defaults, optional `struct.yaml` for fine control.
- Understands common language ecosystems: Rust, TS/JS, Python, PHP, C/C++, etc.
- Honors `.gitignore` / `.dockerignore` by default (toggleable).
- Heuristics for architecture hints (DDD/Hex/Layered) and dependency discovery.
- Chunking output **ready for embeddings/RAG**.
- Friendly **GUI** for non-terminal usage.
- Windows **single-file EXEs** via PyInstaller (see below).

---

## Install from source

Requires **Python 3.9+**.

```bash
# optional: create a virtual env
python -m venv .venv

# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install pyyaml
```

> The project is intentionally dependency-light. If you plan to extend the GUI, Tkinter is already on most Python installs for Windows/macOS. On minimal Linux images, install your distro's Tk package.

---

## Quickstart

Run from the repository root:

```bash
python -m struct_cli generate --dir . --out estrutura.md --emit-index --emit-chunks
```

Common flags:
- `--no-gitignore`, `--no-dockerignore`
- `--notes-file estrutura.notes.json`
- `--inline-files` (inlines file contents into the Markdown; can get large)

---

## Configuration (`struct.yaml`)

Optional, example:

```yaml
includes: []                # “force include” patterns
excludes: ["dist/", "build/"]
selected_exts: [".rs", ".ts", ".tsx", ".py", ".json", ".toml", ".yml", ".yaml", ".sh", ".tf", ".js", ".jsx", ".css", ".php"]

max_bytes_per_file: 250000  # read cap per file (safety)
redact_secrets: true        # mask potential secrets in chunks

chunk:
  max_chars: 2000
  overlap: 200
```

If `struct.yaml` is absent, sensible defaults are used.

---

## Outputs

- **`estrutura.md`** — project tree (obeys ignore files), architecture heuristics, notes, detected deps, and either a selected files list or an index reference.
- **`estrutura.index.jsonl`** — one JSON per file: `path`, `lang`, `module`, `size`, `lines`, `sha256`, `tags`, …
- **`estrutura.chunks.jsonl`** — one JSON per chunk: `content`, `path`, `lang`, `module`, `chunk_index`, `chunk_total`, … (directly feedable to your embedding stack).
- **`estrutura.notes.json`** — custom notes dictionary per path (optional).

---

## CLI commands

```bash
# Generate everything
python -m struct_cli generate --dir . --out estrutura.md --emit-index --emit-chunks
```

```bash
# Filters
python -m struct_cli filter --module domains --ext rs
python -m struct_cli filter --path "src/**/usecases/*.rs"
python -m struct_cli filter --contains "CreateOrder"
python -m struct_cli filter --regex "pub\\s+struct\\s+\\w+Controller"
python -m struct_cli filter --since HEAD~10 --changed
```

```bash
# View with line numbers
python -m struct_cli view --path src/api/routes.rs --lines 1:200
```

```bash
# Only chunks (pre-RAG)
python -m struct_cli embed --out estrutura.chunks.jsonl
python -m struct_cli embed --filter --module api --ext rs,ts --max-chars 1800 --overlap 200
```

---

## Chunk/Embedding strategy

- **Window**: `max_chars` (default 2000) with `overlap` (default 200).
- **Adaptive by tokens**: very small code (~100 tokens) → 1 embedding; ~200 tokens → ~2 embeddings (windowed with overlap).  
  Suggested implementation: estimate tokens (simple GPT‑2 estimator) and split using an **elastic range** (e.g., 70–120, 140–240) to avoid cutting functions or blocks mid‑way.

---

## GUI

```bash
python -m struct_cli.gui
```

---

## Build Windows executables (PyInstaller)

This repository supports producing **single-file EXEs**. The launchers below make PyInstaller happy with relative imports and paths containing spaces.

### Launchers (added)

**`struct_launcher.py`**

```python
import runpy
runpy.run_module("struct_cli", run_name="__main__")
```

**`struct_gui_launcher.py`**

```python
from struct_cli.gui import main
if __name__ == "__main__":
    main()
```

Place both files at the repository root (next to `struct_cli/`).

### Build script snippet

Example batch fragment (Windows) used by our builder:

```bat
rem --- build struct.exe ---
pushd "%ROOT%"
"%VENV_PY%" -m PyInstaller ^
  --onefile ^
  --clean ^
  --name struct ^
  --distpath "%ROOT%dist" ^
  --workpath "%ROOT%build" ^
  "%ROOT%struct_launcher.py" || (popd & echo [ERRO] PyInstaller failed (struct). & exit /b 1)
popd

rem --- build struct_gui.exe (optional) ---
if exist "%ROOT%struct_gui_launcher.py" (
  pushd "%ROOT%"
  "%VENV_PY%" -m PyInstaller ^
    --onefile ^
    --clean ^
    --name struct_gui ^
    --noconsole ^
    --distpath "%ROOT%dist" ^
    --workpath "%ROOT%build" ^
    "%ROOT%struct_gui_launcher.py" || (popd & echo [ERRO] PyInstaller failed (gui). & exit /b 1)
  popd
)
```

**Notes**  
- `%ROOT%` should point to the repository root.  
- `%VENV_PY%` is your virtualenv’s Python (e.g., `.\.venv\Scripts\python.exe`).  
- Resulting binaries land in `.\dist\`.

### 🧪 Quick check

After building, run:

```powershell
.\dist\struct.exe --help
.\dist\struct_gui.exe   # if GUI was built
```

If you still hit an error, please include in your issue/PR:
- the full command output, and
- the results of:
  ```powershell
  Get-ChildItem -Name
  Get-ChildItem struct_cli -Name
  ```

### Troubleshooting

- Paths with spaces or relative imports: the **launchers** above avoid most pitfalls.
- Missing Tkinter on Linux: install your distro’s Tk package.
- Antivirus locking the EXE: add project folder to exceptions or run from a non‑synced directory.

---

## Samples / Test matrix (multi‑language)

A future-proof way to validate that `struct-cli` inspects but **does not mutate** source trees.

```
samples/
  php/           # e.g., Laravel or plain PHP
  rust/          # Cargo project
  c/             # CMake or plain Make
  python/        # pyproject / requirements.txt
  node/          # package.json monorepo or app
```

How to use:

```bash
# from repo root
python -m struct_cli generate --dir samples --out estrutura.md --emit-index --emit-chunks
```

Planned (opt‑in, behind a flag): a **mass file rewriter** that injects a single-line banner atop each file (e.g., `// /src/domains/clients/Service.php`) to record the absolute project path at the time `struct` was used — **only** if it’s proven safe (no code breakage).

---

## Contributing

We welcome contributions — **including AI‑assisted ones**.

1. Open an issue describing the problem/feature.
2. Fork and create a branch: `feat/my-feature` or `fix/my-bug`.
3. Add examples of CLI usage and expected output to your PR.
4. State whether AI assisted your contribution.

**Style & tests**
- Keep functions small and side‑effect free when possible.
- Don’t break CLI flags without marking as *breaking*.
- Add unit tests / example runs for critical parts (chunking, filters, parsers).

Please also see `CODE_OF_CONDUCT.md`. By submitting a PR you agree to it.

---

## Roadmap / Checklist

- [ ] Document AI contributions policy in `CONTRIBUTING.md`
- [ ] Curate `good first issue` / `help wanted`
- [ ] Refine chunking by **token ranges** (e.g., 70–120 / 140–240)
- [ ] Import graph (Mermaid/DOT) by module
- [ ] SQLite cache (per-file hash) for faster re-runs
- [ ] Secrets validator with expanded rules
- [ ] Automatic “module cards” in `estrutura.md`
- [ ] Export `.ndjson` in your embedding stack’s schema
- [ ] **Mass header injector** (opt‑in) to write full path as a first line, proving it does not break builds
- [ ] Populate `samples/` matrix (PHP, Rust, C, Python, Node)

---

## License

MIT. See `LICENSE`.

--------- ADD IN README ----------

If want to includes something that excludes, just put includes in .yml:
'''
includes:
  - "docs/**.md"
  - "*.sql"
'''