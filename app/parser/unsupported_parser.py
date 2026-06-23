import re

from app.models.ast_models import UnsupportedOperation


class UnsupportedParser:

    def parse(self, sas_code):
        statements = []

        supported_procs = {
            "anova",
            "export",
            "format",
            "freq",
            "glm",
            "import",
            "logistic",
            "means",
            "report",
            "reg",
            "sort",
            "sql",
            "summary",
            "tabulate",
            "transpose",
        }
        explicitly_unsupported = {
            "chart",
            "gplot",
        }

        for proc_match in re.finditer(
            r"\bproc\s+(\w+)\b(.*?)(?:run|quit)\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        ):
            proc_name = proc_match.group(1).lower()
            proc_block = proc_match.group(0)

            if proc_name in explicitly_unsupported:
                statements.append(
                    UnsupportedOperation(
                        feature_name=f"PROC {proc_name.upper()}"
                    )
                )
                continue

            if proc_name not in supported_procs:
                statements.append(
                    UnsupportedOperation(
                        feature_name=f"PROC {proc_name.upper()}"
                    )
                )
                continue

            if proc_name in {"import", "export"} and not re.search(
                r"\bdbms\s*=\s*csv\b",
                proc_block,
                re.IGNORECASE,
            ):
                statements.append(
                    UnsupportedOperation(
                        feature_name=f"PROC {proc_name.upper()} non-CSV DBMS"
                    )
                )

        unsupported_statements = [
            (
                r"\bgoptions\b",
                "GOPTIONS",
            ),
        ]

        for pattern, feature_name in unsupported_statements:
            if re.search(pattern, sas_code, re.IGNORECASE):
                statements.append(
                    UnsupportedOperation(
                        feature_name=feature_name
                    )
                )

        return statements
