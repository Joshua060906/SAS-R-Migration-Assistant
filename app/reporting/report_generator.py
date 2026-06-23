from email.mime import base
import re

from app.models.ast_models import (
    ANOVAOperation,
    AdvancedMacroLogicOperation,
    ArrayOperation,
    ArrayTransformOperation,
    ConditionalAssignment,
    DataStep,
    DropOperation,
    ExportOperation,
    FreqOperation,
    GLMOperation,
    ImportOperation,
    KeepOperation,
    LogisticOperation,
    MacroOperation,
    MeansOperation,
    MergeOperation,
    ODSStatement,
    ProcReportOperation,
    RegressionOperation,
    RetainOperation,
    SQLCaseWhenOperation,
    SQLFilterOperation,
    SQLGroupByOperation,
    SQLJoinOperation,
    SortOperation,
    SummaryOperation,
    TabulateOperation,
    TransposeOperation,
    UnsupportedOperation,
)
from app.validator.r_validator import RValidator


NODE_WEIGHTS = {
    "SortOperation": 1.00,
    "FreqOperation": 1.00,
    "MeansOperation": 1.00,
    "KeepOperation": 1.00,
    "DropOperation": 1.00,
    "RetainOperation": 1.00,
    "ImportOperation": 1.00,
    "ExportOperation": 1.00,
    "RegressionOperation": 0.90,
    "SummaryOperation": 0.90,
    "TabulateOperation": 0.85,
    "LogisticOperation": 0.85,
    "GLMOperation": 0.85,
    "ANOVAOperation": 0.85,
    "TransposeOperation": 0.85,
    "DataStep": 0.90,
    "ConditionalAssignment": 0.90,
    "MergeOperation": 0.85,
    "ArrayOperation": 0.85,
    "ArrayTransformOperation": 0.85,
    "SQLJoinOperation": 0.80,
    "SQLFilterOperation": 0.80,
    "SQLGroupByOperation": 0.80,
    "SQLCaseWhenOperation": 0.80,
    "MacroOperation": 0.75,
    "MacroCallOperation": 0.75,
    "ProcReportOperation": 0.70,
    "ODSStatement": 0.65,
    "AdvancedMacroLogicOperation": 0.60,
    "UnsupportedOperation": 1.00,
}

QUALITY_PENALTIES = {
    "# TODO: manual review": 0.05,
    "# TODO: implement": 0.04,
    "# TODO: computed": 0.03,
    "# TODO: specify": 0.03,
    "# Unsupported": 0.06,
}


