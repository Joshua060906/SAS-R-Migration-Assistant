import os

from app.validator.r_validator import RValidator


class FileManager:

    OUTPUT_DIR = "output"

    def __init__(self):

        os.makedirs(
            self.OUTPUT_DIR,
            exist_ok=True
        )

    def save_r_code(self, r_code):
        validation_result = RValidator().validate(r_code)

        if not validation_result.is_valid:
            raise ValueError(
                "Generated R failed validation and was not saved: "
                + "; ".join(validation_result.errors)
            )

        path = os.path.join(
            self.OUTPUT_DIR,
            "converted_code.R"
        )

        with open(
            path,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(r_code)

        return path

    def save_report(self, report):

        path = os.path.join(
            self.OUTPUT_DIR,
            "migration_report.txt"
        )

        with open(
            path,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(report)

        return path

    def save_ast(self, ast):

        path = os.path.join(
            self.OUTPUT_DIR,
            "ast_dump.txt"
        )

        with open(
            path,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(str(ast))

        return path
