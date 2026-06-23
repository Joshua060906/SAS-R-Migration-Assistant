import re

from app.models.ast_models import MeansOperation


class ProcMeansParser:

    def parse(self, sas_code):

        statements = []

        means_blocks = re.finditer(
            r"proc\s+means.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL
        )

        for block in means_blocks:

            block_text = block.group()

            match = re.search(
                r"""
                proc\s+means

                \s+

                data\s*=\s*

                ([&\w]+)

                \s*;

                \s*

                var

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
                    MeansOperation(
                        dataset=dataset,
                        columns=columns
                    )
                )

        return statements