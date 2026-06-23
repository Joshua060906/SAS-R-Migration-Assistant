import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import SummaryOperation
from app.parser.sas_parser import SASParser


class ProcSummaryTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_summary_class_var(self):
        ast = self.parser.parse(
            "PROC SUMMARY DATA=sales NWAY; CLASS region; VAR revenue; OUTPUT OUT=region_sales SUM= MEAN= N=; RUN;"
        )
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, SummaryOperation) for s in ast.statements))
        self.assertIn("# NWAY: all class variable combinations included", r_code)
        self.assertIn("group_by(region)", r_code)
        self.assertIn("sum_revenue = sum(revenue, na.rm = TRUE)", r_code)
        self.assertIn("mean_revenue = mean(revenue, na.rm = TRUE)", r_code)
        self.assertIn("n_revenue = n()", r_code)

    def test_overall_summary(self):
        r_code = self.generator.generate(
            self.parser.parse("PROC SUMMARY DATA=sales; VAR revenue; OUTPUT OUT=overall SUM=; RUN;")
        )

        self.assertIn("overall <- sales |>", r_code)
        self.assertNotIn("group_by(", r_code)

    def test_case_insensitive(self):
        r_code = self.generator.generate(
            self.parser.parse("proc summary data=sales; var revenue; output out=overall max=; run;")
        )

        self.assertIn("max_revenue = max(revenue, na.rm = TRUE)", r_code)

    def test_garbage_input_no_crash(self):
        ast = self.parser.parse("proc summary nonsense")

        self.assertEqual([], ast.statements)


if __name__ == "__main__":
    unittest.main()
