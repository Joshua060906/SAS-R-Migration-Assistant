import re

from app.models.ast_models import RegressionOperation


class ProcRegParser:

    def parse(self, sas_code):
        statements = []

        reg_blocks = re.finditer(
            r"proc\s+reg\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for block in reg_blocks:
            block_text = block.group()

            data_match = re.search(
                r"proc\s+reg\s+data\s*=\s*([&\w.]+)",
                block_text,
                re.IGNORECASE,
            )
            model_match = re.search(
                r"\bmodel\s+(\w+)\s*=\s*(.*?)\s*;",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )

            if data_match and model_match:
                statements.append(
                    RegressionOperation(
                        dataset=data_match.group(1).strip(),
                        dependent_variable=model_match.group(1).strip(),
                        independent_variables=model_match.group(2).split(),
                    )
                )

        return statements
