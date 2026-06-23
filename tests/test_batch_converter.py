import tempfile
import unittest
from pathlib import Path

from app.batch.batch_converter import BatchConverter
from app.generator.r_generator import RGenerator
from app.parser.sas_parser import SASParser
from app.reporting.report_generator import ReportGenerator


class BatchConverterTests(unittest.TestCase):

    def setUp(self):
        self.converter = BatchConverter(
            SASParser(),
            RGenerator(),
            ReportGenerator(),
        )

    def test_convert_folder(self):
        with tempfile.TemporaryDirectory() as input_dir, tempfile.TemporaryDirectory() as output_dir:
            Path(input_dir, "sales.sas").write_text(
                "proc means data=sales; var revenue; run;",
                encoding="utf-8",
            )

            summary = self.converter.convert_folder(input_dir, output_dir)

            self.assertEqual(1, summary["total_files"])
            self.assertEqual(1, summary["successful"])
            self.assertTrue(Path(output_dir, "sales.R").exists())
            self.assertTrue(Path(output_dir, "batch_migration_report.json").exists())

    def test_no_files(self):
        with tempfile.TemporaryDirectory() as input_dir, tempfile.TemporaryDirectory() as output_dir:
            summary = self.converter.convert_folder(input_dir, output_dir)

            self.assertEqual("no_files", summary["status"])

    def test_recursive(self):
        with tempfile.TemporaryDirectory() as input_dir, tempfile.TemporaryDirectory() as output_dir:
            nested = Path(input_dir, "nested")
            nested.mkdir()
            Path(nested, "sales.sas").write_text(
                "proc means data=sales; var revenue; run;",
                encoding="utf-8",
            )

            summary = self.converter.convert_folder(input_dir, output_dir, recursive=True)

            self.assertEqual(1, summary["successful"])

    def test_garbage_file_no_crash(self):
        with tempfile.TemporaryDirectory() as input_dir, tempfile.TemporaryDirectory() as output_dir:
            Path(input_dir, "bad.sas").write_text(
                "garbage",
                encoding="utf-8",
            )

            summary = self.converter.convert_folder(input_dir, output_dir)

            self.assertEqual(1, summary["successful"])


if __name__ == "__main__":
    unittest.main()
