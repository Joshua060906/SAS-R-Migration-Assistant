import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import ImportOperation
from app.parser.sas_parser import SASParser


class ProcImportTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_csv_import_options(self):
        ast = self.parser.parse(
            "PROC IMPORT DATAFILE='sales.csv' OUT=sales DBMS=CSV; GETNAMES=NO; DATAROW=3; RUN;"
        )
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, ImportOperation) for s in ast.statements))
        self.assertIn("read.csv(", r_code)
        self.assertIn("header = FALSE", r_code)
        self.assertIn("skip = 2", r_code)

    def test_minimal_import_defaults(self):
        r_code = self.generator.generate(
            self.parser.parse("PROC IMPORT DATAFILE='sales.csv' OUT=sales; RUN;")
        )

        self.assertIn("header = TRUE", r_code)

    def test_case_insensitive_excel(self):
        r_code = self.generator.generate(
            self.parser.parse("proc import datafile='sales.xlsx' out=sales dbms=xlsx; sheet='Q1'; run;")
        )

        self.assertIn("read_excel(", r_code)
        self.assertIn("sheet = 'Q1'", r_code)

    def test_garbage_input_no_crash(self):
        ast = self.parser.parse("proc import nonsense")

        self.assertEqual([], ast.statements)


if __name__ == "__main__":
    unittest.main()
