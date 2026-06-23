import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import ProcReportOperation
from app.parser.sas_parser import SASParser


class ProcReportTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def _r_code(self, sas_code):
        ast = self.parser.parse(sas_code)
        return ast, self.generator.generate(ast)

    def test_basic_group_analysis_sum(self):
        ast, r_code = self._r_code(
            """
            PROC REPORT DATA=sales NOWD;
                COLUMNS region revenue;
                DEFINE region / GROUP 'Region';
                DEFINE revenue / ANALYSIS SUM 'Total Revenue';
            RUN;
            """
        )

        self.assertTrue(any(isinstance(s, ProcReportOperation) for s in ast.statements))
        self.assertIn("group_by(region)", r_code)
        self.assertIn("summarise(", r_code)
        self.assertIn("revenue = sum(revenue, na.rm = TRUE)", r_code)

    def test_rbreak_after_summarize_adds_totals(self):
        _, r_code = self._r_code(
            """
            PROC REPORT DATA=sales NOWD;
                COLUMNS region revenue;
                DEFINE region / GROUP 'Region';
                DEFINE revenue / ANALYSIS SUM 'Total Revenue';
                RBREAK AFTER / SUMMARIZE SKIP;
            RUN;
            """
        )

        self.assertIn("totals_row <- report_sales |>", r_code)
        self.assertIn("bind_rows(report_sales, totals_row)", r_code)
        self.assertIn("across(where(is.character), ~ 'TOTAL')", r_code)

    def test_break_after_var_summarize_adds_subtotals(self):
        _, r_code = self._r_code(
            """
            PROC REPORT DATA=employees NOWD;
                COLUMNS dept team salary;
                DEFINE dept / GROUP 'Department';
                DEFINE team / GROUP 'Team';
                DEFINE salary / ANALYSIS SUM 'Salary';
                BREAK AFTER dept / SUMMARIZE;
            RUN;
            """
        )

        self.assertIn("subtotals <- report_employees |>", r_code)
        self.assertIn("group_by(dept)", r_code)
        self.assertIn("bind_rows(report_employees, subtotals)", r_code)
        self.assertIn("across(where(is.character), ~ 'SUBTOTAL')", r_code)

    def test_display_only_selects_columns_without_group_by(self):
        _, r_code = self._r_code(
            """
            PROC REPORT DATA=customers NOWD;
                COLUMNS custid name email region;
                DEFINE custid / DISPLAY 'Customer ID';
                DEFINE name / DISPLAY 'Name';
                DEFINE email / DISPLAY 'Email';
                DEFINE region / DISPLAY 'Region';
            RUN;
            """
        )

        self.assertIn("select(custid, name, email, region)", r_code)
        self.assertNotIn("group_by(", r_code)

    def test_computed_column_adds_mutate_and_todo(self):
        _, r_code = self._r_code(
            """
            PROC REPORT DATA=employees NOWD;
                COLUMNS dept salary total_comp;
                DEFINE dept / GROUP 'Department';
                DEFINE salary / ANALYSIS SUM 'Salary';
                DEFINE total_comp / COMPUTED 'Total Comp';
            RUN;
            """
        )

        self.assertIn("# TODO: COMPUTED column total_comp requires manual conversion", r_code)
        self.assertIn("total_comp = NA  # TODO: implement computed expression", r_code)

    def test_across_column_adds_pivot_and_todo(self):
        _, r_code = self._r_code(
            """
            PROC REPORT DATA=survey NOWD;
                COLUMNS region quarter revenue;
                DEFINE region / GROUP 'Region';
                DEFINE quarter / ACROSS 'Quarter';
                DEFINE revenue / ANALYSIS SUM 'Revenue';
            RUN;
            """
        )

        self.assertIn("# TODO: verify ACROSS pivot value column and fill behavior", r_code)
        self.assertIn("pivot_wider(", r_code)
        self.assertIn("names_from = quarter", r_code)

    def test_mixed_group_display_analysis(self):
        _, r_code = self._r_code(
            """
            PROC REPORT DATA=sales NOWD;
                COLUMNS region product revenue;
                DEFINE region / GROUP 'Region';
                DEFINE product / DISPLAY 'Product';
                DEFINE revenue / ANALYSIS SUM 'Revenue';
            RUN;
            """
        )

        self.assertIn("group_by(region, product)", r_code)
        self.assertIn("revenue = sum(revenue, na.rm = TRUE)", r_code)

    def test_minimal_block_does_not_crash(self):
        ast, r_code = self._r_code(
            """
            PROC REPORT DATA=sales;
            RUN;
            """
        )

        self.assertTrue(any(isinstance(s, ProcReportOperation) for s in ast.statements))
        self.assertIn("report_sales <- sales", r_code)

    def test_case_insensitive_input(self):
        ast, r_code = self._r_code(
            """
            proc report data=sales nowd;
                columns region revenue;
                define region / group 'Region';
                define revenue / analysis sum 'Revenue';
            run;

            PROC REPORT DATA=customers NOWD;
                COLUMNS name;
                DEFINE name / DISPLAY 'Name';
            RUN;
            """
        )

        self.assertEqual(
            2,
            sum(isinstance(s, ProcReportOperation) for s in ast.statements),
        )
        self.assertIn("report_sales <- sales", r_code)
        self.assertIn("report_customers <- customers", r_code)

    def test_format_option_generates_comment(self):
        _, r_code = self._r_code(
            """
            PROC REPORT DATA=sales NOWD;
                COLUMNS region revenue;
                DEFINE region / GROUP 'Region';
                DEFINE revenue / ANALYSIS SUM FORMAT=dollar12.2 'Total Revenue';
            RUN;
            """
        )

        self.assertIn("# format: dollar12.2", r_code)


if __name__ == "__main__":
    unittest.main()
