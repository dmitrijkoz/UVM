"""Command-line entry point for the variant 10 assembler."""

import argparse
from pathlib import Path
import sys

from .assembler import (
    AssemblyError,
    assemble_file,
    build_ir,
    format_ir,
    write_ir,
)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="variant10-assembler",
        description=(
            "Ассемблер УВМ, вариант 10. На этапе 1 создаёт "
            "промежуточное представление в формате JSON."
        ),
    )
    parser.add_argument("input", type=Path, help="путь к исходному .asm-файлу")
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        type=Path,
        help="путь для сохранения промежуточного представления (.json)",
    )
    parser.add_argument(
        "-t",
        "--test",
        "--testing",
        action="store_true",
        help="вывести на экран поля A и B для каждой команды",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = create_parser().parse_args(argv)
    try:
        instructions = assemble_file(args.input)
        ir = build_ir(instructions)
        write_ir(ir, args.output)
    except AssemblyError as exc:
        print(f"Ошибка ассемблирования: {exc}", file=sys.stderr)
        return 1

    print(f"Успешно разобрано команд: {len(instructions)}")
    print(f"Промежуточное представление сохранено: {args.output}")
    if args.test:
        print()
        print(format_ir(instructions))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
