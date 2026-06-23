import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import TabulateOperation
from app.parser.sas_parser import SASParser


class ProcTabulateTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_basic_tabulate(self):
        ast = self.parser.parse(
            "PROC TABULATE DATA=sales; CLASS region; VAR revenue; TABLE region, revenue*(SUM MEAN); RUN;"
        )
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, TabulateOperation) for s in ast.statements))
        self.assertIn("# PROC TABULATE: region x revenue", r_code)
        self.assertIn("tabulate_result <- sales |>", r_code)
        self.assertIn("print(tabulate_result)", r_code)

    def test_all_and_pctn(self):
        r_code = self.generator.generate(
            self.parser.parse("PROC TABULATE DATA=sales; CLASS region; VAR revenue; TABLE ALL region, revenue*(SUM PCTN); RUN;")
        )

        self.assertIn("tabulate_all <- sales |>", r_code)
        self.assertIn("PCTN requires manual calculation", r_code)

    def test_case_insensitive(self):
        r_code = self.generator.generate(
            self.parser.parse("proc tabulate data=sales; class region; var revenue; table region, revenue*mean; run;")
        )

        self.assertIn("mean_revenue = mean(revenue, na.rm = TRUE)", r_code)

    def test_garbage_input_no_crash(self):
        ast = self.parser.parse("proc tabulate nonsense")

        self.assertEqual([], ast.statements)


if __name__ == "__main__":
    unittest.main()
