import re


class RValidationResult:

    def __init__(self, errors=None, warnings=None):
        self.errors = errors or []
        self.warnings = warnings or []

    @property
    def is_valid(self):
        return not self.errors


class RValidator:

    def validate(self, r_code):
        errors = []
        warnings = []

        lines = r_code.splitlines()

        for index, line in enumerate(lines):
            stripped = line.strip()

            if stripped.endswith("%>%"):
                next_line = self._next_code_line(
                    lines,
                    index + 1
                )

                if not next_line:
                    errors.append(
                        f"Line {index + 1}: incomplete pipeline has no following operation."
                    )

                elif re.match(r"^[A-Za-z_][\w.]*\s*<-", next_line):
                    errors.append(
                        f"Line {index + 1}: pipeline is followed by a new assignment."
                    )

        open_parens = r_code.count("(")
        close_parens = r_code.count(")")

        if open_parens != close_parens:
            errors.append(
                "Generated R has unbalanced parentheses."
            )

        if re.search(r"\bfilter\s*\([^)]*(?<![<>=!])=(?!=)", r_code):
            warnings.append(
                "Generated R contains filter() equality with '=' instead of '=='."
            )

        return RValidationResult(
            errors=errors,
            warnings=warnings,
        )

    def _next_code_line(self, lines, start_index):
        for line in lines[start_index:]:
            stripped = line.strip()

            if stripped and not stripped.startswith("#"):
                return stripped

        return None
