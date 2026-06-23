from pathlib import Path
import json


class BatchConverter:

    def __init__(self, parser, generator, report_generator):
        self.parser = parser
        self.generator = generator
        self.report_generator = report_generator

    def convert_folder(
        self,
        input_folder,
        output_folder,
        recursive=False
    ):
        input_path = Path(input_folder)
        output_path = Path(output_folder)
        output_path.mkdir(
            parents=True,
            exist_ok=True
        )

        pattern = "**/*.sas" if recursive else "*.sas"
        sas_files = list(input_path.glob(pattern))

        if not sas_files:
            return {
                "status": "no_files",
                "message": f"No .sas files found in {input_folder}",
                "results": []
            }

        results = []

        for sas_file in sas_files:
            result = self._convert_single(
                sas_file,
                output_path
            )
            results.append(result)

        summary = self._generate_batch_summary(results)
        summary_path = output_path / "batch_migration_report.json"
        summary_path.write_text(
            json.dumps(summary, indent=2),
            encoding="utf-8"
        )

        return summary

    def _convert_single(self, sas_file, output_path):
        try:
            sas_code = sas_file.read_text(
                encoding="utf-8",
                errors="replace"
            )
            ast = self.parser.parse(sas_code)
            r_code = self.generator.generate(ast)
            report = self.report_generator.generate(
                ast,
                r_code,
                sas_code
            )

            r_file = output_path / (sas_file.stem + ".R")
            r_file.write_text(
                r_code,
                encoding="utf-8"
            )

            report_file = output_path / (sas_file.stem + "_report.txt")
            report_file.write_text(
                report,
                encoding="utf-8"
            )

            return {
                "file": str(sas_file),
                "status": "success",
                "r_file": str(r_file),
                "report": str(report_file),
                "summary": self._extract_metrics(report)
            }

        except Exception as exc:
            return {
                "file": str(sas_file),
                "status": "error",
                "error": str(exc)
            }

    def _extract_metrics(self, report_text):
        metrics = {}

        for line in report_text.splitlines():
            if "Parse Confidence:" in line:
                metrics["parse_confidence"] = line.split(":")[-1].strip()
            elif "Conversion Confidence:" in line:
                metrics["conversion_confidence"] = line.split(":")[-1].strip()
            elif "Overall Confidence:" in line:
                metrics["overall_confidence"] = line.split(":")[-1].strip()
            elif "Migration Risk:" in line:
                metrics["migration_risk"] = line.split(":")[-1].strip()

        return metrics

    def _generate_batch_summary(self, results):
        successful = [
            result
            for result in results
            if result["status"] == "success"
        ]
        failed = [
            result
            for result in results
            if result["status"] == "error"
        ]

        risk_counts = {
            "LOW": 0,
            "MEDIUM": 0,
            "HIGH": 0,
            "CRITICAL": 0
        }

        for result in successful:
            risk = result.get(
                "summary",
                {}
            ).get(
                "migration_risk",
                ""
            )

            if risk in risk_counts:
                risk_counts[risk] += 1

        return {
            "total_files": len(results),
            "successful": len(successful),
            "failed": len(failed),
            "risk_distribution": risk_counts,
            "files": results
        }
