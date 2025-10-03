# struct_launcher.py

import runpy, sys

def main():
    if len(sys.argv) == 1:
        try:
            from struct_cli.gui import main as gui_main
            gui_main()
            return
        except Exception:
            pass
    runpy.run_module("struct_cli", run_name="__main__")

if __name__ == "__main__":
    main()