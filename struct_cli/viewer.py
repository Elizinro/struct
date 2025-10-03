# struct_cli/viewer.py

from __future__ import annotations
from pathlib import Path

def print_file_with_lines(path: Path, start: int|None=None, end: int|None=None):
    text = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    n = len(text)
    a = start or 1
    b = end or n
    a = max(1, min(a, n)); b = max(1, min(b, n))
    width = len(str(b))
    for i in range(a-1, b):
        print(f"{str(i+1).rjust(width)}| {text[i]}")