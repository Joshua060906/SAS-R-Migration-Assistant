import re

from app.models.ast_models import SummaryOperation


class ProcSummaryParser:

    def parse(self, sas_code):
        statements = []

        summary_blocks = re.finditer(
            r"proc\s+summary\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for block in summary_blocks:
            block_text = block.group()

            data_match = re.search(
                r"proc\s+summary\s+data\s*=\s*([&\w.]+)",
                block_text,
                re.IGNORECASE,
            )
            output_match = re.search(
                r"\boutput\s+out\s*=\s*([&\w.]+)(.*?);",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )

            if data_match and output_match:
                statements.append(
                    SummaryOperation(
                        input_dataset=data_match.group(1).strip(),
                        output_dataset=output_match.group(1).strip(),
                        class_columns=self._statement_columns(block_text, "class"),
                        var_columns=self._statement_columns(block_text, "var"),
                        statistics=self._statistics(output_match.group(2)),
                        nway=bool(re.search(r"\bnway\b", block_text, re.IGNORECASE)),
                    )
                )

        return statements

    def _statement_columns(self, block_text, keyword):
        match = re.search(
            rf"\b{keyword}\s+(.*?)\s*;",
            block_text,
            re.IGNORECASE | re.DOTALL,
        )

        if not match:
            return []

        return match.group(1).split()

    def _statistics(self, output_clause):
        stats = re.findall(
            r"\b(mean|sum|min|max|n|std)\s*=",
            output_clause,
            re.IGNORECASE,
        )

        return [stat.lower() for stat in stats] or ["mean"]
