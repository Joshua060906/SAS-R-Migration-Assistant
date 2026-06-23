import re

from app.models.ast_models import ODSStatement


class ODSParser:

    def parse(self, sas_code):
        statements = []

        ods_matches = re.finditer(
            r"\bods\s+.*?;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for ods_match in ods_matches:
            raw_statement = ods_match.group().strip()

            output_match = re.search(
                r"\bods\s+output\s+(\w+)\s*=\s*([&\w.]+)\s*;",
                raw_statement,
                re.IGNORECASE,
            )

            if output_match:
                source_match = re.search(
                    r"\bproc\s+means\s+data\s*=\s*([&\w.]+)",
                    sas_code[ods_match.end():],
                    re.IGNORECASE | re.DOTALL,
                )
                statements.append(
                    ODSStatement(
                        destination="OUTPUT",
                        action="OUTPUT",
                        file_path=source_match.group(1) if source_match else None,
                        output_name=output_match.group(1),
                        dataset_name=output_match.group(2),
                        raw_statement=raw_statement,
                    )
                )
                continue

            file_match = re.search(
                r"\bods\s+(\w+)\s+file\s*=\s*['\"]([^'\"]+)['\"]\s*;",
                raw_statement,
                re.IGNORECASE,
            )

            if file_match:
                statements.append(
                    ODSStatement(
                        destination=file_match.group(1).upper(),
                        action="OPEN",
                        file_path=file_match.group(2),
                        raw_statement=raw_statement,
                    )
                )
                continue

            close_match = re.search(
                r"\bods\s+(\w+)\s+close\s*;",
                raw_statement,
                re.IGNORECASE,
            )

            if close_match:
                statements.append(
                    ODSStatement(
                        destination=close_match.group(1).upper(),
                        action="CLOSE",
                        raw_statement=raw_statement,
                    )
                )
                continue

            exclude_match = re.search(
                r"\bods\s+exclude\s+all\s*;",
                raw_statement,
                re.IGNORECASE,
            )

            if exclude_match:
                statements.append(
                    ODSStatement(
                        destination="EXCLUDE",
                        action="OPEN",
                        raw_statement=raw_statement,
                    )
                )
                continue

            select_match = re.search(
                r"\bods\s+select\s+all\s*;",
                raw_statement,
                re.IGNORECASE,
            )

            if select_match:
                statements.append(
                    ODSStatement(
                        destination="SELECT",
                        action="CLOSE",
                        raw_statement=raw_statement,
                    )
                )
                continue

            trace_match = re.search(
                r"\bods\s+trace\s+(on|off)\s*;",
                raw_statement,
                re.IGNORECASE,
            )

            if trace_match:
                statements.append(
                    ODSStatement(
                        destination="TRACE",
                        action=trace_match.group(1).upper(),
                        raw_statement=raw_statement,
                    )
                )
                continue

            listing_match = re.search(
                r"\bods\s+listing(?:\s+(close))?\s*;",
                raw_statement,
                re.IGNORECASE,
            )

            if listing_match:
                statements.append(
                    ODSStatement(
                        destination="LISTING",
                        action="CLOSE" if listing_match.group(1) else "OPEN",
                        raw_statement=raw_statement,
                    )
                )
                continue

            unknown_match = re.search(
                r"\bods\s+(\w+)",
                raw_statement,
                re.IGNORECASE,
            )

            statements.append(
                ODSStatement(
                    destination=unknown_match.group(1).upper() if unknown_match else "UNKNOWN",
                    action="TODO",
                    raw_statement=raw_statement,
                )
            )

        return statements
