from __future__ import annotations
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .instructions import INSTRUCTIONS, InstructionSpec
class AssemblyError(ValueError):
    pass
@dataclass(frozen=True)
class ParsedInstruction:
    spec: InstructionSpec
    operand: int | None
    source_line: int
    def to_ir(self) -> dict[str, Any]:
        fields: dict[str, dict[str, Any]] = {
            "A": {"value": self.spec.code_a, "bits": "0-2"}
        }
        if self.spec.operand_bits is not None:
            assert self.operand is not None
            fields["B"] = {
                "value": self.operand,
                "bits": f"3-{self.spec.operand_bits + 2}",
            }
        return {
            "source_line": self.source_line,
            "mnemonic": self.spec.mnemonic,
            "size_bytes": self.spec.size_bytes,
            "fields": fields,
            "description": self.spec.description,
        }
def strip_comment(line: str) -> str:
    return re.split(r"[#;]", line, maxsplit=1)[0].strip()
def tokenize_instruction(line: str, line_number: int) -> list[str]:
    source = strip_comment(line)
    if not source:
        raise AssemblyError(f"Строка {line_number}: пустая команда.")
    return [part for part in re.split(r"[\s,]+", source) if part]
def resolve_instruction(token: str, line_number: int) -> InstructionSpec:
    spec = INSTRUCTIONS.get(token.upper())
    if spec is None:
        known = ", ".join(INSTRUCTIONS)
        raise AssemblyError(
            f"Строка {line_number}: неизвестная команда '{token}'. "
            f"Поддерживаются: {known}."
        )
    return spec
def validate_operand_count(
    tokens: list[str], spec: InstructionSpec, line_number: int
) -> None:
    expected_count = 1 + int(spec.operand_bits is not None)
    if len(tokens) == expected_count:
        return
    if spec.operand_bits is None:
        requirement = "команда не принимает операнд"
    else:
        requirement = "требуется ровно один операнд"
    raise AssemblyError(
        f"Строка {line_number}: неверное число аргументов для "
        f"{spec.mnemonic}: {requirement}."
    )
def parse_integer(token: str, line_number: int) -> int:
    try:
        return int(token, 0)
    except ValueError as exc:
        raise AssemblyError(
            f"Строка {line_number}: '{token}' не является целым числом. "
            "Допустимы десятичная и шестнадцатеричная записи (0x...)."
        ) from exc
def parse_operand(
    tokens: list[str], spec: InstructionSpec, line_number: int
) -> int | None:
    if spec.operand_bits is None:
        return None
    operand = parse_integer(tokens[1], line_number)
    maximum = (1 << spec.operand_bits) - 1
    if 0 <= operand <= maximum:
        return operand
    raise AssemblyError(
        f"Строка {line_number}: операнд команды {spec.mnemonic} "
        f"должен находиться в диапазоне 0..{maximum} "
        f"(поле B занимает {spec.operand_bits} бит)."
    )
def parse_instruction(line: str, line_number: int) -> ParsedInstruction:
    tokens = tokenize_instruction(line, line_number)
    spec = resolve_instruction(tokens[0], line_number)
    validate_operand_count(tokens, spec, line_number)
    operand = parse_operand(tokens, spec, line_number)
    return ParsedInstruction(spec, operand, line_number)
def assemble_text(source: str) -> list[ParsedInstruction]:
    instructions = []
    for line_number, line in enumerate(source.splitlines(), start=1):
        if strip_comment(line):
            instructions.append(parse_instruction(line, line_number))
    if not instructions:
        raise AssemblyError("Исходный файл не содержит ни одной команды.")
    return instructions
def assemble_file(source_path: Path) -> list[ParsedInstruction]:
    try:
        source = source_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise AssemblyError(
            f"Не удалось прочитать исходный файл '{source_path}': {exc}"
        ) from exc
    return assemble_text(source)
def build_ir(instructions: list[ParsedInstruction]) -> dict[str, Any]:
    return {
        "variant": 10,
        "stage": 1,
        "representation": "intermediate",
        "instruction_count": len(instructions),
        "instructions": [instruction.to_ir() for instruction in instructions],
    }
def write_ir(ir: dict[str, Any], output_path: Path) -> None:
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(ir, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        raise AssemblyError(
            f"Не удалось записать промежуточное представление "
            f"в '{output_path}': {exc}"
        ) from exc
def format_instruction_ir(
    index: int, instruction: ParsedInstruction
) -> list[str]:
    lines = [
        f"[{index}] {instruction.spec.mnemonic} "
        f"(размер: {instruction.spec.size_bytes} байт)",
        f"    A = {instruction.spec.code_a} (биты 0–2)",
    ]
    if instruction.spec.operand_bits is None:
        lines.append("    Поле B отсутствует")
        return lines
    assert instruction.operand is not None
    last_bit = instruction.spec.operand_bits + 2
    lines.append(f"    B = {instruction.operand} (биты 3–{last_bit})")
    return lines
def format_ir(instructions: list[ParsedInstruction]) -> str:
    lines = [
        "ПРОМЕЖУТОЧНОЕ ПРЕДСТАВЛЕНИЕ — ВАРИАНТ 10",
        "=" * 48,
    ]
    for index, instruction in enumerate(instructions, start=1):
        lines.extend(format_instruction_ir(index, instruction))
    return "\n".join(lines)