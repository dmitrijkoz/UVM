"""Regression tests for the four examples in variant 10's specification."""

from pathlib import Path
import unittest

from src.assembler import assemble_file, build_ir


ROOT = Path(__file__).resolve().parents[1]


class Variant10SpecificationTests(unittest.TestCase):
    def test_all_specification_examples(self) -> None:
        instructions = assemble_file(ROOT / "examples" / "variant10_tests.asm")
        ir = build_ir(instructions)

        self.assertEqual(ir["variant"], 10)
        self.assertEqual(ir["instruction_count"], 4)
        self.assertEqual(
            [item["mnemonic"] for item in ir["instructions"]],
            ["LOAD_CONST", "LOAD", "STORE", "BITREVERSE"],
        )
        self.assertEqual(
            [item["fields"]["A"]["value"] for item in ir["instructions"]],
            [7, 5, 3, 6],
        )
        self.assertEqual(
            [item["fields"].get("B", {}).get("value")
             for item in ir["instructions"]],
            [567, None, 773, 130],
        )
        self.assertEqual(
            [item["size_bytes"] for item in ir["instructions"]],
            [3, 1, 3, 3],
        )

    def test_specification_bit_ranges(self) -> None:
        instructions = assemble_file(ROOT / "examples" / "variant10_tests.asm")
        ir = build_ir(instructions)
        fields = [item["fields"] for item in ir["instructions"]]

        self.assertEqual(fields[0]["A"]["bits"], "0-2")
        self.assertEqual(fields[0]["B"]["bits"], "3-22")
        self.assertEqual(fields[1].keys(), {"A"})
        self.assertEqual(fields[2]["B"]["bits"], "3-17")
        self.assertEqual(fields[3]["B"]["bits"], "3-17")


if __name__ == "__main__":
    unittest.main()
