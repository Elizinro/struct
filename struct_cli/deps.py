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