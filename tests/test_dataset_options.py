import unittest

from app.generator.r_generator import RGenerator
from app.parser.sas_parser import SASParser


class DatasetOptionsTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def generate_data_step(self, set_clause):
        sas_code = f"""
        data output_sales;
          set {set_clause};
        run;
        """
        return self.generator.generate(self.parser.parse(sas_code))

    def test_keep_only(self):
        r_code = self.generate_data_step("sales(keep=id revenue)")

        self.assertIn("output_sales <- sales |>", r_code)
        self.assertIn("select(id, revenue)", r_code)

    def test_drop_only(self):
        r_code = self.generate_data_step("sales(drop=temp)")

        self.assertIn("output_sales <- sales |>", r_code)
        self.assertIn("select(-temp)", r_code)

    def test_rename_only(self):
        r_code = self.generate_data_step("sales(rename=(old_name=new_name))")

        self.assertIn("output_sales <- sales |>", r_code)
        self.assertIn("rename(", r_code)
        self.assertIn("new_name = old_name", r_code)

    def test_keep_and_rename(self):
        r_code = self.generate_data_step(
            """
            sales(
              keep=id revenue
              rename=(old_name=new_name)
            )
            """
        )

        self.assertIn("select(id, revenue) |>", r_code)
        self.assertIn("rename(", r_code)
        self.assertIn("new_name = old_name", r_code)

    def test_drop_and_rename(self):
        r_code = self.generate_data_step(
            "sales(drop=temp rename=(old_name=new_name))"
        )

        self.assertIn("select(-temp) |>", r_code)
        self.assertIn("rename(", r_code)
        self.assertIn("new_name = old_name", r_code)

    def test_keep_drop_and_rename(self):
        r_code = self.generate_data_step(
            """
            sales(
              keep=id revenue
              drop=temp
              rename=(old_name=new_name)
            )
            """
        )

        self.assertIn("select(id, revenue) |>", r_code)
        self.assertIn("select(-temp) |>", r_code)
        self.assertIn("rename(", r_code)
        self.assertIn("new_name = old_name", r_code)


if __name__ == "__main__":
    unittest.main()
