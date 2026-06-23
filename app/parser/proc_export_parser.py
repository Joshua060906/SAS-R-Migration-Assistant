import re

from app.models.ast_models import ExportOperation


class ProcExportParser:

    def parse(self, sas_code):
        statements = []

        export_blocks = re.finditer(
            r"proc\s+export\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for block in export_blocks:
            block_text = block.group()

            data_match = re.search(
                r"\bdata\s*=\s*([&\w.]+)",
                block_text,
                re.IGNORECASE,
            )
            file_match = re.search(
                r"\b(?:outfile|file)\s*=\s*['\"]([^'\"]+)['\"]",
                block_text,
                re.IGNORECASE,
            )
            dbms_match = re.search(
                r"\bdbms\s*=\s*(\w+)",
                block_text,
                re.IGNORECASE,
            )
            replace_match = re.search(
                r"\breplace\b",
                block_text,
                re.IGNORECASE,
            )

            if data_match and file_match:
                statements.append(
                    ExportOperation(
                        input_dataset=data_match.group(1).strip(),
                        file_path=file_match.group(1).strip(),
                        dbms=dbms_match.group(1).upper() if dbms_match else "CSV",
                        replace=bool(replace_match),
                    )
                )

        return statements
