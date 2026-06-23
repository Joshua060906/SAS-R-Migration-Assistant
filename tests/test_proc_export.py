import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import ExportOperation
from app.parser.sas_parser import SASParser


class ProcExportTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_csv_export(self):
        ast = self.parser.parse(
            "PROC EXPORT DATA=sales OUTFILE='sales.csv' DBMS=CSV REPLACE; RUN;"
        )
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, ExportOperation) for s in ast.statements))
        self.assertIn("write.csv(", r_code)
        self.assertIn("file = 'sales.csv'", r_code)

    def test_minimal_export_defaults(self):
        r_code = self.generator.generate(
            self.parser.parse("PROC EXPORT DATA=sales OUTFILE='sales.csv'; RUN;")
        )

        self.assertIn("write.csv(", r_code)

    def test_case_insensitive_excel(self):
        r_code = self.generator.generate(
            self.parser.parse("proc export data=sales outfile='sales.xlsx' dbms=xlsx; run;")
        )

        self.assertIn("write_xlsx(", r_code)

    def test_garbage_input_no_crash(self):
        ast = self.parser.parse("proc export nonsense")

        self.assertEqual([], ast.statements)


if __name__ == "__main__":
    unittest.main()
