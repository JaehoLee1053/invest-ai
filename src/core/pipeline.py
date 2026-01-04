from __future__ import annotations

from typing import Any, Dict

from src.core.errors import PipelineError
from src.domain.models import Report
from src.plugins.report.am_builder import build_am_report


def run_pipeline(config: Dict[str, Any], mode: str, logger, deps: Dict[str, Any]) -> Report:
    if mode not in {"am", "pm"}:
        raise PipelineError(f"Invalid mode: {mode}")

    logger.info("Pipeline start")
    report_title = config.get("report", {}).get("title", "Report")
    if mode == "am":
        report = build_am_report(
            config,
            deps["macro_source"],
            deps["chart_renderer"],
            deps["news_summarizer"],
            logger,
        )
        logger.info("Generated charts: %s", len(report.attachments))
        if report.output_dir:
            logger.info("Charts directory: %s", report.output_dir)
        deps["notifier"].send(report, config, logger)
    else:
        report = Report(mode=mode, subject=report_title, text="", attachments=[])
    logger.info("Pipeline done")
    return report
