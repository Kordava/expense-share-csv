"""Check the installed share calculator and its temporary file ownership."""

import io
import subprocess
import unittest
from tempfile import TemporaryFile
from unittest.mock import patch

from expense_share_csv import report


def shares(text):
    """Pipe expense data through the installed command."""
    return subprocess.run(["expense-share-csv"], input=text, capture_output=True, text=True, timeout=5)


class ShareTests(unittest.TestCase):
    """Exercise ordered output, complete validation, and explicit cleanup."""

    def test_order_and_percentage_values(self):
        """Emit the expected shares for two independent streamed inputs."""
        cases = [
            ("item,amount\nlabels,10\ntape,30\n", "item,share_percent\nlabels,25.00\ntape,75.00\n"),
            ('item,amount\n"ink, black",0.10\nstamps,0.20\n',
             'item,share_percent\n"ink, black",33.33\nstamps,66.67\n'),
        ]
        for data, table in cases:
            with self.subTest(data=data):
                result = shares(data)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, table)

    def test_invalid_last_row_produces_no_stdout(self):
        """Keep the table empty when the input ends with a malformed expense."""
        for value in ("broken", "0.125"):
            with self.subTest(value=value):
                result = shares(f"item,amount\nlabels,10\ntape,30\nlast,{value}\n")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("line 4", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_spool_closes_after_success_and_error(self):
        """Observe the real temporary file closing on normal and rejected inputs."""
        for data, valid in (("item,amount\nx,1\n", True), ("item,amount\nx,0\n", False)):
            with self.subTest(valid=valid):
                with TemporaryFile(mode="w+t", encoding="utf-8", newline="") as spool:
                    with patch("expense_share_csv.TemporaryFile", return_value=spool):
                        if valid:
                            report(io.StringIO(data), io.StringIO())
                        else:
                            with self.assertRaisesRegex(ValueError, "must be positive"):
                                report(io.StringIO(data), io.StringIO())
                    self.assertTrue(spool.closed)
