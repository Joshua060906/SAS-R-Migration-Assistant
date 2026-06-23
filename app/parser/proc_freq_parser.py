import re

from app.models.ast_models import FreqOperation


class ProcFreqParser:

    def parse(self, sas_code):

        statements = []

        freq_blocks = re.finditer(
            r"proc\s+freq.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL
        )

        for block in freq_blocks:

            block_text = block.group()

            match = re.search(
                r"proc\s+freq\s+data\s*=\s*(\w+)\s*;\s*tables\s+(.*?)\s*;",
                block_text,
                re.IGNORECASE | re.DOTALL
            )

            if match:

                statements.append(
                    FreqOperation(
                        dataset=match.group(1).strip(),
                        columns=match.group(2).split()
                    )
                )

        return statements