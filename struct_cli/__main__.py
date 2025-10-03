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