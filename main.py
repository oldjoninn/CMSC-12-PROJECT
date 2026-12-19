"""Start the Library Inventory System.

    python main.py          open the desktop app
    python main.py --cli    use the terminal menu instead
"""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Library Inventory System (CMSC 12 final project)")
    parser.add_argument("--cli", action="store_true", help="use the terminal menu instead of the window")
    parser.add_argument("--data-dir", help="folder for the encrypted save file and key (default: ./data)")
    parser.add_argument("--no-welcome", action="store_true", help="skip the visitor sign-in prompt at start-up")
    args = parser.parse_args()

    if args.cli:
        from library_system.cli import run
        run(args.data_dir)
        return
    try:
        from library_system.gui import run
    except ImportError as exc:  # tkinter is missing on some Linux installs
        raise SystemExit(f"The window needs tkinter ({exc}). Install it (e.g. 'sudo apt install python3-tk') "
                         "or run 'python main.py --cli'.")
    run(args.data_dir, ask_visit=not args.no_welcome)


if __name__ == "__main__":
    main()
