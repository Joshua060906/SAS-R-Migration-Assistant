import re

from app.models.ast_models import MergeOperation


class MergeParser:

    def parse(self, sas_code):

        statements = []

        merge_blocks = re.finditer(
            r"data\s+.*?merge\s+.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL
        )

        for block in merge_blocks:

            block_text = block.group()

            output_match = re.search(
                r"data\s+(\w+)\s*;",
                block_text,
                re.IGNORECASE
            )

            merge_match = re.search(
                r"merge\s+(\w+)\s+(\w+)\s*;",
                block_text,
                re.IGNORECASE
            )

            by_match = re.search(
                r"by\s+(.*?)\s*;",
                block_text,
                re.IGNORECASE
            )

            if output_match and merge_match and by_match:

                statements.append(
                    MergeOperation(
                        output_dataset=output_match.group(1),
                        left_dataset=merge_match.group(1),
                        right_dataset=merge_match.group(2),
                        by_columns=by_match.group(1).split()
                    )
                )

        return statements