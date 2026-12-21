from __future__ import annotations

import argparse

from . import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="elba-ehs", description="ELBA WORLD V3 governed historiography tools")
    parser.add_argument("--version", action="store_true", help="print the implementation version")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.version:
        print(__version__)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
