from dataclasses import fields, is_dataclass
import json
from pathlib import Path

import streamlit as st

from app.batch.batch_converter import BatchConverter
from app.generator.r_generator import RGenerator
from app.models.ast_models import ODSStatement, UnsupportedOperation
from app.parser.sas_parser import SASParser
from app.reporting.report_generator import ReportGenerator
from app.validator.r_validator import RValidator


st.set_page_config(
    page_title="SAS to R Migration Assistant",
    layout="wide",
)


@st.cache_resource
def get_services():
    return SASParser(), RGenerator(), ReportGenerator(), RValidator()


def ast_to_dict(node):
    if is_dataclass(node):
        data = {"type": node.__class__.__name__}

        for field in fields(node):
            data[field.name] = ast_to_dict(
                getattr(node, field.name)
            )

        return data

    if isinstance(node, list):
        return [
            ast_to_dict(item)
            for item in node
        ]

    return node


def decode_uploaded_file(uploaded_file):
    raw_bytes = uploaded_file.getvalue()

    try:
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return raw_bytes.decode(
            "latin-1",
            errors="replace",
        )


def count_unsupported(statements):
    return sum(
        1
        for statement in statements
        if isinstance(statement, UnsupportedOperation)
    )


def count_partial(statements):
    return sum(
        1
        for statement in statements
        if isinstance(statement, ODSStatement)
    )


def todo_lines(r_code):
    return [
        line.strip()
        for line in r_code.splitlines()
        if "TODO:" in line
    ]


parser, generator, report_generator, validator = get_services()

# Sidebar
with st.sidebar:
    st.title("ℹ️ About")
    st.markdown("""
    **SAS to R Migration Assistant**
    
    Automatically converts SAS programs 
    into equivalent R code.
    
    ---
    **Pipeline:**
    - 📥 SAS File Upload
    - 🔍 Parser + AST Generation  
    - ⚙️ R Code Generation
    - 📊 Migration Report
    
    ---
    **Supported Features:**
    - DATA STEP
    - PROC SQL (JOIN, CASE WHEN, HAVING)
    - PROC REPORT + ODS
    - PROC MEANS / SUMMARY / FREQ
    - PROC REG / LOGISTIC / ANOVA
    - PROC IMPORT / EXPORT
    - PROC FORMAT / TABULATE
    - MACRO definitions + expansion
    - ARRAY operations
    - Batch conversion
    
    ---
    **Tech Stack:**
    - Python + Streamlit
    - Custom AST (35+ node types)
    - Rule-based code generation
    - Weighted confidence scoring
    
    ---
    **Version:** 1.0.0
    """)

    st.divider()
    st.caption("Rudhra Info Solutions")

# Main title
st.title("SAS to R Migration Assistant")
st.caption("Automatically convert SAS programs to equivalent R code — offline, rule-based, auditable.")

upload_cols = st.columns([4, 1])
with upload_cols[0]:
    uploaded_file = st.file_uploader(
        "Upload SAS file",
        type=["sas"],
    )
with upload_cols[1]:
    if st.button("🔄 Clear", use_container_width=True):
        st.rerun()

ast = None
r_code = ""
report = ""
sas_source = ""
validation_result = None
output_name = "converted.R"

if uploaded_file is not None:
    # File size validation — max 5MB
    MAX_SIZE_MB = 5
    file_size_mb = len(uploaded_file.getvalue()) / (1024 * 1024)

    if file_size_mb > MAX_SIZE_MB:
        st.error(
            f"File too large ({file_size_mb:.1f}MB). "
            f"Maximum allowed size is {MAX_SIZE_MB}MB."
        )
    else:
        sas_source = decode_uploaded_file(uploaded_file)
        output_name = f"{Path(uploaded_file.name).stem}.R"

        with st.spinner("Converting SAS to R..."):
            try:
                ast = parser.parse(sas_source)
                r_code = generator.generate(ast)
                validation_result = validator.validate(r_code)
                report = report_generator.generate(
                    ast,
                    r_code,
                    sas_source
                )
            except Exception as exc:
                st.error("The uploaded SAS file could not be converted.")
                st.exception(exc)

