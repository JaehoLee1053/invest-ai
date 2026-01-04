from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ChartArtifact:
    filename: str
    png_bytes: bytes
    caption: str


@dataclass
class Report:
    mode: str
    subject: str
    text: str = ""
    attachments: List[ChartArtifact] = field(default_factory=list)
    output_dir: Optional[str] = None