class ReportGenerator:

    def generate(self, ast, r_code=None, original_sas=""):
        features = []
        logic_rewrites = []
        warnings = []
        partial_support = []

        macro_count = 0
        array_count = 0
        join_count = 0
        groupby_count = 0
        retain_count = 0
        unsupported_count = 0
        means_count = 0
        sort_count = 0
        freq_count = 0
        filter_count = 0
        merge_count = 0
        import_count = 0
        export_count = 0
        regression_count = 0
        transpose_count = 0
        summary_count = 0
        tabulate_count = 0
        case_when_count = 0
        having_count = 0
        logistic_count = 0
        glm_count = 0
        anova_count = 0
        advanced_macro_count = 0
        proc_report_count = 0
        report_computed_count = 0
        report_across_count = 0
        report_compute_block_count = 0
        ods_count = 0

        known_datasets = set()

        validation_result = None
        if r_code is not None:
            validation_result = RValidator().validate(r_code)

        for statement in ast.statements:

            if isinstance(statement, DataStep):
                features.append("DATA STEP")
                known_datasets.add(statement.output_dataset)

                for op in statement.operations:

                    if isinstance(op, ArrayOperation):
                        array_count += 1
                        features.append("ARRAY")

                    elif isinstance(op, ArrayTransformOperation):
                        features.append("ARRAY")

                    if isinstance(op, RetainOperation):
                        retain_count += 1
                        logic_rewrites.append(
                            "RETAIN -> cumsum()"
                        )
                        warnings.append(
                            "Running total rewritten using cumsum(). Review recommended."
                        )

            elif isinstance(statement, SortOperation):
                sort_count += 1
                features.append("PROC SORT")

            elif isinstance(statement, FreqOperation):
                freq_count += 1
                features.append("PROC FREQ")

            elif isinstance(statement, ImportOperation):
                import_count += 1
                features.append("PROC IMPORT")
                known_datasets.add(statement.output_dataset)

            elif isinstance(statement, ExportOperation):
                export_count += 1
                features.append("PROC EXPORT")

            elif isinstance(statement, RegressionOperation):
                regression_count += 1
                features.append("PROC REG")
                warnings.append(
                    "Linear model conversion should be validated against SAS PROC REG output."
                )

            elif isinstance(statement, TransposeOperation):
                transpose_count += 1
                features.append("PROC TRANSPOSE")
                known_datasets.add(statement.output_dataset)
                warnings.append(
                    "Transpose conversion assumes standard wide/long reshape semantics."
                )

            elif isinstance(statement, MeansOperation):
                means_count += 1
                features.append("PROC MEANS")

            elif isinstance(statement, SummaryOperation):
                summary_count += 1
                features.append("PROC SUMMARY")
                known_datasets.add(statement.output_dataset)
                warnings.append(
                    "Summary statistics should be checked for SAS missing-value and output-option differences."
                )

            elif isinstance(statement, TabulateOperation):
                tabulate_count += 1
                features.append("PROC TABULATE")
                warnings.append(
                    "PROC TABULATE converted to grouped summaries; presentation layout requires review."
                )

            elif isinstance(statement, LogisticOperation):
                logistic_count += 1
                features.append("PROC LOGISTIC")
                warnings.append(
                    "Logistic model options beyond the MODEL statement require manual validation."
                )

            elif isinstance(statement, GLMOperation):
                glm_count += 1
                features.append("PROC GLM")
                warnings.append(
                    "GLM conversion uses lm(); class effects and contrasts may require review."
                )

            elif isinstance(statement, ANOVAOperation):
                anova_count += 1
                features.append("PROC ANOVA")
                warnings.append(
                    "ANOVA conversion uses aov(); post-hoc tests and class options require review."
                )

            elif isinstance(statement, ProcReportOperation):
                proc_report_count += 1
                features.append("PROC REPORT")
                report_computed_count += sum(
                    1
                    for column in statement.definitions
                    if column.usage == "COMPUTED"
                )
                report_across_count += sum(
                    1
                    for column in statement.definitions
                    if column.usage == "ACROSS"
                )
                report_compute_block_count += len(
                    re.findall(
                        r"\bcompute\b.*?\bendcomp(?:ute)?\s*;",
                        statement.raw_block,
                        re.IGNORECASE | re.DOTALL,
                    )
                )
                known_datasets.add(f"report_{statement.dataset}")

                if report_computed_count or report_across_count or report_compute_block_count:
                    partial_support.append(
                        "PROC REPORT: grouped summaries/display columns converted; COMPUTED, ACROSS, and COMPUTE details require manual review where present."
                    )

            elif isinstance(statement, ODSStatement):
                ods_count += 1
                features.append("ODS")
                partial_support.append(
                    f"ODS {statement.destination}: common destination/control behavior converted; formatted output may require rmarkdown, gt, or manual review."
                )

            elif isinstance(statement, MergeOperation):
                merge_count += 1
                features.append("MERGE")
                known_datasets.add(statement.output_dataset)
                warnings.append(
                    "MERGE converted to left_join(). Verify join semantics."
                )

            elif isinstance(statement, MacroOperation):
                macro_count += 1
                features.append("MACRO")

                statement_advanced_macro_count = sum(
                    1
                    for operation in (statement.inner_operations or [])
                    if isinstance(operation, AdvancedMacroLogicOperation)
                )
                advanced_macro_count += statement_advanced_macro_count

                if statement_advanced_macro_count:
                    features.append("ADVANCED MACRO LOGIC")
                    warnings.append(
                        "Advanced macro control flow detected. Manual review recommended."
                    )

                self._add_join_dataset_warnings(
                    statement.inner_operations or [],
                    known_datasets,
                    warnings,
                    macro_params=set(statement.parameters),
                )

            elif isinstance(statement, SQLFilterOperation):
                filter_count += 1
                features.append("PROC SQL WHERE")
                known_datasets.add(statement.output_dataset)

            elif isinstance(statement, SQLGroupByOperation):
                features.append("PROC SQL GROUP BY")
                groupby_count += 1
                known_datasets.add(statement.output_dataset)

                if statement.having_condition:
                    having_count += 1
                    features.append("PROC SQL HAVING")

                warnings.append(
                    "Aggregation logic should be validated against source SAS output."
                )

            elif isinstance(statement, SQLJoinOperation):
                join_count += 1
                features.append(f"PROC SQL {statement.join_type.upper()} JOIN")
                self._add_join_dataset_warnings(
                    [statement],
                    known_datasets,
                    warnings,
                )
                known_datasets.add(statement.output_dataset)
                warnings.append(
                    "Complex JOIN conditions are not fully validated."
                )

            elif isinstance(statement, SQLCaseWhenOperation):
                case_when_count += 1
                features.append("PROC SQL CASE WHEN")
                known_datasets.add(statement.output_dataset)

            elif isinstance(statement, ArrayOperation):
                array_count += 1
                features.append("ARRAY")

            elif isinstance(statement, UnsupportedOperation):
                unsupported_count += 1
                features.append("UNSUPPORTED FEATURE")
                warnings.append(
                    f"Unsupported feature detected: {statement.feature_name}"
                )

                if statement.feature_name == "PROC REPORT":
                    warnings.append(
                        "PROC REPORT requires manual review. Suggested R alternatives: dplyr summaries with gt, gtsummary, flextable, or reactable depending on output needs."
                    )

        if validation_result:
            for error in validation_result.errors:
                warnings.append(
                    f"Generated R validation error: {error}"
                )

            for warning in validation_result.warnings:
                warnings.append(
                    f"Generated R validation warning: {warning}"
                )

        validation_error_count = (
            len(validation_result.errors)
            if validation_result
            else 0
        )
        validation_warning_count = (
            len(validation_result.warnings)
            if validation_result
            else 0
        )

        all_nodes = self._flatten_ast(ast)
        total_statement_count = len(ast.statements)
        converted_statement_count = total_statement_count - unsupported_count
        majority_converted = (
            total_statement_count > 0
            and converted_statement_count / total_statement_count >= 0.67
        )
        validation_passed = (
            validation_result is not None
            and validation_error_count == 0
        )
        single_unsupported_balanced_case = (
            validation_passed
            and unsupported_count == 1
            and majority_converted
        )

        parse_confidence = self.compute_parse_confidence(
            ast,
            original_sas
        )
        conversion_confidence = self.compute_conversion_confidence(
            all_nodes,
            r_code or "",
            parse_confidence
        )

        if not logic_rewrites:
            rewrite_confidence = 100.0
        else:
            rewrite_count = len(logic_rewrites)
            warning_count = len(warnings)

            # Each rewrite deducts 3 points, each warning deducts 1 point
            # Floor at 60 - if rewrites exist, minimum confidence is 60
            rewrite_confidence = max(
                60.0,
                100.0 - (rewrite_count * 3.0) - (warning_count * 1.0)
            )
            rewrite_confidence = round(
                min(100.0, rewrite_confidence), 1
            )

        overall_confidence = self.compute_overall_confidence(
            parse_confidence,
            conversion_confidence,
            rewrite_confidence,
            unsupported_count,
            len(all_nodes),
        )

        migration_risk = self.compute_migration_risk(
            overall_confidence,
            conversion_confidence,
            unsupported_count,
            macro_count > 0,
            report_compute_block_count > 0,
            proc_report_count > 0,
            ods_count > 0,
            len(all_nodes),
        )

        report = []
        report.append("=" * 50)
        report.append("SAS TO R MIGRATION REPORT")
        report.append("=" * 50)

        report.append("\nDetected Features:")

        for feature in sorted(set(features)):
            report.append(f"- {feature}")

        report.append("\nLogic Rewrites:")

        if logic_rewrites:
            for rewrite in sorted(set(logic_rewrites)):
                report.append(f"- {rewrite}")
        else:
            report.append("None")

        report.append("\nComplexity Analysis")
        report.append(f"Macros Detected: {macro_count}")
        report.append(f"SQL Joins: {join_count}")
        report.append(f"Group By Operations: {groupby_count}")
        report.append(f"Retain Statements: {retain_count}")
        report.append(f"Unsupported Features: {unsupported_count}")
        report.append(f"PROC IMPORT: {import_count}")
        report.append(f"PROC EXPORT: {export_count}")
        report.append(f"PROC REG: {regression_count}")
        report.append(f"PROC TRANSPOSE: {transpose_count}")
        report.append(f"PROC SUMMARY: {summary_count}")
        report.append(f"PROC TABULATE: {tabulate_count}")
        report.append(f"SQL CASE WHEN: {case_when_count}")
        report.append(f"SQL HAVING: {having_count}")
        report.append(f"PROC LOGISTIC: {logistic_count}")
        report.append(f"PROC GLM: {glm_count}")
        report.append(f"PROC ANOVA: {anova_count}")
        report.append(f"PROC REPORT: {proc_report_count}")
        report.append(f"ODS Statements: {ods_count}")
        report.append(f"Advanced Macro Logic: {advanced_macro_count}")
        report.append(f"Validation Errors: {validation_error_count}")
        report.append(f"Validation Warnings: {validation_warning_count}")

        report.append("\nPartial Support:")

        if partial_support:
            for item in sorted(set(partial_support)):
                report.append(f"- {item}")
        else:
            report.append("None")

        report.append("\nConfidence Analysis")
        report.append(f"Parse Confidence: {parse_confidence}%")
        report.append(f"Conversion Confidence: {conversion_confidence}%")
        report.append("\nConfidence Deductions:")

        if macro_count:
            report.append(f"- Macro Complexity: -{macro_count * 3}")

        if advanced_macro_count:
            report.append(f"- Advanced Macro Logic: -{advanced_macro_count * 5}")

        if join_count:
            report.append(f"- SQL Join Validation: -{join_count * 5}")

        if groupby_count:
            report.append(f"- Aggregation Validation: -{groupby_count * 1}")

        if retain_count:
            report.append(f"- RETAIN Rewrite Logic: -{retain_count * 2}")

        if report_computed_count:
            report.append(f"- PROC REPORT COMPUTED Columns: -{report_computed_count * 3}")

        if report_across_count:
            report.append(f"- PROC REPORT ACROSS Columns: -{report_across_count * 2}")

        if report_compute_block_count:
            report.append(f"- PROC REPORT COMPUTE Blocks: -{report_compute_block_count * 5}")

        if ods_count:
            report.append(f"- ODS Partial Support: -{ods_count * 1}")

        if unsupported_count:
            report.append(f"- Unsupported Features: -{unsupported_count * 5}")

        if single_unsupported_balanced_case:
            report.append(
                "- Balanced Conversion Note: R validation passed, one unsupported feature remains, and most statements were converted."
            )

        if validation_error_count:
            report.append(f"- Invalid R Syntax: -{validation_error_count * 10}")

        if validation_warning_count:
            report.append(f"- R Validation Warnings: -{validation_warning_count * 3}")

        if (
            macro_count == 0
            and advanced_macro_count == 0
            and join_count == 0
            and groupby_count == 0
            and retain_count == 0
            and report_computed_count == 0
            and report_across_count == 0
            and report_compute_block_count == 0
            and ods_count == 0
            and unsupported_count == 0
            and validation_error_count == 0
            and validation_warning_count == 0
        ):
            report.append("No deductions applied.")

        report.append(f"Rewrite Confidence: {rewrite_confidence}%")
        report.append(f"Overall Confidence: {overall_confidence}%")
        report.append(f"Migration Risk: {migration_risk}")
        report.append(f"\nStatements Converted: {len(ast.statements)}")

        report.append("\nWarnings:")

        if warnings:
            for warning in warnings:
                report.append(f"! {warning}")
        else:
            report.append("None")

        return "\n".join(report)

    def compute_parse_confidence(self, program, original_sas):
        all_nodes = self._flatten_ast(program)
        total = len(all_nodes)

        if total == 0:
            return 0.0

        supported = sum(
            1
            for node in all_nodes
            if type(node).__name__ != "UnsupportedOperation"
        )
        base = supported / total

        # Only penalize macro vars NOT defined via %LET in the same file
        unresolved_vars = set(
            re.findall(
                r"&(\w+)",
                original_sas or "",
                re.IGNORECASE,
            )
        )
        let_vars = set(
            re.findall(
                r"%let\s+(\w+)\s*=",
                original_sas or "",
                re.IGNORECASE,
            )
        )
        truly_unresolved = unresolved_vars - let_vars
        macro_penalty = min(len(truly_unresolved) * 0.02, 0.10)

        # Count COMPUTE/ENDCOMPUTE pairs not individual keywords
        original_upper = (original_sas or "").upper()
        compute_blocks = min(
            original_upper.count("COMPUTE;"),
            original_upper.count("ENDCOMPUTE;")
        )
        compute_penalty = min(compute_blocks * 0.03, 0.09)
        final = (base - macro_penalty - compute_penalty) * 100
        return round(max(0.0, min(100.0, final)), 1)

    def compute_conversion_confidence(self, all_nodes, r_code, parse_confidence):
        total_weight = 0.0
        weighted_score = 0.0

        for node in all_nodes:
            node_name = type(node).__name__
            node_weight = NODE_WEIGHTS.get(node_name, 0.80)
            total_weight += node_weight

            if not isinstance(node, UnsupportedOperation):
                weighted_score += node_weight

            # UnsupportedOperation: weight already counted in total_weight
            # but gets zero credit in weighted_score - this is the penalty

        for marker, penalty in QUALITY_PENALTIES.items():
            if marker == "UnsupportedOperation":
                continue

            weighted_score -= len(
                re.findall(
                    re.escape(marker),
                    r_code or "",
                    re.IGNORECASE,
                )
            ) * penalty

        if total_weight == 0:
            return 0.0

        final = weighted_score / total_weight * 100
        final = min(final, parse_confidence)
        return round(max(0.0, min(100.0, final)), 1)

    def compute_overall_confidence(
        self,
        parse_conf,
        conversion_conf,
        rewrite_conf,
        unsupported_count,
        total_count,
    ):
        weighted = (
            parse_conf * 0.30
            +
            conversion_conf * 0.50
            +
            rewrite_conf * 0.20
        )

        if total_count > 0:
            unsupported_ratio = unsupported_count / total_count
            unsupported_penalty = unsupported_ratio * 15
        else:
            unsupported_penalty = 0

        final = weighted - unsupported_penalty
        return round(max(0.0, min(100.0, final)), 1)

    def compute_migration_risk(
        self,
        overall_confidence,
        conversion_confidence,
        unsupported_count,
        has_macros,
        has_compute_blocks,
        has_proc_report,
        has_ods,
        total_nodes,
    ):
        risk_score = 0
        effective_confidence = min(
            overall_confidence,
            conversion_confidence
        )

        if effective_confidence >= 90:
            risk_score += 0
        elif effective_confidence >= 75:
            risk_score += 1
        elif effective_confidence >= 60:
            risk_score += 2
        else:
            risk_score += 4

        risk_score += min(unsupported_count * 2, 6)
        complexity_multiplier = 1.0 if overall_confidence < 85 else 0.5

        if has_macros:
            risk_score += 1 * complexity_multiplier

        if has_compute_blocks:
            risk_score += 1 * complexity_multiplier

        if has_proc_report:
            risk_score += 1 * complexity_multiplier

        if has_ods:
            risk_score += 1 * complexity_multiplier

        if total_nodes > 20:
            risk_score += 1 * complexity_multiplier

        if total_nodes > 40:
            risk_score += 1 * complexity_multiplier

        if risk_score == 0:
            return "LOW"

        if risk_score <= 5:
            return "MEDIUM"

        if risk_score <= 9:
            return "HIGH"

        return "CRITICAL"

    def _flatten_ast(self, node):
        nodes = []

        if isinstance(node, list):
            for item in node:
                nodes.extend(
                    self._flatten_ast(item)
                )

            return nodes

        nodes.append(node)

        if hasattr(node, "statements"):
            nodes.extend(
                self._flatten_ast(node.statements)
            )

        elif isinstance(node, DataStep):
            nodes.extend(
                self._flatten_ast(node.operations)
            )

        elif isinstance(node, MacroOperation):
            nodes.extend(
                self._flatten_ast(node.inner_operations or [])
            )

        return nodes

    def _add_join_dataset_warnings(
        self,
        statements,
        known_datasets,
        warnings,
        macro_params=None,
    ):
        macro_params = macro_params or set()

        for statement in statements:
            if not isinstance(statement, SQLJoinOperation):
                continue

            for dataset in [
                statement.left_dataset,
                statement.right_dataset,
            ]:
                normalized_dataset = dataset.lstrip("&")

                if (
                    dataset.startswith("&")
                    or normalized_dataset in macro_params
                    or normalized_dataset in known_datasets
                ):
                    continue

                warnings.append(
                    f"Dataset '{normalized_dataset}' is used in a JOIN before being defined in the parsed SAS program."
                )
