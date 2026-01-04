from __future__ import annotations

import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional
from urllib.parse import urlparse


@dataclass
class NewsItem:
    title: str
    url: str
    published: str
    summary: str
    source: str


class RssNewsSource:
    def fetch_items(self, config: Dict[str, object], logger) -> List[NewsItem]:
        rss_cfg = config.get("sources", {}).get("rss", {})
        enabled = bool(rss_cfg.get("enabled"))
        urls = rss_cfg.get("urls", [])
        timeout = int(rss_cfg.get("timeout_seconds", 10))

        data_dir = config.get("app", {}).get("data_dir", "data")
        date_stamp = date.today().strftime("%Y%m%d")
        output_dir = os.path.join(data_dir, "cache", "news_raw")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"{date_stamp}.json")

        if not enabled:
            logger.info("RSS fetch skipped: disabled in config")
            self._write_raw(output_path, [], "rss_disabled")
            return []
        if not urls:
            logger.info("RSS fetch skipped: no URLs configured")
            self._write_raw(output_path, [], "rss_urls_missing")
            return []

        items: List[NewsItem] = []
        errors: List[str] = []
        for url in urls:
            try:
                feed_items = self._fetch_feed(url, timeout)
                items.extend(feed_items)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{url}: {exc}")
                logger.error("RSS fetch failed: %s", url)

        error_text = "; ".join(errors) if errors else ""
        self._write_raw(output_path, items, error_text)
        return items

    def _fetch_feed(self, url: str, timeout: int) -> List[NewsItem]:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            raw = resp.read()
        root = ET.fromstring(raw)
        return self._parse_feed(root, url)

    def _parse_feed(self, root: ET.Element, url: str) -> List[NewsItem]:
        root_tag = self._strip_ns(root.tag)
        source_title = self._find_text(root, ["title"]) or urlparse(url).netloc
        if root_tag == "rss":
            channel = self._find_child(root, ["channel"]) or root
            items = channel.findall(".//item")
        elif root_tag == "feed":
            items = root.findall(".//{*}entry")
        else:
            items = root.findall(".//item") or root.findall(".//{*}entry")

        results: List[NewsItem] = []
        for item in items:
            title = self._find_text(item, ["title"]) or ""
            link = self._find_link(item) or ""
            published = self._find_text(item, ["pubDate", "updated", "published"]) or ""
            summary = (
                self._find_text(item, ["description", "summary", "content"])
                or ""
            )
            if not title or not link:
                continue
            results.append(
                NewsItem(
                    title=title.strip(),
                    url=link.strip(),
                    published=published.strip(),
                    summary=summary.strip(),
                    source=source_title.strip(),
                )
            )
        return results

    def _find_link(self, item: ET.Element) -> Optional[str]:
        for child in item:
            if self._strip_ns(child.tag) != "link":
                continue
            href = child.attrib.get("href")
            if href:
                return href
            if child.text:
                return child.text
        return None

    def _find_text(self, element: ET.Element, names: List[str]) -> Optional[str]:
        for child in element:
            if self._strip_ns(child.tag) in names and child.text:
                return child.text
        return None

    def _find_child(self, element: ET.Element, names: List[str]) -> Optional[ET.Element]:
        for child in element:
            if self._strip_ns(child.tag) in names:
                return child
        return None

    def _strip_ns(self, tag: str) -> str:
        return tag.split("}")[-1] if "}" in tag else tag

    def _write_raw(self, path: str, items: List[NewsItem], error: str) -> None:
        payload = {
            "date": date.today().isoformat(),
            "count": len(items),
            "error": error,
            "items": [
                {
                    "title": item.title,
                    "url": item.url,
                    "published": item.published,
                    "summary": item.summary,
                    "source": item.source,
                }
                for item in items
            ],
        }
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=True, indent=2)
