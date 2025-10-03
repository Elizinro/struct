# struct-cli

Mini-CLI modular para gerar **estrutura do projeto**, **índice**, **filtros** e **chunks para embeddings** — com GUI simples opcional.

Ele nasceu do seu script original e foi quebrado em módulos e subcomandos:

- `generate` — gera/atualiza `estrutura.md` e, opcionalmente, `estrutura.index.jsonl` (índice) e `estrutura.chunks.jsonl` (chunks para RAG).
- `filter` — filtra arquivos por módulo/extensão/glob/texto/regex/alterações do git.
- `view` — exibe um arquivo com numeração de linhas (útil pra discutir trechos).
- `embed` — gera **somente** os chunks (já pronto para embeddings), com filtros opcionais.
- GUI opcional (`struct_gui`) para “apertar um botão” e gerar.

## Sumário

- [Estrutura do projeto](#estrutura-do-projeto)
- [Instalação / uso a partir do código-fonte](#instalação--uso-a-partir-do-código-fonte)
- [Configuração (struct.yaml)](#configuração-structyaml)
- [Saídas geradas](#saídas-geradas)
- [Comandos](#comandos)
- [GUI](#gui)
- [Build dos executáveis (.exe)](#build-dos-executáveis-exe)
- [Onde colocar o `.bat` de build](#onde-colocar-o-bat-de-build)
- [Dicas / próximos passos](#dicas--próximos-passos)

---

## Estrutura do projeto

```
.
├─ struct_cli/
│  ├─ __main__.py        # CLI (subcomandos: generate, filter, view, embed)
│  ├─ config.py          # carrega struct.yaml + defaults
│  ├─ utils.py           # IO, hashing, linguagem por extensão, ignores, redaction
│  ├─ scan.py            # scan da árvore, arquitetura, notas automáticas
│  ├─ deps.py            # parsing de package.json / Cargo.toml / requirements / pyproject
│  ├─ render_md.py       # renderização e atualização do estrutura.md
│  ├─ index.py           # gera estrutura.index.jsonl
│  ├─ chunk.py           # chunking e estrutura.chunks.jsonl
│  ├─ filtering.py       # filtros (module/ext/glob/regex/git)
│  ├─ viewer.py          # visualizar arquivo com linhas
│  └─ gui.py             # GUI leve (tkinter)
├─ struct.yaml           # (opcional) config do projeto
└─ build_struct.bat      # (opcional) script para gerar .exe no Windows
```

---

## Instalação / uso a partir do código-fonte

Requer **Python 3.9+**.

```bash
# (opcional) criar venv
python -m venv .venv
# ativar venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install pyyaml
```

Rodar a CLI (a partir da raiz do repo):

```bash
python -m struct_cli generate --dir . --out estrutura.md --emit-index --emit-chunks
```

---

## Configuração (`struct.yaml`)

Opcional. Exemplo:

```yaml
includes: []                 # padrões "negados" (forçar inclusão)
excludes: ["dist/", "build/"]
selected_exts: [".rs", ".ts", ".tsx", ".py", ".json", ".toml", ".yml", ".yaml", ".sh", ".tf", ".js", ".jsx", ".css", ".php"]

max_bytes_per_file: 250000   # limite de leitura por arquivo (segurança)
redact_secrets: true         # mascara possíveis segredos nos chunks

chunk:
  max_chars: 2000
  overlap: 200
```

> Se não existir `struct.yaml`, usamos defaults sensatos.

---

## Saídas geradas

- **`estrutura.md`** — Markdown com:
  - Árvore (respeita `.gitignore`/`.dockerignore`)
  - Detecção heurística de arquitetura (DDD/Hex/Layered)
  - Notas (custom via `estrutura.notes.json` + heurísticas)
  - “Usado no projeto” (deps autodetect das principais linguagens)
  - Lista/observações de arquivos selecionados ou referência ao índice

- **`estrutura.index.jsonl`** — 1 linha JSON por arquivo: `path`, `lang`, `module`, `size`, `lines`, `sha256`, `tags`…

- **`estrutura.chunks.jsonl`** — 1 linha JSON por chunk com `content`, `path`, `lang`, `module`, `chunk_index`, `chunk_total` etc. (pronto para embeddings).

- **`estrutura.notes.json`** — dicionário de notas custom por caminho.

---

## Comandos

### Generate

```bash
python -m struct_cli generate \
  --dir . \
  --out estrutura.md \
  --emit-index \
  --emit-chunks
# flags úteis:
# --no-gitignore / --no-dockerignore
# --notes-file estrutura.notes.json
# --inline-files (cola conteúdo no MD; pode ficar gigante)
```

### Filter

```bash
# por módulo + extensão
python -m struct_cli filter --module domains --ext rs

# glob
python -m struct_cli filter --path "src/**/usecases/*.rs"

# texto/regex
python -m struct_cli filter --contains "CreateOrder"
python -m struct_cli filter --regex "pub\\s+struct\\s+\\w+Controller"

# somente alterados no git (desde um commit ou range)
python -m struct_cli filter --since HEAD~10 --changed
```

### View

```bash
python -m struct_cli view --path src/api/routes.rs --lines 1:200
```

### Embed (somente chunks)

```bash
# tudo com defaults do struct.yaml
python -m struct_cli embed --out estrutura.chunks.jsonl

# aplicando filtros antes de chunkar
python -m struct_cli embed --filter --module api --ext rs,ts --max-chars 1800 --overlap 200
```

---

## GUI

Opcional, usando tkinter:

```bash
python -m struct_cli.gui
```

Marcadores para gerar `estrutura.index.jsonl` e/ou `estrutura.chunks.jsonl` estão na tela.

---

## Build dos executáveis (.exe)

O projeto inclui um `build_struct.bat` que:

1. Cria `.venv` local (se não existir).
2. Instala `pyinstaller` e `pyyaml`.
3. Gera:
   - `struct.exe` (CLI)
   - `struct_gui.exe` (GUI)
4. Copia os executáveis para a raiz do projeto.

### Passos

1) **Coloque o `build_struct.bat`** na **raiz do repositório**, ao lado da pasta `struct_cli/`.
2) Dê duplo clique no `.bat` ou rode pelo `cmd`.
3) Os binários aparecerão em `dist/` e serão copiados para a raiz:
   - `.\struct.exe`
   - `.\struct_gui.exe`

> Pré-requisitos: Windows com Python 3.9+ no PATH (ou `py` launcher).

---

## Onde colocar o `.bat` de build

**Coloque o `build_struct.bat` na raiz do projeto**, no **mesmo nível da pasta `struct_cli/`** (e opcionalmente do `struct.yaml`).  
O script usa caminhos relativos como:

```
%HERE%struct_cli\__main__.py
```

…ou seja, ele **assume** que a pasta `struct_cli/` está **ao lado** do `.bat`.

### Alternativas
- Se preferir pôr em `scripts/build_struct.bat`, ajuste o caminho para subir um nível:
  ```bat
  rem exemplo: se o .bat estiver em scripts/
  set "HERE=%~dp0..\" 
  ```
  ou troque as referências para apontar corretamente para `struct_cli\...`.

---

## Dicas / próximos passos

- **Grafo de imports** (Mermaid/DOT) por módulo.
- **Cache em SQLite** (hash por arquivo) para acelerar re-runs.
- **Validador de segredos** mais completo (git-secrets/regexs adicionais).
- **“Module cards”** automáticos no `estrutura.md` (resumo por pasta/módulo).
- Integração com **embeddings** direto (exportar `.ndjson` no formato da sua stack).