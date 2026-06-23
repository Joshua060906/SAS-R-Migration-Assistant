import re

from app.models.ast_models import (
    FormatDefinition,
    ProcFormatOperation,
)


class ProcFormatParser:

    def parse(self, sas_code):
        statements = []

        format_blocks = re.finditer(
            r"proc\s+format\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for block in format_blocks:
            block_text = block.group()
            formats = []

            value_matches = re.finditer(
                r"\bvalue\s+(\$?\w+)\s+(.*?)(?=\bvalue\s+\$?\w+\s+|run\s*;)",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )

            for value_match in value_matches:
                name = value_match.group(1).strip()
                body = value_match.group(2).strip()
                mappings = re.findall(
                    r"([^\s=;]+(?:\s*-\s*[^\s=;]+)?)\s*=\s*['\"]([^'\"]+)['\"]",
                    body,
                    re.IGNORECASE | re.DOTALL,
                )

                if not mappings:
                    formats.append(
                        FormatDefinition(
                            name=name,
                            type="UNKNOWN",
                            mappings=[],
                            raw_block=value_match.group(0).strip(),
                        )
                    )
                    continue

                formats.append(
                    FormatDefinition(
                        name=name,
                        type="CHARACTER" if name.startswith("$") else "NUMERIC",
                        mappings=[
                            (
                                from_value.strip().strip("'\""),
                                to_value.strip(),
                            )
                            for from_value, to_value in mappings
                        ],
                        raw_block=value_match.group(0).strip(),
                    )
                )

            statements.append(
                ProcFormatOperation(
                    formats=formats,
                    raw_block=block_text,
                )
            )

        return statements
