import re
from app.parser.proc_sql_parser import ProcSQLParser
from app.parser.proc_sort_parser import ProcSortParser
from app.parser.proc_means_parser import ProcMeansParser
from app.parser.proc_summary_parser import ProcSummaryParser

from app.models.ast_models import (
    AdvancedMacroLogicOperation,
    MacroOperation
)


class MacroParser:

    def parse(self, sas_code):

        statements = []

        sql_parser = ProcSQLParser()
        sort_parser = ProcSortParser()
        means_parser = ProcMeansParser()
        summary_parser = ProcSummaryParser()

        matches = re.finditer(
            r"""
            %macro

            \s+

            (\w+)

            \((.*?)\)

            \s*;

            (.*?)

            %mend

            \s*;
            """,
            sas_code,
            re.IGNORECASE | re.DOTALL | re.VERBOSE
        )

        for match in matches:

            params = []

            if match.group(2).strip():

                params = [
                    p.strip()
                    for p in match.group(2).split(",")
                ]

            body = match.group(3).strip()

            inner_operations = []

            inner_operations.extend(
                sql_parser.parse(body)
            )
            inner_operations.extend(
                sort_parser.parse(body)
            )

            inner_operations.extend(
                means_parser.parse(body)
            )
            inner_operations.extend(
                summary_parser.parse(body)
            )

            for keyword in ["%if", "%do", "%sysfunc"]:
                if re.search(
                    re.escape(keyword),
                    body,
                    re.IGNORECASE
                ):
                    inner_operations.append(
                        AdvancedMacroLogicOperation(
                            macro_name=match.group(1),
                            logic_type=keyword.upper()
                        )
                    )

            statements.append(
                MacroOperation(
                    name=match.group(1),
                    parameters=params,
                    body=body,
                    inner_operations=inner_operations
                )
            )

        return statements
