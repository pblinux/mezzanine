"""Shared command-line options of the experiments: --final, --style folk|pop, then positional numbers."""

import sys

from mezzanine.generator.corpus import STYLES


def parse(argv: list[str] | None = None) -> tuple[bool, str, list[str]]:
    """(final, style, positional arguments)."""
    args = list(sys.argv[1:] if argv is None else argv)
    final = "--final" in args
    args = [a for a in args if a != "--final"]
    style = "folk"
    if "--style" in args:
        i = args.index("--style")
        style = args[i + 1]
        if style not in STYLES:
            raise SystemExit(f"--style must be one of {', '.join(STYLES)}")
        del args[i : i + 2]
    return final, style, args
