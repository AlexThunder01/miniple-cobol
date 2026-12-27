"""Checks for scripts/vicinanza_training.py. They need neither GnuCOBOL nor PyTorch."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from vicinanza_training import Training, symbols  # noqa: E402


def program(formula, name="TASK", declaration=""):
    lines = [declaration, "PROCEDURE DIVISION USING LINKED-ITEMS.", f"    {formula}", "    GOBACK."]
    body = "".join(f"       {line}\n" for line in lines if line)
    return body + f"\n       END PROGRAM {name}.\n"


class ClosenessTest(unittest.TestCase):
    def test_names_do_not_count(self):
        first = symbols(program("COMPUTE RESULT = L-A * L-B", "ONE"))
        self.assertEqual(first, symbols(program("COMPUTE RESULT = L-X * L-Y", "TWO")))
        self.assertNotEqual(first, symbols(program("COMPUTE RESULT = L-A * L-A")))
        self.assertNotEqual(first, symbols(program("COMPUTE RESULT = L-A + L-B")))

    def test_declared_names_do_not_count(self):
        codes = {
            symbols(program(f"MOVE {name} TO RESULT", declaration=f"01 {name} PIC 9(4)."))
            for name in ("TOTAL", "WS-SUM")
        }
        self.assertEqual(len(codes), 1)

    def test_closeness(self):
        base = symbols(program("COMPUTE RESULT = L-A * L-B / 100"))
        training = Training([base])
        self.assertEqual(training.closeness(base), 1)
        near = training.closeness(symbols(program("COMPUTE RESULT = L-A * L-B / 10")))
        far = training.closeness(symbols(program("MOVE FUNCTION REVERSE(L-TEXT) TO RESULT")))
        self.assertTrue(0 < far < near < 1)


if __name__ == "__main__":
    unittest.main()
