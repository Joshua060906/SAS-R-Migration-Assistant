import re

from app.models.ast_models import ANOVAOperation, GLMOperation, LogisticOperation


class ProcModelParser:

    def parse(self, sas_code):
        statements = []
        statements.extend(self._parse_logistic(sas_code))
        statements.extend(self._parse_glm(sas_code))
        statements.extend(self._parse_anova(sas_code))
        return statements

    def _parse_logistic(self, sas_code):
        statements = []

        for block in re.finditer(
            r"proc\s+logistic\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        ):
            block_text = block.group()
            data_match = re.search(
                r"proc\s+logistic\s+data\s*=\s*([&\w.]+)",
                block_text,
                re.IGNORECASE,
            )
            model_match = re.search(
                r"\bmodel\s+(\w+)(?:\s*\([^)]*\))?\s*=\s*(.*?)\s*;",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )

            if data_match and model_match:
                statements.append(
                    LogisticOperation(
                        dataset=data_match.group(1).strip(),
                        dependent_variable=model_match.group(1).strip(),
                        independent_variables=model_match.group(2).split(),
                    )
                )

        return statements

    def _parse_glm(self, sas_code):
        statements = []

        for block in re.finditer(
            r"proc\s+glm\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        ):
            block_text = block.group()
            data_match = re.search(
                r"proc\s+glm\s+data\s*=\s*([&\w.]+)",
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
                    GLMOperation(
                        dataset=data_match.group(1).strip(),
                        dependent_variable=model_match.group(1).strip(),
                        independent_variables=model_match.group(2).split(),
                    )
                )

        return statements

    def _parse_anova(self, sas_code):
        statements = []

        for block in re.finditer(
            r"proc\s+anova\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        ):
            block_text = block.group()
            data_match = re.search(
                r"proc\s+anova\s+data\s*=\s*([&\w.]+)",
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
                    ANOVAOperation(
                        dataset=data_match.group(1).strip(),
                        dependent_variable=model_match.group(1).strip(),
                        factor_variables=model_match.group(2).split(),
                    )
                )

        return statements
