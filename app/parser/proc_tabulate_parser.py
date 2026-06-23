import re

from app.models.ast_models import TabulateOperation


class ProcTabulateParser:

    def parse(self, sas_code):
        statements = []

        tabulate_blocks = re.finditer(
            r"proc\s+tabulate\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for block in tabulate_blocks:
            block_text = block.group()

            data_match = re.search(
                r"proc\s+tabulate\s+data\s*=\s*([&\w.]+)",
                block_text,
                re.IGNORECASE,
            )

            if data_match:
                statements.append(
                    TabulateOperation(
                        dataset=data_match.group(1).strip(),
                        class_columns=self._statement_columns(block_text, "class"),
                        var_columns=self._statement_columns(block_text, "var"),
                        statistics=self._statistics(block_text),
                        include_all=bool(re.search(r"\ball\b", block_text, re.IGNORECASE)),
                        has_pctn=bool(re.search(r"\bpctn\b", block_text, re.IGNORECASE)),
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

    def _statistics(self, block_text):
        stats = re.findall(
            r"\b(mean|sum|min|max|n|pctn)\b",
            block_text,
            re.IGNORECASE,
        )

        return sorted({stat.lower() for stat in stats}) or ["n"]
