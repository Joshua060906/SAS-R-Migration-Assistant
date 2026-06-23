# SAS to R Migration Assistant

A compiler-inspired Python application that automatically converts SAS programs into equivalent R code using a custom-built parsing, AST generation, Visitor Pattern code generation, confidence scoring, and migration reporting pipeline.

Unlike AI-powered converters, this project is completely offline, deterministic, and rule-based, making conversions reproducible, explainable, and suitable for enterprise migration workflows.

---

## Overview

The SAS to R Migration Assistant helps organizations and developers migrate legacy SAS programs to modern R ecosystems with minimal manual effort.

The system:

* Parses SAS source code
* Builds an Abstract Syntax Tree (AST)
* Converts AST nodes into equivalent R code
* Generates migration confidence scores
* Produces migration risk assessments
* Identifies unsupported features
* Supports batch conversion workflows

---

## Key Features

### DATA STEP Support

* DATA statements
* SET statements
* IF / ELSE logic
* KEEP statements
* DROP statements
* RETAIN statements
* ARRAY processing
* Dataset options

  * KEEP=
  * DROP=
  * RENAME=
* FIRST./LAST. BY-group processing

### PROC Support

* PROC SORT
* PROC FREQ
* PROC MEANS
* PROC SUMMARY
* PROC SQL
* PROC REPORT
* PROC FORMAT
* PROC IMPORT
* PROC EXPORT
* PROC TRANSPOSE
* PROC TABULATE
* PROC REG
* PROC LOGISTIC
* PROC GLM
* PROC ANOVA

### SQL Support

* WHERE
* GROUP BY
* HAVING
* CASE WHEN
* LEFT JOIN
* INNER JOIN
* RIGHT JOIN

### Macro Support

* %MACRO
* %MEND
* %LET
* Macro parameters
* Macro calls
* Macro expansion

### ODS Support

* ODS HTML
* ODS PDF
* ODS OUTPUT
* ODS EXCLUDE

### Additional Features

* Visitor Pattern Architecture
* AST Visualization
* Confidence Scoring Engine
* Migration Risk Analysis
* Batch Conversion
* R Validation
* Streamlit Web Interface
* GitHub Actions CI/CD

---

# System Architecture

## High-Level Flow

```text
SAS File
   │
   ▼
Parser Layer
   │
   ▼
AST Generation
   │
   ▼
Visitor-Based R Generator
   │
   ▼
Post Processing
   │
   ▼
Confidence Engine
   │
   ▼
Migration Report
   │
   ▼
Streamlit UI
```

---

## Layer 1: Parser Layer

The parser layer analyzes SAS source code and converts it into AST nodes.

### Complete Parser Inventory

| #  | Parser              |
| -- | ------------------- |
| 1  | DataStepParser      |
| 2  | MergeParser         |
| 3  | ArrayParser         |
| 4  | MacroParser         |
| 5  | MacroCallParser     |
| 6  | ProcSQLParser       |
| 7  | ProcSortParser      |
| 8  | ProcFreqParser      |
| 9  | ProcMeansParser     |
| 10 | ProcSummaryParser   |
| 11 | ProcReportParser    |
| 12 | ProcTabulateParser  |
| 13 | ProcTransposeParser |
| 14 | ProcFormatParser    |
| 15 | ProcImportParser    |
| 16 | ProcExportParser    |
| 17 | ProcRegParser       |
| 18 | ProcLogisticParser  |
| 19 | ProcModelParser     |
| 20 | ODSParser           |
| 21 | UnsupportedParser   |

### Supported Parsing Features

* DATA STEP parsing
* SQL parsing
* Macro parsing
* Statistical procedures
* Reporting procedures
* Import/Export procedures
* ODS processing
* Unsupported feature detection

---

## Layer 2: AST Generation

The parser creates an intermediate representation using AST nodes.

### Core AST Nodes

```text
SASProgram
DataStep
MergeOperation
SortOperation
FreqOperation
MeansOperation
SummaryOperation
TabulateOperation
TransposeOperation
```

### SQL Nodes

```text
SQLFilterOperation
SQLGroupByOperation
SQLJoinOperation
SQLCaseWhenOperation
```

### Reporting Nodes

```text
ProcReportOperation
ReportColumn
ReportBreak
```

### Dataset Operation Nodes

```text
KeepOperation
DropOperation
RetainOperation
ArrayOperation
ArrayTransformOperation
FirstVariableOperation
LastVariableOperation
```

### Macro Nodes

```text
MacroOperation
MacroCallOperation
AdvancedMacroLogicOperation
```

### Other Nodes

```text
ImportOperation
ExportOperation
RegressionOperation
LogisticOperation
GLMOperation
ANOVAOperation
ODSStatement
ProcFormatOperation
UnsupportedOperation
```

Total AST Nodes: **35+**

---

## Layer 3: Visitor Pattern Generator

The project uses the Visitor Pattern for code generation.

```text
AST Node
   │
   ▼
visit(node)
   │
   ▼
visit_NodeType()
   │
   ▼
R Code Fragment
```

Examples:

```text
SortOperation
      ▼
visit_SortOperation()
      ▼
arrange()
```

```text
SQLJoinOperation
      ▼
visit_SQLJoinOperation()
      ▼
left_join()
```

Benefits:

* Cleaner architecture
* Better maintainability
* Easier feature expansion
* Reduced dispatch complexity
* Improved scalability

---

## Layer 4: R Code Generation

### SAS → R Mapping

