import re
from app.models.ast_models import SASProgram

from app.parser.data_step_parser import DataStepParser
from app.parser.proc_sort_parser import ProcSortParser
from app.parser.proc_freq_parser import ProcFreqParser
from app.parser.proc_import_parser import ProcImportParser
from app.parser.proc_export_parser import ProcExportParser
from app.parser.proc_reg_parser import ProcRegParser
from app.parser.proc_transpose_parser import ProcTransposeParser
from app.parser.proc_means_parser import ProcMeansParser
from app.parser.proc_summary_parser import ProcSummaryParser
from app.parser.proc_tabulate_parser import ProcTabulateParser
from app.parser.proc_model_parser import ProcModelParser
from app.parser.proc_format_parser import ProcFormatParser
from app.parser.proc_report_parser import ProcReportParser
from app.parser.ods_parser import ODSParser
from app.parser.merge_parser import MergeParser
from app.parser.proc_sql_parser import ProcSQLParser
from app.parser.array_parser import ArrayParser
from app.parser.macro_parser import MacroParser
from app.parser.macro_call_parser import MacroCallParser
from app.parser.unsupported_parser import UnsupportedParser


class SASParser:

    def __init__(self):

        self.data_step_parser = DataStepParser()
        self.proc_sort_parser = ProcSortParser()
        self.proc_freq_parser = ProcFreqParser()
        self.proc_import_parser = ProcImportParser()
        self.proc_export_parser = ProcExportParser()
        self.proc_reg_parser = ProcRegParser()
        self.proc_transpose_parser = ProcTransposeParser()
        self.proc_means_parser = ProcMeansParser()
        self.proc_summary_parser = ProcSummaryParser()
        self.proc_tabulate_parser = ProcTabulateParser()
        self.proc_model_parser = ProcModelParser()
        self.proc_format_parser = ProcFormatParser()
        self.proc_report_parser = ProcReportParser()
        self.ods_parser = ODSParser()
        self.merge_parser = MergeParser()
        self.proc_sql_parser = ProcSQLParser()
        self.array_parser = ArrayParser()
        self.macro_parser = MacroParser()
        self.macro_call_parser = MacroCallParser()
        self.unsupported_parser = UnsupportedParser()

    def parse(self, sas_code):

        statements = []

        statements.extend(
            self.macro_parser.parse(sas_code)
        )
        cleaned_code = re.sub(
    r"%macro.*?%mend\s*;",
    "",
    sas_code,
    flags=re.IGNORECASE | re.DOTALL
)
        
        statements.extend(
            self.macro_call_parser.parse(sas_code)
        )

        cleaned_code_without_data_steps = re.sub(
            r"data\s+.*?run\s*;",
            "",
            cleaned_code,
            flags=re.IGNORECASE | re.DOTALL
        )

        statements.extend(
            self.array_parser.parse(cleaned_code_without_data_steps)
        )
        
        statements.extend(
            self.data_step_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_sort_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_freq_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_import_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_export_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_reg_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_transpose_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_means_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_summary_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_tabulate_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_model_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_format_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_report_parser.parse(cleaned_code)
        )

        statements.extend(
            self.ods_parser.parse(cleaned_code)
        )

        statements.extend(
            self.merge_parser.parse(cleaned_code)
        )

        statements.extend(
            self.proc_sql_parser.parse(cleaned_code)
        )

        statements.extend(
            self.unsupported_parser.parse(sas_code)
        )        

        return SASProgram(
            statements=statements
        )
