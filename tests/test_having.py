import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import SQLGroupByOperation
from app.parser.sas_parser import SASParser


class HavingTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_having_after_summarise(self):
        ast = self.parser.parse(
            "PROC SQL; CREATE TABLE grouped AS SELECT region, SUM(revenue) AS total_revenue FROM sales GROUP BY region HAVING total_revenue > 1000; QUIT;"
        )
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, SQLGroupByOperation) for s in ast.statements))
        self.assertLess(r_code.index("summarise("), r_code.index("filter(total_revenue > 1000)"))

    def test_no_having(self):
        r_code = self.generator.generate(
            self.parser.parse("PROC SQL; CREATE TABLE grouped AS SELECT region, SUM(revenue) AS total_revenue FROM sales GROUP BY region; QUIT;")
        )

        self.assertIn('.groups = "drop"', r_code)

    def test_case_insensitive(self):
        r_code = self.generator.generate(
            self.parser.parse("proc sql; create table grouped as select region, sum(revenue) as total_revenue from sales group by region having total_revenue > 0; quit;")
        )

        self.assertIn("filter(total_revenue > 0)", r_code)

    def test_garbage_input_no_crash(self):
        ast = self.parser.parse("proc sql; having broken; quit;")

        self.assertEqual([], ast.statements)


if __name__ == "__main__":
    unittest.main()
