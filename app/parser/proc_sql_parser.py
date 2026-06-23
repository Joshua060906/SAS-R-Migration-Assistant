import re

from app.models.ast_models import (
    SQLCaseWhenOperation,
    SQLFilterOperation,
    SQLGroupByOperation,
    SQLJoinOperation
)


class ProcSQLParser:

    def parse(self, sas_code):

        statements = []

        sql_blocks = re.finditer(
            r"proc\s+sql\s*;.*?quit\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL
        )

        for block in sql_blocks:

            block_text = block.group()
            # =====================================
            # JOIN
            # =====================================

            join_match = re.search(
                r"""
                create\s+table\s+(\w+)\s+as

                \s*

                select\s+\*

                \s+

                from\s+([&\w]+)\s+\w+

                \s+

                (left|inner|right)\s+join

                \s+

                ([&\w]+)\s+\w+

                \s+

                on

                \s+

                \w+\.(\w+)

                \s*=\s*

                \w+\.\w+

                \s*;
                """,
                block_text,
                re.IGNORECASE | re.DOTALL | re.VERBOSE
            )

            if join_match:

                statements.append(
                    SQLJoinOperation(
                        output_dataset=join_match.group(1),
                        left_dataset=join_match.group(2),
                        right_dataset=join_match.group(4),
                        join_column=join_match.group(5),
                        join_type=join_match.group(3).lower()
                    )
                )

                continue
            # =====================================
            # CASE WHEN
            # =====================================

            case_match = re.search(
                r"""
                create\s+table\s+(\w+)\s+as
                \s*
                select
                \s+
                (\w+)
                \s*,\s*
                case
                (.*?)
                end\s+as\s+(\w+)
                \s+
                from\s+([&\w]+)
                \s*;
                """,
                block_text,
                re.IGNORECASE | re.DOTALL | re.VERBOSE
            )

            if case_match:
                case_body = case_match.group(3)
                branches = [
                    (
                        condition.strip(),
                        value.strip(),
                    )
                    for condition, value in re.findall(
                        r"\bwhen\s+(.*?)\s+then\s+['\"]?([^'\"\s]+)['\"]?",
                        case_body,
                        re.IGNORECASE | re.DOTALL,
                    )
                ]
                else_match = re.search(
                    r"\belse\s+['\"]?([^'\"\s]+)['\"]?",
                    case_body,
                    re.IGNORECASE | re.DOTALL,
                )
                false_value = else_match.group(1) if else_match else "NA_character_"
                first_branch = branches[0] if branches else ("TRUE", false_value)

                statements.append(
                    SQLCaseWhenOperation(
                        output_dataset=case_match.group(1),
                        source_column=case_match.group(2),
                        case_condition=first_branch[0],
                        true_value=first_branch[1],
                        false_value=false_value,
                        alias=case_match.group(4),
                        input_dataset=case_match.group(5),
                        branches=branches,
                    )
                )

                continue

            # =====================================
            # GROUP BY + SUM
            # =====================================

            group_match = re.search(
                r"""
                create\s+table\s+(\w+)\s+as

                \s*

                select

                \s+

                (\w+)

                \s*,\s*

                sum\((\w+)\)

                \s+as\s+

                (\w+)

                \s+

                from\s+

                (\w+)

                \s+

                group\s+by\s+

                (\w+)

                (?:\s+having\s+(.*?))?

                \s*;
                """,
                block_text,
                re.IGNORECASE | re.DOTALL | re.VERBOSE
            )

            if group_match:

                statements.append(
                    SQLGroupByOperation(
                        output_dataset=group_match.group(1),
                        group_column=group_match.group(2),
                        aggregate_column=group_match.group(3),
                        alias=group_match.group(4),
                        input_dataset=group_match.group(5),
                        having_condition=(
                            group_match.group(7).strip()
                            if group_match.group(7)
                            else None
                        )
                    )
                )

                continue

            # =====================================
            # WHERE FILTER
            # =====================================

            filter_match = re.search(
                r"""
                create\s+table\s+(\w+)\s+as

                \s+

                select\s+\*

                \s+

                from\s+([&\w]+)

                \s+

                where\s+(.*?)

                \s*;
                """,
                block_text,
                re.IGNORECASE | re.DOTALL | re.VERBOSE
            )

            if filter_match:

                statements.append(
                    SQLFilterOperation(
                        output_dataset=filter_match.group(1),
                        input_dataset=filter_match.group(2),
                        condition=filter_match.group(3)
                    )
                )

        return statements
