# struct_cli/render_md.py

from __future__ import annotations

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

def write_marked_section(out_file, section_text: str):
    out_file = out_file
    if not out_file.exists():
        out_file.write_text(section_text + "\n", encoding="utf-8"); return
    content = out_file.read_text(encoding="utf-8")
    if MARK_START in content and MARK_END in content:
        pre = content.split(MARK_START)[0]
        pos = content.split(MARK_END)[1]
        newc = pre + section_text + pos
    else:
        newc = content.rstrip() + "\n\n" + section_text + "\n"
    out_file.write_text(newc, encoding="utf-8")