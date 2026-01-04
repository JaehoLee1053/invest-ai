from __future__ import annotations

import os
from datetime import date
from typing import Any, Dict, List, Tuple

import yaml

from src.core.errors import ConfigError, PipelineError
from src.domain.models import ChartArtifact, Report
from src.plugins.charts.base import ChartRenderer
from src.plugins.nlp.news_summarizer import NewsSummarizer
from src.plugins.sources.base import MacroSource


def _load_indicators(config_dir: str = "config") -> Dict[str, Any]:
    path = os.path.join(config_dir, "indicators.yaml")
    if not os.path.exists(path):
        raise ConfigError(f"Missing config file: {path}")
    with open(path, "r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ConfigError("Indicators config must be a mapping")
    return data


def _normalize_periods(periods: Dict[str, Any]) -> Dict[str, int]:
    normalized: Dict[str, int] = {}
    for key, value in periods.items():
        try:
            normalized[key] = int(value)
        except (TypeError, ValueError) as exc:
            raise ConfigError(f"Invalid period value for {key}: {value}") from exc
    return normalized


def _calculate_change(values: List[float]) -> float:
    if len(values) < 2:
        return 0.0
    prev_value = values[-2]
    last_value = values[-1]
    if prev_value == 0:
        return 0.0
    return ((last_value - prev_value) / abs(prev_value)) * 100


def build_am_report(
    config: Dict[str, Any],
    macro_source: MacroSource,
    chart_renderer: ChartRenderer,
    news_summarizer: NewsSummarizer,
    logger,
) -> Report:
    indicator_config = _load_indicators()
    indicators = indicator_config.get("indicators", [])
    periods = _normalize_periods(indicator_config.get("periods", {}))

    if not indicators:
        raise PipelineError("No indicators configured")
    if not periods:
        raise PipelineError("No periods configured")

    data_dir = config.get("app", {}).get("data_dir")
    if not data_dir:
        raise PipelineError("Missing app.data_dir in config")

    date_stamp = date.today().strftime("%Y%m%d")
    output_dir = os.path.join(data_dir, "charts", date_stamp)
    os.makedirs(output_dir, exist_ok=True)

    artifacts: List[ChartArtifact] = []
    changes: List[Tuple[str, float]] = []

    for indicator in indicators:
        key = indicator.get("key")
        if not key:
            raise PipelineError("Indicator missing key")
        series = macro_source.load_series(indicator)
        changes.append((series.name, _calculate_change(series.values)))

        for period_key, window in periods.items():
            window = max(window, 1)
            if len(series.values) < window:
                raise PipelineError(f"Not enough data for {key} {period_key}")
            slice_dates = series.dates[-window:]
            slice_values = series.values[-window:]
            filename = f"{key}_{period_key}.png"
            output_path = os.path.join(output_dir, filename)
            caption = f"{series.name} ({period_key})"
            png_bytes = chart_renderer.render(slice_dates, slice_values, caption)
            with open(output_path, "wb") as handle:
                handle.write(png_bytes)
            artifacts.append(ChartArtifact(filename=filename, png_bytes=png_bytes, caption=caption))

    summary_lines = [
        f"AM Report {date_stamp}",
        f"Indicators: {len(indicators)}",
        f"Charts: {len(artifacts)}",
    ]
    for name, change in changes:
        summary_lines.append(f"{name}: {change:+.2f}%")
    news_summary = news_summarizer.summarize(config, logger)
    report_text = "\n".join(summary_lines + _format_news_section(news_summary))
    logger.info(report_text)

    title = config.get("report", {}).get("title", "AM Report")
    subject = f"{title} {date_stamp}"
    return Report(
        mode="am",
        subject=subject,
        text=report_text,
        attachments=artifacts,
        output_dir=output_dir,
    )


def _format_news_section(summary: Dict[str, Any]) -> List[str]:
    lines = ["", "Top issues"]
    items = summary.get("items", [])
    error = summary.get("error")
    if error:
        lines.append(f"News summary unavailable: {error}")
        return lines
    if not items:
        lines.append("News summary unavailable: empty_items")
        return lines
    for idx, item in enumerate(items, start=1):
        title = str(item.get("title", "")).strip()
        source = str(item.get("source", "")).strip()
        url = str(item.get("url", "")).strip()
        category = str(item.get("category", "")).strip()
        tickers = item.get("relevance_tickers", []) or []
        bullets = item.get("summary_bullets", []) or []
        ticker_text = ", ".join(tickers) if tickers else "n/a"
        lines.append(f"{idx}. {title} [{source}] ({category})")
        lines.append(f"   Tickers: {ticker_text}")
        if bullets:
            for bullet in bullets:
                lines.append(f"   - {bullet}")
        if url:
            lines.append(f"   {url}")
    return lines
