from __future__ import annotations

import json
import os
from datetime import date
from typing import Dict, List

from src.plugins.llm.base import LLMClient
from src.plugins.sources.news_rss import NewsItem, RssNewsSource


class NewsSummarizer:
    def __init__(self, news_source: RssNewsSource, llm_client: LLMClient):
        self._news_source = news_source
        self._llm_client = llm_client

    def summarize(self, config: Dict[str, object], logger) -> Dict[str, object]:
        date_stamp = date.today().strftime("%Y%m%d")
        data_dir = config.get("app", {}).get("data_dir", "data")
        output_dir = os.path.join(data_dir, "cache", "news_summary")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"{date_stamp}.json")

        items = self._news_source.fetch_items(config, logger)
        if not items:
            summary = {
                "date": date.today().isoformat(),
                "items": [],
                "error": "news_items_unavailable",
            }
            self._write_summary(output_path, summary)
            return summary

        llm_cfg = config.get("llm", {})
        user_template = str(llm_cfg.get("user_prompt_template", "")).strip()
        output_schema = str(llm_cfg.get("output_schema", "")).strip()
        top_n = int(llm_cfg.get("top_n", 8))
        if not user_template or not output_schema:
            summary = {
                "date": date.today().isoformat(),
                "items": [],
                "error": "llm_prompt_template_missing",
            }
            self._write_summary(output_path, summary)
            return summary

        watchlist = config.get("watchlist", [])
        items_payload = self._serialize_items(items)
        prompt = user_template.format(
            date=date.today().isoformat(),
            top_n=top_n,
            watchlist_json=json.dumps(watchlist, ensure_ascii=True),
            items_json=json.dumps(items_payload, ensure_ascii=True),
            output_schema=output_schema,
        )

        response = self._llm_client.generate(prompt, config, logger)
        if response.get("status") != "success":
            error = str(response.get("error", "llm_failed"))
            summary = {
                "date": date.today().isoformat(),
                "items": [],
                "error": error,
            }
            logger.error("News summary failed: %s", error)
            self._write_summary(output_path, summary)
            return summary

        text = str(response.get("text", "")).strip()
        try:
            parsed = json.loads(text)
            if not isinstance(parsed, dict) or "items" not in parsed:
                raise ValueError("invalid_json_shape")
            self._write_summary(output_path, parsed)
            return parsed
        except Exception as exc:  # noqa: BLE001
            summary = {
                "date": date.today().isoformat(),
                "items": [],
                "error": f"invalid_json_output:{exc}",
            }
            logger.error("News summary parse failed: %s", exc)
            self._write_summary(output_path, summary)
            return summary

    def _serialize_items(self, items: List[NewsItem]) -> List[Dict[str, str]]:
        return [
            {
                "title": item.title,
                "url": item.url,
                "published": item.published,
                "summary": item.summary,
                "source": item.source,
            }
            for item in items
        ]

    def _write_summary(self, path: str, summary: Dict[str, object]) -> None:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(summary, handle, ensure_ascii=True, indent=2)
