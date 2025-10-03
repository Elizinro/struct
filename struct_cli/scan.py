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