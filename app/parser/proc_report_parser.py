import re

from app.models.ast_models import (
    ProcReportOperation,
    ReportBreak,
    ReportColumn,
)


class ProcReportParser:

    def parse(self, sas_code):
        statements = []

        report_blocks = re.finditer(
            r"proc\s+report\b.*?run\s*;",
            sas_code,
            re.IGNORECASE | re.DOTALL,
        )

        for block in report_blocks:
            block_text = block.group()
            data_match = re.search(
                r"proc\s+report\b.*?\bdata\s*=\s*([&\w.]+)(?:\s*\(\s*where\s*=\s*\((.*?)\)\s*\))?",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )

            if not data_match:
                continue

            columns_match = re.search(
                r"\bcolumns\s+(.*?)\s*;",
                block_text,
                re.IGNORECASE | re.DOTALL,
            )
            option_text = data_match.group(0)
            statements.append(
                ProcReportOperation(
                    dataset=data_match.group(1).strip(),
                    columns=columns_match.group(1).split() if columns_match else [],
                    definitions=self._definitions(block_text),
                    breaks=self._breaks(block_text),
                    where=data_match.group(2).strip() if data_match.group(2) else None,
                    headline=bool(re.search(r"\bheadline\b", option_text, re.IGNORECASE)),
                    headskip=bool(re.search(r"\bheadskip\b", option_text, re.IGNORECASE)),
                    raw_block=block_text,
                )
            )

        return statements

    def _definitions(self, block_text):
        definitions = []

        define_matches = re.finditer(
            r"\bdefine\s+(\w+)\s*/\s*(.*?)\s*;",
            block_text,
            re.IGNORECASE | re.DOTALL,
        )

        for define_match in define_matches:
            name = define_match.group(1).strip()
            options = define_match.group(2).strip()
            tokens = options.split()
            usage = tokens[0].upper() if tokens else "DISPLAY"
            statistic = "SUM"

            if usage == "ANALYSIS" and len(tokens) > 1:
                statistic_token = tokens[1].upper()

                if statistic_token in {"SUM", "MEAN", "N", "MIN", "MAX", "STD"}:
                    statistic = statistic_token

            label_match = re.search(
                r"['\"]([^'\"]+)['\"]",
                options,
                re.IGNORECASE | re.DOTALL,
            )
            format_match = re.search(
                r"\bformat\s*=\s*([^\s]+)",
                options,
                re.IGNORECASE,
            )
            width_match = re.search(
                r"\bwidth\s*=\s*(\d+)",
                options,
                re.IGNORECASE,
            )

            definitions.append(
                ReportColumn(
                    name=name,
                    usage=usage,
                    statistic=statistic,
                    label=label_match.group(1) if label_match else None,
                    format=format_match.group(1) if format_match else None,
                    width=int(width_match.group(1)) if width_match else None,
                )
            )

        return definitions

    def _breaks(self, block_text):
        breaks = []

        rbreak_matches = re.finditer(
            r"\brbreak\s+(before|after)\s*/\s*(.*?)\s*;",
            block_text,
            re.IGNORECASE | re.DOTALL,
        )

        for rbreak_match in rbreak_matches:
            options = rbreak_match.group(2)
            breaks.append(
                ReportBreak(
                    position=rbreak_match.group(1).upper(),
                    variable=None,
                    summarize=bool(re.search(r"\bsummarize\b", options, re.IGNORECASE)),
                    skip=bool(re.search(r"\bskip\b", options, re.IGNORECASE)),
                    dol=bool(re.search(r"\bdol\b", options, re.IGNORECASE)),
                )
            )

        break_matches = re.finditer(
            r"\bbreak\s+(before|after)\s+(\w+)\s*/\s*(.*?)\s*;",
            block_text,
            re.IGNORECASE | re.DOTALL,
        )

        for break_match in break_matches:
            options = break_match.group(3)
            breaks.append(
                ReportBreak(
                    position=break_match.group(1).upper(),
                    variable=break_match.group(2),
                    summarize=bool(re.search(r"\bsummarize\b", options, re.IGNORECASE)),
                    skip=bool(re.search(r"\bskip\b", options, re.IGNORECASE)),
                    dol=bool(re.search(r"\bdol\b", options, re.IGNORECASE)),
                )
            )

        return breaks
