import os

from app.parser.sas_parser import SASParser
from app.generator.r_generator import RGenerator
from app.reporting.report_generator import ReportGenerator
from app.validator.r_validator import RValidator


INPUT_FOLDER = "input"
OUTPUT_FOLDER = "output"

os.makedirs(
    OUTPUT_FOLDER,
    exist_ok=True
)

parser = SASParser()
generator = RGenerator()
report_generator = ReportGenerator()
validator = RValidator()

files_processed = 0

for filename in os.listdir(INPUT_FOLDER):

    if not filename.endswith(".sas"):
        continue

    input_path = os.path.join(
        INPUT_FOLDER,
        filename
    )

    with open(
        input_path,
        "r",
        encoding="utf-8"
    ) as file:

        sas_code = file.read()

    ast = parser.parse(sas_code)

    r_code = generator.generate(ast)

    validation_result = validator.validate(r_code)

    report = report_generator.generate(
        ast,
        r_code,
        sas_code
    )

    base_name = os.path.splitext(filename)[0]

    r_output_path = os.path.join(
        OUTPUT_FOLDER,
        f"{base_name}.R"
    )

    report_output_path = os.path.join(
        OUTPUT_FOLDER,
        f"{base_name}_report.txt"
    )

    ast_output_path = os.path.join(
        OUTPUT_FOLDER,
        f"{base_name}_ast.txt"
    )

    if validation_result.is_valid:
        with open(
            r_output_path,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(r_code)
    else:
        print(
            f"Skipped R output for {filename}: generated R failed validation."
        )

    with open(
        report_output_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(report)

    with open(
        ast_output_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(str(ast))

    files_processed += 1

    print(f"Converted: {filename}")

print()
print(f"Total Files Processed: {files_processed}")
