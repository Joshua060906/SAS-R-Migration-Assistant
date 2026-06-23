import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import TransposeOperation
from app.parser.sas_parser import SASParser


class ProcTransposeTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_wide_transpose(self):
        ast = self.parser.parse(
            "PROC TRANSPOSE DATA=dept_summary OUT=wide PREFIX=dept_; BY dept_id; ID salary_band; VAR avg_salary; RUN;"
        )
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, TransposeOperation) for s in ast.statements))
        self.assertIn("pivot_wider(", r_code)
        self.assertIn("id_cols = dept_id", r_code)
        self.assertIn("names_prefix = 'dept_'", r_code)

    def test_long_transpose(self):
        r_code = self.generator.generate(
            self.parser.parse("PROC TRANSPOSE DATA=sales OUT=long NAME=metric; VAR revenue units; RUN;")
        )

        self.assertIn("pivot_longer(", r_code)
        self.assertIn('names_to = "metric"', r_code)
        self.assertIn('values_to = "COL1"', r_code)

    def test_case_insensitive(self):
        r_code = self.generator.generate(
            self.parser.parse("proc transpose data=sales out=long; var revenue; run;")
        )

        self.assertIn("pivot_longer(", r_code)

    def test_garbage_input_no_crash(self):
        ast = self.parser.parse("proc transpose nonsense")

        self.assertEqual([], ast.statements)


if __name__ == "__main__":
    unittest.main()
