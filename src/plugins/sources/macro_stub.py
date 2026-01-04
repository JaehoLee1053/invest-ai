from __future__ import annotations

import csv
import os
from typing import Dict, List

from src.core.config_loader import load_config
from src.core.errors import PipelineError
from src.plugins.sources.base import IndicatorSeries, MacroSource


class MacroStubSource(MacroSource):
    def __init__(self, csv_dir: str | None = None, config_dir: str = "config"):
        if csv_dir is None:
            config = load_config(config_dir)
            csv_dir = config.get("app", {}).get("macro_csv_dir")
        if not csv_dir:
            raise PipelineError("Missing app.macro_csv_dir in config")
        self._csv_dir = csv_dir

    def load_series(self, indicator: Dict[str, str]) -> IndicatorSeries:
        filename = indicator.get("csv")
        if not filename:
            raise PipelineError("Indicator missing csv filename")
        path = os.path.join(self._csv_dir, filename)
        if not os.path.exists(path):
            raise PipelineError(f"Missing macro CSV: {path}")

        dates: List[str] = []
        values: List[float] = []
        with open(path, "r", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                date_value = row.get("date")
                value = row.get("value")
                if date_value is None or value is None:
                    raise PipelineError(f"Invalid row in CSV: {path}")
                dates.append(date_value)
                values.append(float(value))
        if not dates:
            raise PipelineError(f"No data in CSV: {path}")
        key = indicator.get("key", filename)
        name = indicator.get("name", key)
        return IndicatorSeries(key=key, name=name, dates=dates, values=values)
