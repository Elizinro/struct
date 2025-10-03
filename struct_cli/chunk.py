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