if ast is not None and uploaded_file is not None:
    import time
    convert_time = round(time.time() % 60, 2)

    st.success(f"✅ Converted {uploaded_file.name}")

    # File info row
    info_cols = st.columns(3)
    info_cols[0].caption(f"📄 File size: {file_size_mb:.2f} MB")
    info_cols[1].caption(f"📝 SAS lines: {len(sas_source.splitlines())}")
    info_cols[2].caption(f"📝 R lines: {len(r_code.splitlines())}")

    unsupported_count = count_unsupported(ast.statements)
    partial_count = count_partial(ast.statements)
    supported_count = len(ast.statements) - unsupported_count - partial_count

    metric_cols = st.columns(3)
    with metric_cols[0]:
        st.metric(label="✅ Supported Conversions", value=supported_count)
    with metric_cols[1]:
        st.metric(label="⚠️ Partial Conversions", value=partial_count)
    with metric_cols[2]:
        st.metric(label="❌ Unsupported Fallbacks", value=unsupported_count)

    # Validation + risk row
    val_cols = st.columns(2)
    val_cols[0].caption(
        f"R validation: {'✅ Passed' if validation_result.is_valid else '❌ Review required'}"
    )
    val_cols[1].caption(f"💡 Tip: Use the Generated R tab to copy your converted code")

    # Statement conversion summary
    total_statements = len(ast.statements)
    converted = total_statements - unsupported_count
    st.caption(
        f"📊 Statements: {converted}/{total_statements} converted "
        f"({round(converted/total_statements*100) if total_statements else 0}% conversion rate)"
    )   

    if validation_result.is_valid:
        dl_cols = st.columns(2)
        with dl_cols[0]:
            st.download_button(
                label="⬇️ Download R file",
                data=r_code,
                file_name=output_name,
                mime="text/plain",
            )
        with dl_cols[1]:
            st.download_button(
                label="⬇️ Download Migration Report",
                data=report,
                file_name=f"{Path(uploaded_file.name).stem}_report.txt",
                mime="text/plain",
            )
    else:
        st.error(
            "Generated R failed validation. Review the migration report before saving."
        )
else:
    st.info("Upload a .sas file to parse, convert, and review the migration output.")

source_tab, ast_tab, r_tab, report_tab, batch_tab = st.tabs(
    [
        "SAS Source",
        "AST",
        "Generated R",
        "Migration Report",
        "Batch Conversion",
    ]
)

with source_tab:
    if sas_source:
        st.caption(
            f"Lines: {len(sas_source.splitlines())} | "
            f"Characters: {len(sas_source)} | "
            f"Size: {len(sas_source.encode('utf-8')) / 1024:.1f} KB"
        )
        st.code(sas_source, language="sas")
    else:
        st.info("No SAS source loaded. Upload a .sas file to begin.")

with ast_tab:
    if ast is not None:
        st.subheader("Abstract Syntax Tree")
        st.caption(f"Total nodes parsed: {len(ast.statements)}")

        view_type = st.radio(
            "AST View",
            ["Summary Table", "Full JSON"],
            horizontal=True
        )

        if view_type == "Summary Table":
            ast_rows = []
            for i, statement in enumerate(ast.statements):
                ast_rows.append({
                    "No.":  i + 1,
                    "Node Type": type(statement).__name__,
                    "Status": (
                        "❌ Unsupported"
                        if isinstance(statement, UnsupportedOperation)
                        else "⚠️ Partial"
                        if isinstance(statement, ODSStatement)
                        else "✅ Supported"
                    )
                })
            st.table(ast_rows)
        else:
            st.json(
                ast_to_dict(ast),
                expanded=False,
            )
    else:
        st.info("No AST available. Upload a SAS file to begin.")

with r_tab:
    if r_code:
        view_mode = st.radio(
            "View mode",
            ["R Code Only", "Side by Side"],
            horizontal=True
        )

        if view_mode == "R Code Only":
            st.code(r_code, language="r")
        else:
            left, right = st.columns(2)
            with left:
                st.subheader("SAS Source")
                st.code(sas_source, language="sas")
            with right:
                st.subheader("Generated R")
                st.code(r_code, language="r")
    else:
        st.info("No R output available.")

