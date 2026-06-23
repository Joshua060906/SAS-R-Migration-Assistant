import re

from app.models.ast_models import (
    MacroCallOperation
)


class MacroCallParser:

    def parse(self, sas_code):

        statements = []

        matches = re.finditer(
            r"%(\w+)\((.*?)\)\s*;",
            sas_code,
            re.IGNORECASE
        )

        for match in matches:

            args = []

            if match.group(2).strip():

                args = [
                    a.strip()
                    for a in match.group(2).split(",")
                ]

            statements.append(
                MacroCallOperation(
                    macro_name=match.group(1),
                    arguments=args
                )
            )

        return statements