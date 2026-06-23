import re

from app.models.ast_models import (
    ArrayOperation,
    ArrayTransformOperation,
    ConditionalAssignment,
    DataStep,
    DatasetOptions,
    DropOperation,
    FirstVariableOperation,
    KeepOperation,
    LastVariableOperation,
    RetainOperation,
)


class DataStepParser:

    def parse(self, sas_code):
        statements = []

        data_blocks = re.finditer(
            r"data\s+.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for block in data_blocks:
            block_text = block.group()

            if re.search(r"\bmerge\b", block_text, re.IGNORECASE):
                continue

            data_match = re.search(r"data\s+(\w+)\s*;", block_text, re.IGNORECASE)
            set_match = re.search(
                r"set\s+(\w+)\s*(?:\((.*?)\))?\s*;",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )

            if not (data_match and set_match):
                continue

            operation_matches = []
            dataset_options = self._parse_dataset_options(set_match.group(2) or "")
            by_match = re.search(
                r"\bby\s+(.*?)\s*;",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )
            by_columns = by_match.group(1).split() if by_match else []

            array_match = re.search(
                r"array\s+(\w+)(?:\s*\[\s*\d+\s*\])?\s+(.*?)\s*;",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )

            if array_match:
                operation_matches.append(
                    (
                        array_match.start(),
                        ArrayOperation(
                            array_name=array_match.group(1),
                            columns=array_match.group(2).split(),
                        ),
                    )
                )

            array_loop_match = re.search(
                r"""
                array\s+(\w+)(?:\s*\[\s*\d+\s*\])?\s+(.*?)\s*;
                .*?
                do\s+\w+\s*=\s*\d+\s+to\s+\d+\s*;
                .*?
                \1\s*(?:\[\s*\w+\s*\]|\(\s*\w+\s*\))\s*=
                \s*\1\s*(?:\[\s*\w+\s*\]|\(\s*\w+\s*\))
                \s*([\+\-\*/])\s*(\d+)
                .*?
                end\s*;
                """,
                block_text,
                re.IGNORECASE | re.DOTALL | re.VERBOSE,
            )

            if array_loop_match:
                operation_matches.append(
                    (
                        array_loop_match.start(),
                        ArrayTransformOperation(
                            columns=array_loop_match.group(2).split(),
                            operator=array_loop_match.group(3),
                            value=array_loop_match.group(4),
                        ),
                    )
                )

            retain_match = re.search(
                r"retain\s+(\w+)(?:\s+[-+]?\d+(?:\.\d+)?)?\s*;",
                block_text,
                re.IGNORECASE,
            )
            cumulative_match = re.search(
                r"(\w+)\s*\+\s*([\w.]+)\s*;",
                block_text,
                re.IGNORECASE,
            )

            if (
                cumulative_match
                and (
                    retain_match is None
                    or retain_match.group(1) == cumulative_match.group(1)
                )
            ):
                operation_matches.append(
                    (
                        cumulative_match.start(),
                        RetainOperation(
                            target=cumulative_match.group(1),
                            source=cumulative_match.group(2),
                        ),
                    )
                )

            for first_match in re.finditer(
                r"\bfirst\.(\w+)\b",
                block_text,
                re.IGNORECASE,
            ):
                operation_matches.append(
                    (
                        first_match.start(),
                        FirstVariableOperation(
                            variable_name=first_match.group(1),
                        ),
                    )
                )

            for last_match in re.finditer(
                r"\blast\.(\w+)\b",
                block_text,
                re.IGNORECASE,
            ):
                operation_matches.append(
                    (
                        last_match.start(),
                        LastVariableOperation(
                            variable_name=last_match.group(1),
                        ),
                    )
                )

            if (
                retain_match
                and cumulative_match
                and retain_match.group(1) == cumulative_match.group(1)
            ):
                pass

            if_pattern = re.search(
                r"if\s+(.*?)\s+then\s+(\w+)\s*=\s*'(.*?)'\s*;\s*else\s+\w+\s*=\s*'(.*?)'\s*;",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )

            if if_pattern:
                operation_matches.append(
                    (
                        if_pattern.start(),
                        ConditionalAssignment(
                            column=if_pattern.group(2).strip(),
                            condition=if_pattern.group(1).strip(),
                            true_value=if_pattern.group(3).strip(),
                            false_value=if_pattern.group(4).strip(),
                        ),
                    )
                )

            keep_match = re.search(r"keep\s+(.*?)\s*;", block_text, re.IGNORECASE)
            if keep_match:
                operation_matches.append(
                    (
                        keep_match.start(),
                        KeepOperation(columns=keep_match.group(1).split()),
                    )
                )

            drop_match = re.search(r"drop\s+(.*?)\s*;", block_text, re.IGNORECASE)
            if drop_match:
                operation_matches.append(
                    (
                        drop_match.start(),
                        DropOperation(columns=drop_match.group(1).split()),
                    )
                )

            operations = [
                operation
                for _, operation in sorted(
                    operation_matches,
                    key=lambda item: item[0],
                )
            ]

            statements.append(
                DataStep(
                    output_dataset=data_match.group(1),
                    input_dataset=set_match.group(1),
                    dataset_options=dataset_options,
                    operations=operations,
                    by_columns=by_columns,
                )
            )

        return statements

    def _parse_dataset_options(self, options_text):
        keep_columns = []
        drop_columns = []
        rename_map = {}

        rename_match = re.search(
            r"\brename\s*=\s*\((.*?)\)",
            options_text,
            re.IGNORECASE | re.DOTALL,
        )

        if rename_match:
            for pair in rename_match.group(1).split():
                if "=" not in pair:
                    continue

                old_name, new_name = pair.split("=", 1)
                rename_map[old_name.strip()] = new_name.strip()

        option_text_without_rename = re.sub(
            r"\brename\s*=\s*\(.*?\)",
            "",
            options_text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        keep_match = re.search(
            r"\bkeep\s*=\s*(.*?)(?=\b(?:drop|rename)\s*=|$)",
            option_text_without_rename,
            re.IGNORECASE | re.DOTALL,
        )

        if keep_match:
            keep_columns = keep_match.group(1).split()

        drop_match = re.search(
            r"\bdrop\s*=\s*(.*?)(?=\b(?:keep|rename)\s*=|$)",
            option_text_without_rename,
            re.IGNORECASE | re.DOTALL,
        )

        if drop_match:
            drop_columns = drop_match.group(1).split()

        return DatasetOptions(
            keep_columns=keep_columns,
            drop_columns=drop_columns,
            rename_map=rename_map,
        )
