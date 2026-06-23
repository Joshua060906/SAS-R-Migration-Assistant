import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import ProcFormatOperation
from app.parser.sas_parser import SASParser


class ProcFormatTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_character_format(self):
        ast = self.parser.parse(
            "PROC FORMAT; VALUE $region_fmt 'N' = 'North' 'S' = 'South'; RUN;"
        )
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, ProcFormatOperation) for s in ast.statements))
        self.assertIn("# PROC FORMAT: $region_fmt", r_code)
        self.assertIn("'N' = 'North'", r_code)

    def test_numeric_range_format(self):
        r_code = self.generator.generate(
            self.parser.parse("PROC FORMAT; VALUE salary_fmt LOW-50000='Low' 50001-HIGH='High'; RUN;")
        )

        self.assertIn("salary_fmt <- function(x)", r_code)
        self.assertIn("x <= 50000", r_code)
        self.assertIn("x > 50001", r_code)

    def test_case_insensitive(self):
        r_code = self.generator.generate(
            self.parser.parse("proc format; value $yn 'Y'='Yes'; run;")
        )

        self.assertIn("# PROC FORMAT: $yn", r_code)

    def test_garbage_input_no_crash(self):
        ast = self.parser.parse("proc format garbage")

        self.assertEqual([], ast.statements)


if __name__ == "__main__":
    unittest.main()
