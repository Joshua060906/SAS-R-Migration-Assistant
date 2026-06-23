import unittest

from app.generator.r_generator import RGenerator
from app.parser.sas_parser import SASParser


class MacroExpansionTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_macro_call_expands_summary(self):
        sas_code = """
        %macro summarize_by_group(indata, groupvar, analysisvar, outdata);
          proc summary data=&indata;
            class &groupvar;
            var &analysisvar;
            output out=&outdata mean=;
          run;
        %mend;
        %summarize_by_group(indata=employee_full, groupvar=dept_id, analysisvar=salary, outdata=dept_salary_summary);
        """
        r_code = self.generator.generate(self.parser.parse(sas_code))

        self.assertIn("# Expanded macro: summarize_by_group", r_code)
        self.assertIn("dept_salary_summary <- employee_full |>", r_code)
        self.assertIn("group_by(dept_id)", r_code)

    def test_unknown_macro_todo(self):
        r_code = self.generator.generate(
            self.parser.parse("%unknown_macro(indata=sales);")
        )

        self.assertIn("manual expansion required", r_code)

    def test_case_insensitive(self):
        r_code = self.generator.generate(
            self.parser.parse("%MACRO m(); proc means data=sales; var revenue; run; %MEND; %m();")
        )

        self.assertIn("# Expanded macro: m", r_code)

    def test_garbage_input_no_crash(self):
        ast = self.parser.parse("%")

        self.assertEqual([], ast.statements)


if __name__ == "__main__":
    unittest.main()
