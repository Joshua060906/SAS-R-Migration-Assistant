import re

from app.models.ast_models import (
    ANOVAOperation,
    AdvancedMacroLogicOperation,
    ExportOperation,
    MacroCallOperation,
    ODSStatement,
    ProcReportOperation,
    SASProgram,
    DataStep,
    ConditionalAssignment,
    KeepOperation,
    DropOperation,
    RetainOperation,
    SortOperation,
    FreqOperation,
    ProcFormatOperation,
    GLMOperation,
    ImportOperation,
    LogisticOperation,
    MeansOperation,
    MergeOperation,
    RegressionOperation,
    SummaryOperation,
    SQLCaseWhenOperation,
    SQLFilterOperation,
    SQLGroupByOperation,
    SQLJoinOperation,
    TabulateOperation,
    TransposeOperation,
    ArrayOperation,
    ArrayTransformOperation,
    MacroOperation,
    ReportBreak,
    ReportColumn,
    UnsupportedOperation
)
from app.generator.visitors.r_generator_visitor import RGeneratorVisitor


class RGenerator(RGeneratorVisitor):

    def __init__(self):
        self.macro_operations = {}
        self.global_macro_vars = {}
        self.local_macro_vars  = {}

    def _resolve_macro_var(self, name):
        name_lower = name.lower()
        # Local scope takes priority over global
        if name_lower in self.local_macro_vars:
            return self.local_macro_vars[name_lower]
        if name_lower in self.global_macro_vars:
            return self.global_macro_vars[name_lower]
        return None

    def _register_macro_vars(self, sas_code):
        # Register %GLOBAL vars
        for name, value in re.findall(
            r'%let\s+(\w+)\s*=\s*([^;]+);',
            sas_code,
            re.IGNORECASE
        ):
            self.global_macro_vars[name.lower()] = value.strip()

    def visit_MergeOperation(self, node):
        by_cols = ", ".join(
            f'"{c}"'
            for c in node.by_columns
        )

        return f"""
{node.output_dataset} <- {node.left_dataset} |>
  left_join(
    {node.right_dataset},
    by = c({by_cols})
  )
""".strip()

    def visit_SortOperation(self, node):
        cols = ", ".join(node.columns)
        dataset = node.dataset

        if dataset.startswith("&"):
            dataset = dataset[1:]

        distinct_step = ""

        if getattr(node, "nodupkey", False):
            distinct_step = " |>\n          distinct()"

        return f"""
        {dataset} <- {dataset} |>
          arrange({cols}){distinct_step}
        """.strip()

    def visit_FreqOperation(self, node):
        cols = ", ".join(node.columns)

        return f"""
freq_{node.dataset} <- {node.dataset} |>
  count({cols})
""".strip()

    def visit_ImportOperation(self, node):
        dbms = node.dbms.upper()
        output_dataset = self._normalize_dataset(node.output_dataset)
        header = "TRUE" if node.getnames else "FALSE"
        skip = max(node.datarow - 1, 0)

        if dbms == "CSV":
            return f"""
{output_dataset} <- read.csv(
  '{node.file_path}',
  header = {header},
  skip = {skip}
)
""".strip()

        if dbms in {"EXCEL", "XLS", "XLSX"}:
            sheet = node.sheet or "1"
            return f"""
# install.packages('readxl') if not installed
library(readxl)
{output_dataset} <- read_excel(
  '{node.file_path}',
  sheet = '{sheet}',
  col_names = {header}
)
""".strip()

        if dbms in {"DLM", "TAB"}:
            return f"""
{output_dataset} <- read.delim(
  '{node.file_path}',
  header = {header},
  sep = '\\t'
)
""".strip()

        return f"""
# TODO: PROC IMPORT DBMS={node.dbms} - manual conversion required
# Consider using RODBC or odbc package
""".strip()

    def visit_ExportOperation(self, node):
        dbms = node.dbms.upper()
        input_dataset = self._normalize_dataset(node.input_dataset)

        if dbms == "CSV":
            return f"""
write.csv(
  {input_dataset},
  file = '{node.file_path}',
  row.names = FALSE
)
""".strip()

        if dbms in {"EXCEL", "XLSX"}:
            return f"""
# install.packages('writexl') if not installed
library(writexl)
write_xlsx(
  {input_dataset},
  path = '{node.file_path}'
)
""".strip()

        if dbms in {"DLM", "TAB"}:
            return f"""
write.table(
  {input_dataset},
  file = '{node.file_path}',
  sep = '\\t',
  row.names = FALSE
)
""".strip()

        return f"""
# TODO: PROC EXPORT DBMS={node.dbms} - manual conversion required
""".strip()

    def visit_RegressionOperation(self, node):
        return f"""
{node.dataset}_lm <- lm(
  {self._model_formula(node.dependent_variable, node.independent_variables)},
  data = {self._normalize_dataset(node.dataset)}
)
""".strip()

    def visit_TransposeOperation(self, node):
        dataset = self._normalize_dataset(node.input_dataset)

        if node.direction == "wide" and node.id_column and node.var_columns:
            by_cols = self._cols(node.by_columns)
            names_from = node.id_column
            values_from = self._cols(node.var_columns)
            id_cols = f"    id_cols = {by_cols},\n" if by_cols else ""
            prefix_line = (
                f"    names_prefix = '{node.prefix}'\n"
                if node.prefix
                else "    names_prefix = ''\n"
            )

            return f"""
{node.output_dataset} <- {dataset} |>
  pivot_wider(
{id_cols}    names_from = {names_from},
    values_from = c({values_from}),
{prefix_line.rstrip()}
  )
""".strip()

        var_cols = self._cols(node.var_columns) if node.var_columns else "everything()"

        return f"""
{node.output_dataset} <- {dataset} |>
  pivot_longer(
    cols = c({var_cols}),
    names_to = "{node.name_column}",
    values_to = "COL1"
  )
""".strip()

    def visit_MeansOperation(self, node):
        dataset = node.dataset
        if dataset.startswith("&"):
            dataset = dataset[1:]

        class_vars = getattr(node, "class_columns", [])
        output_stats = getattr(node, "output_stats", {})
        output_name = getattr(node, "output_dataset", None) or f"{dataset}_summary"

        summaries = []

        for col in node.columns:
            if output_stats:
                for stat, alias in output_stats.items():
                    stat_fn = {
                        "MEAN": f"mean({col}, na.rm = TRUE)",
                        "STD":  f"sd({col}, na.rm = TRUE)",
                        "MIN":  f"min({col}, na.rm = TRUE)",
                        "MAX":  f"max({col}, na.rm = TRUE)",
                        "N":    "n()",
                        "SUM":  f"sum({col}, na.rm = TRUE)",
                        "VAR":  f"var({col}, na.rm = TRUE)",
                        "MEDIAN": f"median({col}, na.rm = TRUE)",
                    }.get(stat.upper(), f"mean({col}, na.rm = TRUE)")
                    out_col = alias or f"{stat.lower()}_{col}"
                    summaries.append(f"{out_col} = {stat_fn}")
            else:
                summaries.extend([
                    f"mean_{col} = mean({col}, na.rm = TRUE)",
                    f"std_{col} = sd({col}, na.rm = TRUE)",
                    f"min_{col} = min({col}, na.rm = TRUE)",
                    f"max_{col} = max({col}, na.rm = TRUE)",
                    f"n_{col} = n()",
                ])

        summary_text = ",\n    ".join(summaries)
        group_step = ""

        if class_vars:
            group_cols = ", ".join(class_vars)
            group_step = f"  group_by({group_cols}) |>\n"

        return f"""
{output_name} <- {dataset} |>
{group_step}  summarise(
    {summary_text},
    .groups = "drop"
  )
""".strip()

    def visit_SummaryOperation(self, node):
        summaries = self._summary_expressions(
            node.var_columns,
            node.statistics
        )
        grouped = ""
        nway_comment = ""

        if node.class_columns:
            grouped = f"  group_by({self._cols(node.class_columns)}) |>\n"

        if node.nway:
            nway_comment = "# NWAY: all class variable combinations included\n"

        return f"""
{nway_comment}{node.output_dataset} <- {self._normalize_dataset(node.input_dataset)} |>
{grouped}  summarise(
    {summaries},
    .groups = "drop"
  )
""".strip()

    def visit_TabulateOperation(self, node):
        summaries = self._summary_expressions(
            node.var_columns,
            node.statistics
        )
        group_text = ""
        dataset = self._normalize_dataset(node.dataset)

        if node.class_columns:
            group_text = f"  group_by({self._cols(node.class_columns)}) |>\n"

        result = f"""
# PROC TABULATE: {self._cols(node.class_columns)} x {self._cols(node.var_columns)}
tabulate_result <- {dataset} |>
{group_text}  summarise(
    {summaries},
    .groups = "drop"
  )
print(tabulate_result)
""".strip()

        if node.include_all and node.var_columns:
            all_mutations = ", ".join(
                f"{column} = 'ALL'"
                for column in node.class_columns
            )
            result += f"""

tabulate_all <- {dataset} |>
  summarise(
    {summaries}
  ) |>
  mutate({all_mutations})
tabulate_result <- bind_rows(tabulate_result, tabulate_all)
"""

        if node.has_pctn:
            result += "\n# TODO: PCTN requires manual calculation relative to denominator group"

        return result.strip()

    def visit_ProcFormatOperation(self, node):
        return self.generate_proc_format(node)

    def visit_ProcReportOperation(self, node):
        return self.generate_proc_report(node)

    def visit_ODSStatement(self, node):
        return self.generate_ods(node)

    def visit_SQLJoinOperation(self, node):
        left_dataset = node.left_dataset

        if left_dataset.startswith("&"):
            left_dataset = left_dataset[1:]

        join_function = {
            "inner": "inner_join",
            "right": "right_join",
        }.get(node.join_type, "left_join")

        return f"""
{node.output_dataset} <- {left_dataset} |>
  {join_function}(
    {node.right_dataset},
    by = "{node.join_column}"
  )
""".strip()

    def visit_SQLGroupByOperation(self, node):
        having_filter = ""

        if node.having_condition:
            having_filter = (
                " |>\n"
                f"  filter({self._normalize_filter_condition(node.having_condition)})"
            )

        return f"""
{node.output_dataset} <- {node.input_dataset} |>
  group_by({node.group_column}) |>
  summarise(
    {node.alias} = sum({node.aggregate_column}, na.rm = TRUE),
    .groups = "drop"
  ){having_filter}
""".strip()

    def visit_SQLFilterOperation(self, node):
        dataset = node.input_dataset

        if dataset.startswith("&"):
            dataset = dataset[1:]

        return f"""
{node.output_dataset} <- {dataset} |>
    filter({self._normalize_filter_condition(node.condition)})
""".strip()

    def visit_SQLCaseWhenOperation(self, node):
        branches = node.branches or [
            (
                node.case_condition,
                node.true_value,
            )
        ]

        if len(branches) == 1:
            return f"""
{node.output_dataset} <- {self._normalize_dataset(node.input_dataset)} |>
  transmute(
    {node.source_column},
    {node.alias} = if_else(
      {self._normalize_filter_condition(branches[0][0])},
      "{branches[0][1]}",
      "{node.false_value}"
    )
  )
""".strip()

        branch_lines = [
            f'      {self._normalize_filter_condition(condition)} ~ "{value}"'
            for condition, value in branches
        ]
        branch_lines.append(
            f'      TRUE ~ "{node.false_value}"'
            if node.false_value != "NA_character_"
            else "      TRUE ~ NA_character_"
        )
        branch_text = ",\n".join(branch_lines)

        return f"""
{node.output_dataset} <- {self._normalize_dataset(node.input_dataset)} |>
  transmute(
    {node.source_column},
    {node.alias} = case_when(
{branch_text}
    )
  )
""".strip()

    def visit_MacroCallOperation(self, node):
        return self.generate_macro_call(node)

    def visit_LogisticOperation(self, node):
        return f"""
{node.dataset}_logistic <- glm(
  {self._model_formula(node.dependent_variable, node.independent_variables)},
  data = {self._normalize_dataset(node.dataset)},
  # family = binomial() expanded with explicit logit link
  family = binomial(link = "logit")
)

{node.dataset}_logistic_output <- {self._normalize_dataset(node.dataset)} |>
  mutate(
    prob_{node.dependent_variable} = predict(
      {node.dataset}_logistic,
      type = "response"
    )
  )

summary({node.dataset}_logistic)
""".strip()

    def visit_GLMOperation(self, node):
        return f"""
{node.dataset}_glm <- lm(
  {self._model_formula(node.dependent_variable, node.independent_variables)},
  data = {self._normalize_dataset(node.dataset)}
)
""".strip()

    def visit_ANOVAOperation(self, node):
        return f"""
{node.dataset}_anova <- aov(
  {self._model_formula(node.dependent_variable, node.factor_variables)},
  data = {self._normalize_dataset(node.dataset)}
)

summary({node.dataset}_anova)

# Post-hoc Tukey HSD test
{node.dataset}_tukey <- TukeyHSD({node.dataset}_anova)
print({node.dataset}_tukey)
""".strip()

    def visit_UnsupportedOperation(self, node):
        return f"""
# WARNING:
# Unsupported Feature Detected:
# {node.feature_name}
# Manual Conversion Required
""".strip()

    def visit_ArrayOperation(self, node):
        cols = ", ".join(
            f'"{c}"'
            for c in node.columns
        )

        return f"""
# SAS ARRAY DETECTED

array_name <- "{node.array_name}"

array_columns <- c(
    {cols}
)
""".strip()

    def visit_MacroOperation(self, node):
        params = ", ".join(
            node.parameters
        )

        if node.inner_operations:
            body_text = self._return_expression(
                self._generate_expression(
                    node.inner_operations[-1]
                )
            )

        else:
            body_text = "return(NULL)"

        return f"""
{node.name} <- function(
    {params}
) {{

{body_text}

}}
""".strip()

    def visit_AdvancedMacroLogicOperation(self, node):
        return f"""
# Advanced macro logic detected in {node.macro_name}: {node.logic_type}
# Manual review recommended for macro control flow.
""".strip()

    def visit_DataStep(self, node):
        steps = self._dataset_option_steps(node.dataset_options)

        for op in node.operations:

            if isinstance(op, ConditionalAssignment):

                steps.append(
                    "\n".join(
                        [
                            "mutate(",
                            f"  {op.column} = if_else(",
                            f"    {op.condition},",
                            f'    "{op.true_value}",',
                            f'    "{op.false_value}"',
                            "  )",
                            ")",
                        ]
                    )
                )

            elif isinstance(op, RetainOperation):

                steps.append(
                    "\n".join(
                        [
                            "mutate(",
                            f"  {op.target} = cumsum({op.source})",
                            ")",
                        ]
                    )
                )
            elif isinstance(op, ArrayTransformOperation):

                cols = ", ".join(op.columns)

                steps.append(
                    "\n".join(
                        [
                            "# ARRAY with DO loop - vectorized in R",
                            "mutate(",
                            "  across(",
                            f"    c({cols}),",
                            f"    ~ .x {op.operator} {op.value}",
                            "  )",
                            ")",
                        ]
                    )
                )
            elif isinstance(op, ArrayOperation):
                continue

            elif isinstance(op, KeepOperation):

                cols = ", ".join(op.columns)

                steps.append(
                    f"select({cols})"
                )

            elif isinstance(op, DropOperation):

                cols = ", ".join(
                    f"-{c}" for c in op.columns
                )

                steps.append(
                    f"select({cols})"
                )

        if not steps:
            return f"{node.output_dataset} <- {node.input_dataset}"

        output = [
            f"{node.output_dataset} <- {node.input_dataset} |>"
        ]

        for index, step in enumerate(steps):
            indented_step = "\n".join(
                f"  {line}"
                for line in step.splitlines()
            )

            if index < len(steps) - 1:
                indented_step = f"{indented_step} |>"

            output.append(indented_step)

        return "\n".join(output)

    def generate(self, node):

        if isinstance(node, SASProgram):
            self.macro_operations = {
                statement.name.lower(): statement
                for statement in node.statements
                if isinstance(statement, MacroOperation)
            }

            r_code = "\n\n".join(
                self.generate(statement)
                for statement in node.statements
            )
            r_code = self._post_process_r_code(r_code)

            libraries = []

            if self._uses_dplyr(r_code):
                libraries.append("library(dplyr)")

            if self._uses_tidyr(r_code):
                libraries.append("library(tidyr)")

            # Remove duplicate library() calls from generated code body
            r_code = re.sub(
                r'library\(readxl\)\n?',
                '',
                r_code
            )
            r_code = re.sub(
                r'library\(writexl\)\n?',
                '',
                r_code
            )

            # Add readxl if needed
            if 'read_excel(' in r_code:
                libraries.append("library(readxl)")

            # Add writexl if needed
            if 'write_xlsx(' in r_code:
                libraries.append("library(writexl)")

            if libraries:
                return f"{chr(10).join(libraries)}\n\n{r_code}"

            return r_code

        return self.visit(node)

    def _dataset_option_steps(self, dataset_options):
        steps = []

        if dataset_options.keep_columns:
            steps.append(
                f"select({', '.join(dataset_options.keep_columns)})"
            )

        if dataset_options.drop_columns:
            drop_cols = ", ".join(
                f"-{column}"
                for column in dataset_options.drop_columns
            )
            steps.append(f"select({drop_cols})")

        if dataset_options.rename_map:
            rename_lines = [
                f"  {new_name} = {old_name}"
                for old_name, new_name in dataset_options.rename_map.items()
            ]
            steps.append(
                "\n".join(
                    [
                        "rename(",
                        ",\n".join(rename_lines),
                        ")",
                    ]
                )
            )

        return steps

    def _generate_expression(self, node):
        r_code = self.generate(node)
        lines = r_code.splitlines()

        if lines:
            assignment_match = re.match(
                r"^\s*[A-Za-z_][\w.]*\s*<-\s*(.*)$",
                lines[0]
            )

            if assignment_match:
                lines[0] = assignment_match.group(1)

        return "\n".join(lines).strip()

    def _return_expression(self, expression):
        indented_expression = "\n".join(
            f"  {line}"
            for line in expression.splitlines()
        )

        return "\n".join(
            [
                "return(",
                indented_expression,
                ")",
            ]
        )

    def _normalize_filter_condition(self, condition):
        return re.sub(
            r"(?<![<>=!])=(?!=)",
            "==",
            condition.strip(),
            flags=re.IGNORECASE
        )

    def _normalize_dataset(self, dataset):
        return dataset.lstrip("&")

    def _cols(self, columns):
        return ", ".join(columns)

    def _model_formula(self, dependent_variable, independent_variables):
        return f"{dependent_variable} ~ {' + '.join(independent_variables)}"

    def _summary_expressions(self, columns, statistics):
        expressions = []
        target_columns = columns or ["across(where(is.numeric))"]

        for col in target_columns:
            for stat in statistics:
                if col == "across(where(is.numeric))":
                    expressions.append(
                        "across(where(is.numeric), "
                        f"{stat}, "
                        f'.names = "{stat}_{{.col}}")'
                    )
                elif stat == "n":
                    expressions.append(f"n_{col} = n()")
                else:
                    expressions.append(
                        f"{stat}_{col} = {stat}({col}, na.rm = TRUE)"
                    )

        return ",\n    ".join(expressions)

    def _post_process_r_code(self, r_code):
        r_code = self.add_na_rm(r_code)
        r_code = self._replace_unresolved_macro_vars(r_code)
        r_code = self._convert_sas_date_literals(r_code)
        r_code = self._fix_indentation(r_code)
        return r_code

    def _convert_sas_date_literals(self, r_code):
        # Convert SAS date literals: '01JAN2020'd → as.Date('2020-01-01')
        months = {
            'JAN': '01', 'FEB': '02', 'MAR': '03', 'APR': '04',
            'MAY': '05', 'JUN': '06', 'JUL': '07', 'AUG': '08',
            'SEP': '09', 'OCT': '10', 'NOV': '11', 'DEC': '12'
        }

        def convert_date(match):
            day = match.group(1).zfill(2)
            month = months.get(match.group(2).upper(), '01')
            year = match.group(3)
            return f"as.Date('{year}-{month}-{day}')"

        return re.sub(
            r"'(\d{1,2})([A-Z]{3})(\d{4})'d",
            convert_date,
            r_code,
            flags=re.IGNORECASE
        )

    def _fix_indentation(self, r_code):
        lines = r_code.splitlines()
        fixed = []
        for line in lines:
            stripped = line.lstrip()
            leading = len(line) - len(stripped)
            spaces = (leading // 4) * 2 + (leading % 4)
            stripped_tabs = stripped.replace('\t', '  ')
            fixed.append(' ' * spaces + stripped_tabs)
        return '\n'.join(fixed)

    def add_na_rm(self, r_code):
        pattern = r"\b(sum|mean|min|max|sd|var|median)\((\w+)\)"
        return re.sub(
            pattern,
            lambda match: f"{match.group(1).lower()}({match.group(2)}, na.rm = TRUE)",
            r_code,
            flags=re.IGNORECASE
        )

    def _replace_unresolved_macro_vars(self, r_code):
        def replacer(match):
            var_name = match.group(1)
            resolved = self._resolve_macro_var(var_name)
            if resolved:
                return resolved
            return f"{var_name}  # unresolved macro variable"

        return re.sub(
            r"&(\w+)\.?",
            replacer,
            r_code,
            flags=re.IGNORECASE
        )

    def generate_proc_report(self, node):
        result_name = f"report_{self._normalize_dataset(node.dataset)}"
        source_dataset = self._normalize_dataset(node.dataset)
        lines = []
        manual_comments = self._proc_report_manual_comments(node)
        group_columns = self._report_columns(node, "GROUP")
        display_columns = self._report_columns(node, "DISPLAY")
        analysis_columns = self._report_columns(node, "ANALYSIS")
        computed_columns = self._report_columns(node, "COMPUTED")
        across_columns = self._report_columns(node, "ACROSS")

        lines.extend(manual_comments)
        lines.extend(self._report_format_comments(node))

        if node.where:
            lines.append(f"{result_name} <- {source_dataset} |>")
            lines.append(f"  filter({self._normalize_filter_condition(node.where)}) |>")
            source_expr = ""
        else:
            source_expr = f"{result_name} <- {source_dataset} |>"

        if analysis_columns and (group_columns or across_columns):
            report_group_columns = group_columns + display_columns + across_columns
            summary_text = ",\n    ".join(
                self._report_summary_expression(column)
                for column in analysis_columns
            )

            if source_expr:
                lines.append(source_expr)

            lines.append(f"  group_by({self._cols([column.name for column in report_group_columns])}) |>")
            lines.append("  summarise(")
            lines.append(f"    {summary_text},")
            lines.append('    .groups = "drop"')
            lines.append("  )")

        elif display_columns or node.columns:
            select_columns = node.columns or [column.name for column in display_columns]

            if source_expr:
                lines.append(source_expr)

            lines.append(f"  select({self._cols(select_columns)})")

        else:
            lines.append(f"{result_name} <- {source_dataset}")

        for column in computed_columns:
            lines.append("")
            lines.append(f"# TODO: COMPUTED column {column.name} requires manual conversion")
            lines.append(f"{result_name} <- {result_name} |>")
            lines.append("  mutate(")
            lines.append(f"    {column.name} = NA  # TODO: implement computed expression - manual review required")
            lines.append("  )")

        if across_columns:
            value_column = analysis_columns[0].name if analysis_columns else "# TODO: specify value column"
            lines.append("")
            lines.append("# TODO: verify ACROSS pivot value column and fill behavior")
            lines.append(f"{result_name} <- {result_name} |>")
            lines.append("  pivot_wider(")
            lines.append(f"    names_from = {across_columns[0].name},")
            lines.append(f"    values_from = {value_column},")
            lines.append("    values_fill = 0")
            lines.append("  )")

        for report_break in node.breaks:
            if report_break.summarize and report_break.variable is None:
                lines.extend(
                    self._report_total_rows(
                        result_name,
                        group_columns + display_columns,
                        analysis_columns,
                    )
                )

            elif report_break.summarize and report_break.variable:
                lines.extend(
                    self._report_subtotal_rows(
                        result_name,
                        report_break,
                        group_columns + display_columns,
                        analysis_columns,
                    )
                )

        return "\n".join(lines).strip()

    def generate_proc_format(self, node):
        output = []

        for format_definition in node.formats:
            clean_name = format_definition.name.lstrip("$")

            if not format_definition.mappings:
                output.extend(
                    [
                        f"# TODO: PROC FORMAT value '{format_definition.name}' requires manual conversion",
                        f"# SAS original: {self._sanitize_comment(format_definition.raw_block)}",
                    ]
                )
                continue

            if format_definition.type == "CHARACTER":
                output.append(f"# PROC FORMAT: {format_definition.name}")
                output.append(f"{clean_name} <- c(")
                mapping_lines = [
                    f"  '{from_value}' = '{to_value}'"
                    for from_value, to_value in format_definition.mappings
                ]
                output.append(",\n".join(mapping_lines))
                output.append(")")
                output.append(f"# Usage: mutate({clean_name}_label = {clean_name}[{clean_name}])")
                output.append("")
                continue

            range_lines = []

            for from_value, to_value in format_definition.mappings:
                condition = self._format_range_condition(from_value)

                if condition is None:
                    output.extend(
                        [
                            f"# TODO: PROC FORMAT value '{format_definition.name}' requires manual conversion",
                            f"# SAS original: {self._sanitize_comment(format_definition.raw_block)}",
                        ]
                    )
                    range_lines = []
                    break

                range_lines.append(f"    {condition} ~ '{to_value}'")

            if not range_lines:
                continue

            output.append(f"# PROC FORMAT: {format_definition.name}")
            output.append(f"{clean_name} <- function(x) {{")
            output.append("  dplyr::case_when(")
            output.append(",\n".join(range_lines) + ",")
            output.append("    TRUE ~ NA_character_")
            output.append("  )")
            output.append("}")
            output.append(f"# Usage: mutate({clean_name}_label = {clean_name}({clean_name}))")
            output.append("")

        return "\n".join(output).strip()

    def generate_ods(self, node):
        destination = node.destination.upper()
        action = node.action.upper()

        if destination == "HTML" and action == "OPEN":
            return "\n".join(
                [
                    "# ODS HTML output -> use rmarkdown or save as HTML",
                    f"# Destination: {node.file_path}",
                    f"sink('{node.file_path}')",
                    "# TODO: For formatted HTML output, consider using rmarkdown::render()",
                ]
            )

        if destination == "HTML" and action == "CLOSE":
            return "\n".join(
                [
                    "# ODS HTML CLOSE -> stop redirecting output",
                    "sink()",
                ]
            )

        if destination == "OUTPUT" and action == "OUTPUT":
            if node.file_path:
                return "\n".join(
                    [
                        f"# ODS OUTPUT {node.output_name}={node.dataset_name} -> capture summarise() result as variable",
                        f"{node.dataset_name} <- {self._normalize_dataset(node.file_path)} |>",
                        "  summarise(across(where(is.numeric), list(mean = mean, n = ~ n())))",
                    ]
                )

            return "\n".join(
                [
                    f"# ODS OUTPUT {node.output_name}={node.dataset_name} -> capture summarise() result as variable",
                    f"{node.dataset_name} <- NULL",
                    "# TODO: Assign this object from the converted procedure output.",
                ]
            )

        if destination == "PDF" and action == "OPEN":
            return "\n".join(
                [
                    "# ODS PDF -> use pdf() device or rmarkdown",
                    f"pdf('{node.file_path}')",
                    "# TODO: For tables in PDF, use knitr::kable() + kableExtra",
                ]
            )

        if destination in {"RTF", "EXCEL"} and action == "OPEN":
            return "\n".join(
                [
                    f"# ODS {destination} output -> use rmarkdown or an export package",
                    f"# Destination: {node.file_path}",
                    f"# TODO: Convert {destination} output workflow manually.",
                ]
            )

        if destination in {"PDF", "RTF", "EXCEL"} and action == "CLOSE":
            return "\n".join(
                [
                    f"# ODS {destination} CLOSE",
                    "dev.off()",
                ]
            )

        if destination == "EXCLUDE" and action == "OPEN":
            return "\n".join(
                [
                    "# ODS EXCLUDE ALL -> suppress output",
                    "invisible({",
                    "  # converted R code suppressed by ODS EXCLUDE ALL",
                    "})",
                ]
            )

        if destination == "SELECT" and action == "CLOSE":
            return "# ODS SELECT ALL -> output suppression disabled"

        if destination == "TRACE":
            return "# ODS TRACE ON -> no direct equivalent; use verbose=TRUE in relevant functions"

        if destination == "LISTING":
            return "# ODS LISTING -> default R console output already active"

        return "\n".join(
            [
                f"# TODO: ODS {node.raw_statement} has no direct R equivalent",
                "# See: https://rmarkdown.rstudio.com for R-based reporting",
            ]
        )

    def generate_macro_call(self, node):
        macro = self.macro_operations.get(node.macro_name.lower())
        called_with = " ".join(node.arguments)

        if not macro or not macro.body:
            return "\n".join(
                [
                    f"# TODO: macro '{node.macro_name}' body not found - manual expansion required",
                    f"# Called with: {called_with}",
                ]
            )

        argument_map = {}

        for argument in node.arguments:
            if "=" in argument:
                key, value = argument.split("=", 1)
                argument_map[key.strip().lstrip("&").lower()] = value.strip()

        expanded_body = macro.body

        for parameter in macro.parameters:
            parameter_name = parameter.strip().lstrip("&").lower()
            replacement = argument_map.get(parameter_name, parameter_name)
            expanded_body = re.sub(
                rf"&{re.escape(parameter_name)}\.?",
                replacement,
                expanded_body,
                flags=re.IGNORECASE,
            )

        for key, value in argument_map.items():
            expanded_body = re.sub(
                rf"&{re.escape(key)}\.?",
                value,
                expanded_body,
                flags=re.IGNORECASE,
            )

        from app.parser.sas_parser import SASParser

        expanded_ast = SASParser().parse(expanded_body)

        if not expanded_ast.statements:
            return "\n".join(
                [
                    f"# TODO: macro '{node.macro_name}' body not found - manual expansion required",
                    f"# Called with: {called_with}",
                ]
            )

        expanded_code = "\n\n".join(
            self.generate(statement)
            for statement in expanded_ast.statements
            if not isinstance(statement, MacroCallOperation)
        )

        return "\n".join(
            [
                f"# Expanded macro: {node.macro_name}",
                f"# {called_with}",
                expanded_code,
            ]
        ).strip()

    def _report_columns(self, node, usage):
        return [
            column
            for column in node.definitions
            if column.usage == usage
        ]

    def _report_summary_expression(self, column):
        function_name = {
            "SUM": "sum",
            "MEAN": "mean",
            "N": "n",
            "MIN": "min",
            "MAX": "max",
            "STD": "sd",
        }.get(column.statistic, "sum")

        if function_name == "n":
            return f"{column.name} = n()"

        return f"{column.name} = {function_name}({column.name}, na.rm = TRUE)"

    def _proc_report_manual_comments(self, node):
        comments = []

        compute_blocks = re.findall(
            r"\bcompute\b.*?\bendcomp(?:ute)?\s*;",
            node.raw_block,
            re.IGNORECASE | re.DOTALL,
        )

        for compute_block in compute_blocks:
            comments.append("# TODO: COMPUTE block requires manual conversion")
            comments.append(f"# SAS: {self._sanitize_comment(compute_block)}")

        if re.search(r"\bcall\s+define\b", node.raw_block, re.IGNORECASE):
            comments.append("# TODO: CALL DEFINE has no R equivalent - manual formatting required")

        if re.search(r"\bstyle\s*=", node.raw_block, re.IGNORECASE):
            comments.append("# TODO: ODS style options require gt or kableExtra package")

        if re.search(r"\bpage\s*=", node.raw_block, re.IGNORECASE):
            comments.append("# TODO: Page breaks not applicable outside SAS ODS")

        return comments

    def _report_format_comments(self, node):
        comments = []

        for column in node.definitions:
            if column.format:
                comments.append(f"# format: {column.format} (use scales::dollar() if needed)")

            if column.label:
                comments.append(f"# label: '{column.label}'")

        return comments

    def _report_total_rows(self, result_name, group_columns, analysis_columns):
        if not analysis_columns:
            return []

        mutate_values = ", ".join(
            f'{column.name} = "TOTAL"'
            for column in group_columns
        )

        lines = [
            "",
            f"totals_row <- {result_name} |>",
            "  summarise(",
            "    "
            + ",\n    ".join(
                self._report_summary_expression(column)
                for column in analysis_columns
            )
            + ",",
            "    across(where(is.character), ~ 'TOTAL')",
            "  )",
        ]

        lines.append(f"{result_name} <- bind_rows({result_name}, totals_row)")
        return lines

    def _report_subtotal_rows(self, result_name, report_break, group_columns, analysis_columns):
        if not analysis_columns:
            return []

        other_group_columns = [
            column
            for column in group_columns
            if column.name != report_break.variable
        ]
        mutate_values = ", ".join(
            f'{column.name} = "SUBTOTAL"'
            for column in other_group_columns
        )
        arrange_columns = self._cols([column.name for column in group_columns])
        lines = [
            "",
            f"subtotals <- {result_name} |>",
            f"  group_by({report_break.variable}) |>",
            "  summarise(",
            "    "
            + ",\n    ".join(
                self._report_summary_expression(column)
                for column in analysis_columns
            )
            + ",",
            "    across(where(is.character), ~ 'SUBTOTAL'),",
            '    .groups = "drop"',
            "  )",
        ]

        lines.append(f"{result_name} <- bind_rows({result_name}, subtotals) |>")
        lines.append(f"  arrange({arrange_columns})")
        return lines

    def _sanitize_comment(self, text):
        return " ".join(text.split()).replace("(", "[").replace(")", "]")

    def _format_range_condition(self, value_range):
        normalized = value_range.replace(" ", "").upper()

        if "-" not in normalized:
            return f"x == {normalized}"

        low_value, high_value = normalized.split("-", 1)

        if low_value == "LOW" and high_value.replace(".", "", 1).isdigit():
            return f"x <= {high_value}"

        if high_value == "HIGH" and low_value.replace(".", "", 1).isdigit():
            return f"x > {low_value}"

        if low_value.replace(".", "", 1).isdigit() and high_value.replace(".", "", 1).isdigit():
            return f"x >= {low_value} & x <= {high_value}"

        return None

    def _uses_dplyr(self, r_code):
        return bool(
            re.search(
                r"|>|\b(mutate|transmute|filter|select|arrange|summarise|group_by|left_join|inner_join|right_join|bind_rows|count|across|case_when|distinct)\s*\(",
                r_code,
                re.IGNORECASE
            )
        )

    def _uses_tidyr(self, r_code):
        return bool(
            re.search(
                r"\b(pivot_wider|pivot_longer)\s*\(",
                r_code,
                re.IGNORECASE
            )
        )
