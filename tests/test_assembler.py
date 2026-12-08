import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.assembler import AssemblyError, assemble_text
def run_stage1_cli(
    root: Path, output_path: Path
) -> subprocess.CompletedProcess:
    source_path = root / "examples" / "variant10_tests.asm"
    command = [
        sys.executable,
        "-m",
        "src.main",
        str(source_path),
        "--output",
        str(output_path),
        "--test",
    ]
    return subprocess.run(
        command,
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
class ParserTests(unittest.TestCase):
    def test_accepts_decimal_hex_and_comments(self) -> None:
        program = assemble_text(
            "# example\nLOAD_CONST 0x237 ; decimal value 567\n"
            "LOAD\nSTORE, 0x305\nBITREVERSE 130\n"
        )
        self.assertEqual(len(program), 4)
        self.assertEqual(program[0].operand, 567)
        self.assertEqual(program[2].operand, 773)
    def test_mnemonics_are_case_insensitive(self) -> None:
        program = assemble_text("load_const 1\nload\nstore 2\nbitreverse 3")
        self.assertEqual(
            [item.spec.mnemonic for item in program],
            ["LOAD_CONST", "LOAD", "STORE", "BITREVERSE"],
        )
    def test_rejects_unknown_instruction(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "неизвестная команда"):
            assemble_text("UNKNOWN 1")
    def test_rejects_missing_or_extra_operands(self) -> None:
        invalid_programs = ["LOAD_CONST", "LOAD 5", "STORE", "BITREVERSE 1 2"]
        for source in invalid_programs:
            with self.subTest(source=source):
                with self.assertRaises(AssemblyError):
                    assemble_text(source)
    def test_rejects_non_integer_operand(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "не является целым числом"):
            assemble_text("STORE abc")
    def test_rejects_operand_outside_20_bit_range(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "0..1048575"):
            assemble_text("LOAD_CONST 1048576")
    def test_rejects_operand_outside_15_bit_range(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "0..32767"):
            assemble_text("STORE 32768")
    def test_rejects_negative_operand(self) -> None:
        with self.assertRaises(AssemblyError):
            assemble_text("BITREVERSE -1")
    def test_rejects_empty_program(self) -> None:
        message = "не содержит ни одной команды"
        with self.assertRaisesRegex(AssemblyError, message):
            assemble_text("# only a comment\n; still only a comment\n")
class CommandLineTests(unittest.TestCase):
    def test_cli_writes_json_file(self) -> None:
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "build" / "program.ir.json"
            result = run_stage1_cli(root, output)
            self.assertEqual(result.returncode, 0, result.stderr)
            saved_ir = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(saved_ir["instruction_count"], 4)
    def test_cli_prints_intermediate_fields(self) -> None:
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "build" / "program.ir.json"
            result = run_stage1_cli(root, output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("A = 7", result.stdout)
            self.assertIn("B = 567", result.stdout)
            self.assertIn("Поле B отсутствует", result.stdout)
if __name__ == "__main__":
    unittest.main()