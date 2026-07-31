from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from crawler.adapters.base import ProductObservation
from crawler.quality.publication_rules import publication_assessment


class ObservationPublisher:
    def __init__(self, output: Path) -> None:
        self.output = output

    def publish(self, observation: ProductObservation) -> str:
        assessment = publication_assessment(observation)
        state = "published" if assessment.state == "draft" else "queued_for_review"
        record = {"state": state, "quality": asdict(assessment), "observation": asdict(observation)}
        self.output.parent.mkdir(parents=True, exist_ok=True)
        with self.output.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        return state