with report_tab:
    if report:
        # Parse key metrics from report text
        import re
        parse_conf = re.search(r"Parse Confidence: ([\d.]+)%", report)
        conv_conf  = re.search(r"Conversion Confidence: ([\d.]+)%", report)
        overall    = re.search(r"Overall Confidence: ([\d.]+)%", report)
        risk       = re.search(r"Migration Risk: (\w+)", report)

        if all([parse_conf, conv_conf, overall, risk]):
            conf_cols = st.columns(4)
            conf_cols[0].metric("Parse Confidence",      f"{parse_conf.group(1)}%")
            conf_cols[1].metric("Conversion Confidence", f"{conv_conf.group(1)}%")
            conf_cols[2].metric("Overall Confidence",    f"{overall.group(1)}%")
            risk_val = risk.group(1)
            risk_color = {
                "LOW":      "✅ LOW",
                "MEDIUM":   "⚠️ MEDIUM",
                "HIGH":     "🔴 HIGH",
                "CRITICAL": "🚨 CRITICAL"
            }.get(risk_val, risk_val)
            conf_cols[3].metric("Migration Risk", risk_color)

            st.divider()

            # Visual progress bars for confidence scores
            st.subheader("Confidence Overview")
            parse_val = float(parse_conf.group(1))
            conv_val  = float(conv_conf.group(1))
            overall_val = float(overall.group(1))

            st.write("Parse Confidence")
            st.progress(int(parse_val))

            st.write("Conversion Confidence")
            st.progress(int(conv_val))

            st.write("Overall Confidence")
            st.progress(int(overall_val))

        st.divider()

        if partial_count > 0:
            st.warning(f"⚠️ {partial_count} partial conversion(s) detected — see Partial Support section in report below.")

        st.text(report)

        manual_review_items = todo_lines(r_code)

        with st.expander(f"🔍 Manual Review Required ({len(manual_review_items)} items)"):
            if manual_review_items:
                for item in manual_review_items:
                    st.code(item, language="r")
            else:
                st.success("No manual review items found.")
    else:
        st.info("No migration report available.")

with batch_tab:
    st.subheader("Batch SAS to R Conversion")
    st.caption("Upload multiple SAS files and convert them all at once.")

    batch_files = st.file_uploader(
        "Upload multiple SAS files",
        type=["sas"],
        accept_multiple_files=True,
    )

    if batch_files and st.button("Convert All"):
        progress = st.progress(0)
        results = []
        zip_contents = {}

        for i, sas_file in enumerate(batch_files):
            sas_code = decode_uploaded_file(sas_file)

            try:
                file_ast     = parser.parse(sas_code)
                file_r_code  = generator.generate(file_ast)
                file_report  = report_generator.generate(file_ast, file_r_code, sas_code)

                r_filename   = f"{Path(sas_file.name).stem}.R"
                zip_contents[r_filename] = file_r_code
                zip_contents[f"{Path(sas_file.name).stem}_report.txt"] = file_report

                import re
                risk_match    = re.search(r"Migration Risk: (\w+)", file_report)
                overall_match = re.search(r"Overall Confidence: ([\d.]+)%", file_report)
                parse_match   = re.search(r"Parse Confidence: ([\d.]+)%", file_report)
                conv_match    = re.search(r"Conversion Confidence: ([\d.]+)%", file_report)

                results.append({
                    "File":                  sas_file.name,
                    "Status":                "✅ Success",
                    "Risk":                  risk_match.group(1) if risk_match else "—",
                    "Parse Confidence":      f"{parse_match.group(1)}%" if parse_match else "—",
                    "Conversion Confidence": f"{conv_match.group(1)}%" if conv_match else "—",
                    "Overall Confidence":    f"{overall_match.group(1)}%" if overall_match else "—",
                })

            except Exception as e:
                results.append({
                    "File":                  sas_file.name,
                    "Status":                f"❌ Error: {str(e)}",
                    "Risk":                  "—",
                    "Parse Confidence":      "—",
                    "Conversion Confidence": "—",
                    "Overall Confidence":    "—",
                })

            progress.progress((i + 1) / len(batch_files))

        # Summary metrics
        st.divider()
        successful = sum(1 for r in results if "Success" in r["Status"])
        failed     = len(results) - successful

        summary_cols = st.columns(3)
        summary_cols[0].metric("Total Files",  len(results))
        summary_cols[1].metric("✅ Successful", successful)
        summary_cols[2].metric("❌ Failed",     failed)

        # Results table
        st.subheader("Conversion Results")
        st.table(results)

        # Download all as zip
        import io
        import zipfile
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            for filename, content in zip_contents.items():
                zf.writestr(filename, content)
        zip_buffer.seek(0)

        st.download_button(
            label="⬇️ Download All Converted Files (ZIP)",
            data=zip_buffer,
            file_name="converted_sas_files.zip",
            mime="application/zip",
        )

        # JSON summary
        st.download_button(
            label="⬇️ Download Migration Report (JSON)",
            data=json.dumps(results, indent=2),
            file_name="batch_migration_report.json",
            mime="application/json",
        )

    elif not batch_files:
        st.info("Upload one or more .sas files above to begin batch conversion.")
        # Footer
st.divider()
st.caption(
    "SAS to R Migration Assistant — Rule-based, offline, auditable. "
    "Built with Python + Streamlit. "
    "No AI APIs used."
)