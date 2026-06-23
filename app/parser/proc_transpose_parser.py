import re

from app.models.ast_models import TransposeOperation


class ProcTransposeParser:

    def parse(self, sas_code):
        statements = []

        transpose_blocks = re.finditer(
            r"proc\s+transpose\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for block in transpose_blocks:
            block_text = block.group()

            header_match = re.search(
                r"proc\s+transpose\s+data\s*=\s*([&\w.]+)\s+out\s*=\s*([&\w.]+)",
                block_text,
                re.IGNORECASE,
            )

            if not header_match:
                continue

            by_columns = self._statement_columns(block_text, "by")
            var_columns = self._statement_columns(block_text, "var")
            id_match = re.search(
                r"\bid\s+(\w+)\s*;",
                block_text,
                re.IGNORECASE,
            )
            name_match = re.search(
                r"\bname\s*=\s*(\w+)",
                block_text,
                re.IGNORECASE,
            )
            prefix_match = re.search(
                r"\bprefix\s*=\s*([&\w]+)",
                block_text,
                re.IGNORECASE,
            )

            statements.append(
                TransposeOperation(
                    input_dataset=header_match.group(1).strip(),
                    output_dataset=header_match.group(2).strip(),
                    by_columns=by_columns,
                    id_column=id_match.group(1).strip() if id_match else None,
                    var_columns=var_columns,
                    direction="wide" if id_match else "long",
                    name_column=name_match.group(1).strip() if name_match else "_NAME_",
                    prefix=prefix_match.group(1).strip() if prefix_match else "",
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
