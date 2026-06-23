import re

from app.models.ast_models import ImportOperation


class ProcImportParser:

    def parse(self, sas_code):
        statements = []

        import_blocks = re.finditer(
            r"proc\s+import\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for block in import_blocks:
            block_text = block.group()

            out_match = re.search(
                r"\bout\s*=\s*([&\w.]+)",
                block_text,
                re.IGNORECASE,
            )
            file_match = re.search(
                r"\b(?:datafile|file)\s*=\s*['\"]([^'\"]+)['\"]",
                block_text,
                re.IGNORECASE,
            )
            dbms_match = re.search(
                r"\bdbms\s*=\s*(\w+)",
                block_text,
                re.IGNORECASE,
            )
            getnames_match = re.search(
                r"\bgetnames\s*=\s*(yes|no)",
                block_text,
                re.IGNORECASE,
            )
            datarow_match = re.search(
                r"\bdatarow\s*=\s*(\d+)",
                block_text,
                re.IGNORECASE,
            )
            sheet_match = re.search(
                r"\bsheet\s*=\s*['\"]([^'\"]+)['\"]",
                block_text,
                re.IGNORECASE,
            )

            if out_match and file_match:
                statements.append(
                    ImportOperation(
                        output_dataset=out_match.group(1).strip(),
                        file_path=file_match.group(1).strip(),
                        dbms=dbms_match.group(1).upper() if dbms_match else "CSV",
                        getnames=(
                            getnames_match.group(1).lower() != "no"
                            if getnames_match
                            else True
                        ),
                        datarow=int(datarow_match.group(1)) if datarow_match else 1,
                        sheet=sheet_match.group(1) if sheet_match else None,
                    )
                )

        return statements
