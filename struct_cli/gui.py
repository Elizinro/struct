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
    win.geometry("520x180")

    dir_var = tk.StringVar(value=str(Path(".").resolve()))
    out_var = tk.StringVar(value="estrutura.md")
    emit_index = tk.BooleanVar(value=True)
    emit_chunks= tk.BooleanVar(value=False)

    def pick_dir():
        d = filedialog.askdirectory()
        if d: dir_var.set(d)

    def run_generate():
        ns = argparse.Namespace(
            dir=dir_var.get(), out=out_var.get(), notes_file="estrutura.notes.json",
            no_dockerignore=False, no_gitignore=False,
            emit_index=emit_index.get(), emit_chunks=emit_chunks.get(),
            inline_files=False
        )
        try:
            cmd_generate(ns)
            messagebox.showinfo("OK", "estrutura.md gerado com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    tk.Label(win, text="Diretório:").grid(row=0, column=0, sticky="e", padx=6, pady=6)
    tk.Entry(win, textvariable=dir_var, width=48).grid(row=0, column=1, padx=6)
    tk.Button(win, text="Escolher…", command=pick_dir).grid(row=0, column=2, padx=6)

    tk.Label(win, text="Saída .md:").grid(row=1, column=0, sticky="e", padx=6)
    tk.Entry(win, textvariable=out_var, width=48).grid(row=1, column=1, padx=6)

    tk.Checkbutton(win, text="Gerar estrutura.index.jsonl", variable=emit_index).grid(row=2, column=1, sticky="w", padx=6)
    tk.Checkbutton(win, text="Gerar estrutura.chunks.jsonl", variable=emit_chunks).grid(row=3, column=1, sticky="w", padx=6)

    tk.Button(win, text="Gerar", command=run_generate).grid(row=4, column=1, pady=12)
    win.mainloop()

if __name__ == "__main__":
    main()