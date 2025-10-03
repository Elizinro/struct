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