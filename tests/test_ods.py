import unittest

from app.generator.r_generator import RGenerator
from app.models.ast_models import ODSStatement
from app.parser.sas_parser import SASParser


class ODSTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def _r_code(self, sas_code):
        ast = self.parser.parse(sas_code)
        return ast, self.generator.generate(ast)

    def test_ods_html_file_open(self):
        ast, r_code = self._r_code("ODS HTML FILE='report.html';")

        self.assertTrue(any(isinstance(s, ODSStatement) for s in ast.statements))
        self.assertIn("sink('report.html')", r_code)
        self.assertIn("ODS HTML output", r_code)

    def test_ods_html_close(self):
        _, r_code = self._r_code("ODS HTML CLOSE;")

        self.assertIn("sink()", r_code)
        self.assertIn("ODS HTML CLOSE", r_code)

    def test_ods_output_capture(self):
        _, r_code = self._r_code(
            """
            ODS OUTPUT Summary=mydata;
            PROC MEANS DATA=sales;
              VAR revenue;
            RUN;
            """
        )

        self.assertIn("mydata <- sales |>", r_code)
        self.assertIn("summarise(across(where(is.numeric)", r_code)

    def test_ods_pdf_file_open(self):
        _, r_code = self._r_code("ODS PDF FILE='report.pdf';")

        self.assertIn("pdf('report.pdf')", r_code)
        self.assertIn("ODS PDF", r_code)

    def test_ods_exclude_all(self):
        _, r_code = self._r_code("ODS EXCLUDE ALL;")

        self.assertIn("invisible({", r_code)
        self.assertIn("ODS EXCLUDE ALL", r_code)

    def test_unknown_ods_destination_todo(self):
        _, r_code = self._r_code("ODS POWERPOINT FILE='slides.pptx';")

        self.assertIn("# TODO: ODS ODS POWERPOINT FILE='slides.pptx'; has no direct R equivalent", r_code)


if __name__ == "__main__":
    unittest.main()
