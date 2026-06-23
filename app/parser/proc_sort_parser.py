import re

from app.models.ast_models import SortOperation


class ProcSortParser:

    def parse(self, sas_code):

        statements = []

        sort_blocks = re.finditer(
            r"proc\s+sort.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL
        )

        for block in sort_blocks:

            block_text = block.group()

            match = re.search(
                r"""
                proc\s+sort

                \s+

                data\s*=\s*

                ([&\w]+)

                \s*;

                \s*

                by

                \s+

                (.*?)

                \s*;
                """,
                block_text,
                re.IGNORECASE | re.DOTALL | re.VERBOSE
            )

            if match:

                dataset = match.group(1).strip()

                columns = [
                    col.strip()
                    for col in match.group(2).split()
                ]

                statements.append(
                    SortOperation(
                        dataset=dataset,
                        columns=columns
                    )
                )

        return statements