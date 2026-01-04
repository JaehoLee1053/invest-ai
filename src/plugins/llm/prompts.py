from __future__ import annotations

from typing import Iterable, Tuple


def build_summary_prompt(changes: Iterable[Tuple[str, float]]) -> str:
    lines = ["Indicator percentage changes (latest vs prior):"]
    for name, pct in changes:
        lines.append(f"- {name}: {pct:+.2f}%")
    return "\n".join(lines)
