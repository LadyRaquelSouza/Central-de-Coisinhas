"""Minimal, read-only entry point for the development foundation."""
import argparse
from . import __version__

def main(argv=None):
    parser = argparse.ArgumentParser(description="Central de Coisinhas (development foundation)")
    parser.add_argument("--version", action="version", version=__version__)
    parser.parse_args(argv)
    parser.print_help()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
