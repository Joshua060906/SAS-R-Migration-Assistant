import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import SQLCaseWhenOperation
from app.parser.sas_parser import SASParser


class CaseWhenTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_multi_branch_case_when(self):
        sas_code = """
        PROC SQL;
          CREATE TABLE flagged AS
          SELECT id,
            CASE
              WHEN SUM(amount) > 100000 THEN 'HIGH'
              WHEN SUM(amount) > 50000 THEN 'MED'
              ELSE 'LOW'
            END AS spend_category
          FROM sales;
        QUIT;
        """
        ast = self.parser.parse(sas_code)
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, SQLCaseWhenOperation) for s in ast.statements))
        self.assertIn("case_when(", r_code)
        self.assertIn("sum(amount, na.rm = TRUE) > 100000", r_code)
        self.assertIn('TRUE ~ "LOW"', r_code)

    def test_single_branch_no_crash(self):
        r_code = self.generator.generate(
            self.parser.parse("PROC SQL; CREATE TABLE f AS SELECT id, CASE WHEN amount > 0 THEN 'Y' ELSE 'N' END AS flag FROM sales; QUIT;")
        )

        self.assertIn("if_else(", r_code)

    def test_case_insensitive(self):
        r_code = self.generator.generate(
            self.parser.parse("proc sql; create table f as select id, case when amount > 0 then 'Y' else 'N' end as flag from sales; quit;")
        )

        self.assertIn("flag", r_code)

    def test_garbage_input_no_crash(self):
        ast = self.parser.parse("proc sql; case broken; quit;")

        self.assertEqual([], ast.statements)


if __name__ == "__main__":
    unittest.main()
