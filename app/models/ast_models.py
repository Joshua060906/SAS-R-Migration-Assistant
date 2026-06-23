from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class UnsupportedOperation:
    feature_name: str

@dataclass
class ConditionalAssignment:
    column: str
    condition: str
    true_value: str
    false_value: str


@dataclass
class KeepOperation:
    columns: List[str]


@dataclass
class DropOperation:
    columns: List[str]


@dataclass
class RetainOperation:
    target: str
    source: str

@dataclass
class ArrayOperation:
    array_name: str
    columns: list

@dataclass
class ArrayTransformOperation:
    columns: list
    operator: str
    value: str

@dataclass
class MacroOperation:
    name: str
    parameters: list
    body: str
    inner_operations: list = None

@dataclass
class SortOperation:
    dataset: str
    columns: List[str]


@dataclass
class FreqOperation:
    dataset: str
    columns: List[str]


@dataclass
class MeansOperation:
    dataset: str
    columns: List[str]

@dataclass
class ImportOperation:
    output_dataset: str
    file_path: str
    dbms: str = "CSV"
    getnames: bool = True
    datarow: int = 1
    sheet: Optional[str] = None

@dataclass
class ExportOperation:
    input_dataset: str
    file_path: str
    dbms: str = "CSV"
    replace: bool = False

@dataclass
class RegressionOperation:
    dataset: str
    dependent_variable: str
    independent_variables: List[str]

@dataclass
class TransposeOperation:
    input_dataset: str
    output_dataset: str
    by_columns: List[str] = field(default_factory=list)
    id_column: Optional[str] = None
    var_columns: List[str] = field(default_factory=list)
    direction: str = "wide"
    name_column: str = "_NAME_"
    prefix: str = ""

@dataclass
class SummaryOperation:
    input_dataset: str
    output_dataset: str
    class_columns: List[str]
    var_columns: List[str]
    statistics: List[str]
    nway: bool = False

@dataclass
class TabulateOperation:
    dataset: str
    class_columns: List[str]
    var_columns: List[str]
    statistics: List[str]
    include_all: bool = False
    has_pctn: bool = False

@dataclass
class FormatDefinition:
    name: str
    type: str
    mappings: list
    raw_block: str = ""

@dataclass
class ProcFormatOperation:
    formats: List[FormatDefinition]
    raw_block: str = ""

@dataclass
class LogisticOperation:
    dataset: str
    dependent_variable: str
    independent_variables: List[str]

@dataclass
class GLMOperation:
    dataset: str
    dependent_variable: str
    independent_variables: List[str]

@dataclass
class ANOVAOperation:
    dataset: str
    dependent_variable: str
    factor_variables: List[str]

@dataclass
class AdvancedMacroLogicOperation:
    macro_name: str
    logic_type: str

@dataclass
class ReportColumn:
    name: str
    usage: str
    statistic: str = "SUM"
    label: Optional[str] = None
    format: Optional[str] = None
    width: Optional[int] = None
    expression: Optional[str] = None

@dataclass
class ReportBreak:
    position: str
    variable: Optional[str] = None
    summarize: bool = False
    skip: bool = False
    dol: bool = False

@dataclass
class ProcReportOperation:
    dataset: str
    columns: List[str] = field(default_factory=list)
    definitions: List[ReportColumn] = field(default_factory=list)
    breaks: List[ReportBreak] = field(default_factory=list)
    where: Optional[str] = None
    headline: bool = False
    headskip: bool = False
    raw_block: str = ""

@dataclass
class ODSStatement:
    destination: str
    action: str
    file_path: Optional[str] = None
    output_name: Optional[str] = None
    dataset_name: Optional[str] = None
    raw_statement: str = ""


@dataclass
class MergeOperation:
    output_dataset: str
    left_dataset: str
    right_dataset: str
    by_columns: List[str]

@dataclass
class SQLFilterOperation:
    output_dataset: str
    input_dataset: str
    condition: str

@dataclass
class SQLGroupByOperation:
    output_dataset: str
    input_dataset: str
    group_column: str
    aggregate_column: str
    alias: str
    having_condition: Optional[str] = None

@dataclass
class SQLJoinOperation:
    output_dataset: str
    left_dataset: str
    right_dataset: str
    join_column: str
    join_type: str = "left"

@dataclass
class SQLCaseWhenOperation:
    output_dataset: str
    input_dataset: str
    source_column: str
    case_condition: str
    true_value: str
    false_value: str
    alias: str
    branches: list = field(default_factory=list)

@dataclass
class DatasetOptions:
    keep_columns: list[str] = field(default_factory=list)
    drop_columns: list[str] = field(default_factory=list)
    rename_map: dict[str, str] = field(default_factory=dict)

@dataclass
class FirstVariableOperation:
    variable_name: str

@dataclass
class LastVariableOperation:
    variable_name: str

@dataclass
class DataStep:
    output_dataset: str
    input_dataset: str
    operations: List = field(default_factory=list)
    dataset_options: DatasetOptions = field(default_factory=DatasetOptions)
    by_columns: list[str] = field(default_factory=list)


@dataclass
class SASProgram:
    statements: List = field(default_factory=list)


@dataclass
class MacroCallOperation:
    macro_name: str
    arguments: list