| SAS Feature       | Generated R                             |
| ----------------- | --------------------------------------- |
| DATA STEP         | dplyr pipeline                          |
| RETAIN            | cumsum()                                |
| KEEP / DROP       | select()                                |
| ARRAY             | across() + mutate()                     |
| PROC SORT         | arrange()                               |
| PROC FREQ         | count()                                 |
| PROC MEANS        | summarise()                             |
| PROC SUMMARY      | summarise()                             |
| PROC SQL WHERE    | filter()                                |
| PROC SQL GROUP BY | group_by()                              |
| PROC SQL HAVING   | filter() after summarise()              |
| PROC SQL JOIN     | left_join(), inner_join(), right_join() |
| CASE WHEN         | if_else(), case_when()                  |
| PROC REG          | lm()                                    |
| PROC LOGISTIC     | glm(family = binomial)                  |
| PROC GLM          | lm()                                    |
| PROC ANOVA        | aov()                                   |
| PROC TRANSPOSE    | pivot_wider(), pivot_longer()           |
| PROC REPORT       | group_by() + summarise()                |
| PROC FORMAT       | named vectors / case_when()             |
| ODS HTML          | sink()                                  |
| ODS PDF           | pdf()                                   |

---

## Layer 5: Post Processing

Every generated R file passes through:

### Macro Resolution

Resolves:

```sas
%LET variable=value;
```

### Date Literal Conversion

Converts:

```sas
'01JAN2020'd
```

into:

```r
as.Date("2020-01-01")
```

### Aggregation Safety

Automatically adds:

```r
na.rm = TRUE
```

### Formatting

* Indentation cleanup
* Library deduplication
* Pipeline formatting
* Dependency injection

---

## Layer 6: Confidence Scoring Engine

The migration engine evaluates code quality using multiple metrics.

### Parse Confidence

Measures AST extraction quality.

### Conversion Confidence

Measures conversion success using weighted AST scoring.

### Rewrite Confidence

Measures rewrite complexity and warning density.

### Overall Confidence

Final migration score combining all metrics.

---

## Layer 7: Migration Risk Analysis

Risk categories:

```text
LOW
MEDIUM
HIGH
CRITICAL
```

Factors:

* Unsupported features
* Macro complexity
* SQL complexity
* Conversion confidence
* Rewrite complexity

---

## Layer 8: Streamlit UI

### Single File Conversion

* Upload SAS file
* View AST
* View generated R code
* View migration report
* Download R output
* Download migration report

### Batch Conversion

* Upload multiple SAS files
* Convert all files
* Download ZIP output
* Download JSON reports

### Dashboard Features

* Supported conversions
* Partial conversions
* Unsupported features
* Confidence metrics
* Migration risk indicators
* Validation status

---

# Project Structure

```text
SAS-to-R-Migration-Assistant/
│
├── app/
│   ├── parser/
│   │   ├── data_step_parser.py
│   │   ├── proc_sort_parser.py
│   │   ├── proc_freq_parser.py
│   │   ├── proc_means_parser.py
│   │   ├── proc_sql_parser.py
│   │   ├── proc_report_parser.py
│   │   ├── proc_summary_parser.py
│   │   ├── proc_tabulate_parser.py
│   │   ├── proc_transpose_parser.py
│   │   ├── proc_import_parser.py
│   │   ├── proc_export_parser.py
│   │   ├── proc_format_parser.py
│   │   ├── proc_reg_parser.py
│   │   ├── proc_logistic_parser.py
│   │   ├── proc_model_parser.py
│   │   ├── ods_parser.py
│   │   ├── macro_parser.py
│   │   ├── macro_call_parser.py
│   │   ├── merge_parser.py
│   │   ├── array_parser.py
│   │   └── unsupported_parser.py
│   │
│   ├── models/
│   │   └── ast_models.py
│   │
│   ├── generator/
│   │   ├── r_generator.py
│   │   └── visitors/
│   │       └── r_generator_visitor.py
│   │
│   ├── reporting/
│   │   └── report_generator.py
│   │
│   └── validators/
│
├── tests/
├── outputs/
├── streamlit_app.py
├── requirements.txt
├── README.md
└── .github/
    └── workflows/
        └── ci.yml
```

---

# Technology Stack

* Python 3.11
* Streamlit
* Dataclasses
* Regex (re)
* JSON
* pathlib
* zipfile
* unittest
* GitHub Actions

---

# Testing

Current automated coverage includes:

* PROC REPORT
* PROC FORMAT
* ODS
* PROC IMPORT
* PROC EXPORT
* PROC SUMMARY
* PROC TRANSPOSE
* PROC TABULATE
* SQL CASE WHEN
* SQL HAVING
* Macro Expansion
* Dataset Options
* FIRST./LAST. Processing
* Enterprise Integration Tests

Run tests:

```bash
python -m unittest discover -s tests -v
```

---

# CI/CD

GitHub Actions automatically:

1. Installs dependencies
2. Compiles source code
3. Runs unit tests
4. Generates coverage reports

Triggered on:

* Push
* Pull Request

---

# Current Project Metrics

| Metric                | Value                |
| --------------------- | -------------------- |
| Parsers               | 21                   |
| AST Nodes             | 35+                  |
| Visitor Methods       | 25+                  |
| Unit Tests            | 66+                  |
| Supported PROCs       | 15+                  |
| SQL Features          | 8+                   |
| Macro Support         | Yes                  |
| Dataset Options       | KEEP / DROP / RENAME |
| FIRST/LAST Processing | Supported            |
| Visitor Pattern       | Implemented          |
| Batch Conversion      | Supported            |
| Streamlit UI          | Enabled              |
| CI/CD                 | GitHub Actions       |

---

# Future Roadmap

* Formal Tokenizer
* Semantic Validation Engine
* Advanced Macro Expansion
* Additional PROC Coverage
* Enterprise Migration Templates
* Performance Optimization

---

# License

MIT License

---

## Author

Joshua G Jiju
B.Tech CSE (Artificial Intelligence & Machine Learning)
Karunya Institute of Technology and Sciences
