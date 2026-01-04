from __future__ import annotations

from io import BytesIO
from typing import List

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from src.plugins.charts.base import ChartRenderer


class PngRenderer(ChartRenderer):
    def render(self, dates: List[str], values: List[float], title: str) -> bytes:
        fig, ax = plt.subplots(figsize=(6, 3))
        ax.plot(range(len(values)), values, color="#1f77b4", linewidth=1.6)
        ax.set_title(title)
        ax.grid(True, alpha=0.2)
        ax.set_xlabel("Date")
        ax.set_ylabel("Value")
        fig.tight_layout()
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=120)
        plt.close(fig)
        return buffer.getvalue()
