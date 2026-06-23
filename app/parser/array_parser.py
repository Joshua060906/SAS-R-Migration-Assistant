import re

from app.models.ast_models import (
    ArrayOperation
)


class ArrayParser:

    def parse(self, sas_code):

        statements = []

        matches = re.finditer(
            r"array\s+(\w+)(?:\s*\[\s*\d+\s*\])?\s+(.*?)\s*;",
            sas_code,
            re.IGNORECASE
        )

        for match in matches:

            statements.append(

                ArrayOperation(
                    array_name=match.group(1),
                    columns=match.group(2).split()
                )

            )

        return statements
