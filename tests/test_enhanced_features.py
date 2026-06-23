import unittest
import re

from app.generator.r_generator import RGenerator
from app.models.ast_models import (
    ExportOperation,
    GLMOperation,
    ImportOperation,
    LogisticOperation,
    ProcReportOperation,
    RegressionOperation,
    SQLCaseWhenOperation,
    SQLJoinOperation,
    SummaryOperation,
    TabulateOperation,
    TransposeOperation,
    UnsupportedOperation,
)
from app.parser.sas_parser import SASParser
from app.reporting.report_generator import ReportGenerator
from app.validator.r_validator import RValidator


class EnhancedFeatureIntegrationTests(unittest.TestCase):

    def setUp(self):
        self.parser = SASParser()
        self.generator = RGenerator()

    def test_phase_one_features_generate_r(self):
        sas_code = """
        proc import datafile="customers.csv" out=customers dbms=csv replace;
        run;

        proc export data=customers outfile="customers_out.csv" dbms=csv replace;
        run;

        proc reg data=customers;
          model spend = age income;
        run;

        proc transpose data=customers out=wide_customers;
          by id;
          id month;
          var spend;
        run;
        """

        ast = self.parser.parse(sas_code)
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, ImportOperation) for s in ast.statements))
        self.assertTrue(any(isinstance(s, ExportOperation) for s in ast.statements))
        self.assertTrue(any(isinstance(s, RegressionOperation) for s in ast.statements))
        self.assertTrue(any(isinstance(s, TransposeOperation) for s in ast.statements))
        self.assertIn("customers <- read.csv(", r_code)
        self.assertIn("'customers.csv'", r_code)
        self.assertIn("write.csv(", r_code)
        self.assertIn("customers_lm <- lm(", r_code)
        self.assertIn("pivot_wider(", r_code)
        self.assertTrue(RValidator().validate(r_code).is_valid)

    def test_phase_two_sql_and_summary_features(self):
        sas_code = """
        proc summary data=sales;
          class region;
          var revenue;
          output out=region_sales sum=;
        run;

        proc tabulate data=sales;
          class region;
          var revenue;
          table region, revenue*mean;
        run;

        proc sql;
          create table flagged as
          select id,
                 case when revenue > 100 then 'high' else 'low' end as band
          from sales;
        quit;

        proc sql;
          create table joined as
          select *
          from sales a
          inner join customers b
          on a.id = b.id;
        quit;

        proc sql;
          create table right_joined as
          select *
          from sales a
          right join customers b
          on a.id = b.id;
        quit;

        proc sql;
          create table grouped as
          select region, sum(revenue) as total_revenue
          from sales
          group by region
          having total_revenue > 1000;
        quit;
        """

        ast = self.parser.parse(sas_code)
        r_code = self.generator.generate(ast)

        self.assertTrue(any(isinstance(s, SummaryOperation) for s in ast.statements))
        self.assertTrue(any(isinstance(s, TabulateOperation) for s in ast.statements))
        self.assertTrue(any(isinstance(s, SQLCaseWhenOperation) for s in ast.statements))
        self.assertTrue(
            any(isinstance(s, SQLJoinOperation) and s.join_type == "inner" for s in ast.statements)
        )
        self.assertTrue(
            any(isinstance(s, SQLJoinOperation) and s.join_type == "right" for s in ast.statements)
        )
        self.assertIn("inner_join(", r_code)
        self.assertIn("right_join(", r_code)
        self.assertIn("if_else(", r_code)
        self.assertIn('.groups = "drop"', r_code)
        self.assertIn("filter(total_revenue > 1000)", r_code)
        self.assertTrue(RValidator().validate(r_code).is_valid)

    def test_phase_three_models_and_unsupported_fallback(self):
        sas_code = """
        %macro choose(flag);
          %if &flag = 1 %then %do;
            proc means data=sales;
              var revenue;
            run;
          %end;
        %mend;

        proc logistic data=customers;
          model churn(event='1') = age income;
        run;

        proc glm data=customers;
          model spend = age income;
        run;

        proc report data=customers;
        run;
        """

        ast = self.parser.parse(sas_code)
        r_code = self.generator.generate(ast)
        report = ReportGenerator().generate(ast, r_code)

        self.assertTrue(any(isinstance(s, LogisticOperation) for s in ast.statements))
        self.assertTrue(any(isinstance(s, GLMOperation) for s in ast.statements))
        self.assertTrue(any(isinstance(s, ProcReportOperation) for s in ast.statements))
        self.assertIn("family = binomial()", r_code)
        self.assertIn("customers_glm <- lm(", r_code)
        self.assertIn("report_customers <- customers", r_code)
        self.assertIn("ADVANCED MACRO LOGIC", report)

    def test_single_unsupported_majority_converted_is_medium_risk(self):
        sas_code = """
        proc import datafile="customers.csv" out=customers dbms=csv replace;
        run;

        proc reg data=customers;
          model spend = age income;
        run;

        proc summary data=customers;
          class region;
          var spend;
          output out=region_spend sum=;
        run;

        proc sql;
          create table filtered as
          select *
          from customers
          where spend > 100;
        quit;

        proc chart data=customers;
        run;
        """

        ast = self.parser.parse(sas_code)
        r_code = self.generator.generate(ast)
        report = ReportGenerator().generate(ast, r_code)

        validation_result = RValidator().validate(r_code)
        overall_match = re.search(
            r"Overall Confidence: ([0-9.]+)%",
            report,
        )
        conversion_match = re.search(
            r"Conversion Confidence: ([0-9.]+)%",
            report,
        )

        self.assertTrue(validation_result.is_valid)
        self.assertEqual(
            1,
            sum(isinstance(s, UnsupportedOperation) for s in ast.statements),
        )
        self.assertIsNotNone(overall_match)
        self.assertIsNotNone(conversion_match)
        self.assertGreaterEqual(float(overall_match.group(1)), 80)
        self.assertLessEqual(float(overall_match.group(1)), 100)
        self.assertGreaterEqual(float(conversion_match.group(1)), 80)
        self.assertLessEqual(float(conversion_match.group(1)), 100)
        self.assertIn("Migration Risk: MEDIUM", report)
        self.assertIn("Balanced Conversion Note", report)


if __name__ == "__main__":
    unittest.main()
