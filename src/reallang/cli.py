from __future__ import annotations

import argparse
import sys
from pathlib import Path

from reallang.codegen import emit_c
from reallang.errors import RealLangError
from reallang.lexer import lex
from reallang.parser import parse
from reallang.typecheck import typecheck


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="realc", description="RealLang compiler")
    parser.add_argument("input", type=Path, help="RealLang source file (.real)")
    parser.add_argument(
        "--check",
        action="store_true",
        help="run lex/parse/typecheck only; exit 0 on success, 1 on diagnostic failure",
    )
    parser.add_argument(
        "--emit-c",
        action="store_true",
        help="emit generated C source",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="output path for generated C (default: <input>.c)",
    )
    args = parser.parse_args(argv)

    if not args.emit_c and not args.check:
        parser.error("realc requires --check or --emit-c")

    source_path = str(args.input)
    try:
        source = args.input.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"error: could not read {source_path}: expected UTF-8 source", file=sys.stderr)
        return 1
    except OSError as err:
        reason = err.strerror or type(err).__name__
        print(f"error: could not read {source_path}: {reason}", file=sys.stderr)
        return 1
    try:
        tokens = lex(source, file=source_path)
        module = parse(tokens, file=source_path)
        typecheck(module, file=source_path)
        if args.check:
            print(f"ok: {args.input}")
            return 0
        c_source = emit_c(module)
    except RealLangError as err:
        print(str(err), file=sys.stderr)
        return 1

    if args.emit_c:
        out_path = args.output if args.output else args.input.with_suffix(".c")
        try:
            try:
                same_file = out_path.samefile(args.input)
            except FileNotFoundError:
                same_file = False  # A new output path is allowed.
            if same_file:
                print(f"error: output {out_path} would overwrite the input file", file=sys.stderr)
                return 1
            out_path.write_text(c_source, encoding="utf-8")
        except OSError as err:
            print(f"error: could not write {out_path}: {err}", file=sys.stderr)
            return 1
        print(f"emitted {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
