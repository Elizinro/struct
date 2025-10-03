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