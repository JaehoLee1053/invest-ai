import os

from src.core.logger import setup_logger
from src.plugins.charts.png_renderer import PngRenderer
from src.plugins.llm.openai_client import OpenAIClient
from src.plugins.nlp.news_summarizer import NewsSummarizer
from src.plugins.notify.email_notifier import EmailNotifier
from src.plugins.sources.macro_stub import MacroStubSource
from src.plugins.sources.news_rss import RssNewsSource


def bootstrap(config: dict):
    data_dir = config.get("app", {}).get("data_dir", "data")
    macro_csv_dir = config.get("app", {}).get("macro_csv_dir")
    charts_dir = os.path.join(data_dir, "charts")
    cache_dir = os.path.join(data_dir, "cache")
    for path in [
        data_dir,
        charts_dir,
        cache_dir,
        macro_csv_dir,
        os.path.join(cache_dir, "news_raw"),
        os.path.join(cache_dir, "news_summary"),
    ]:
        if path:
            os.makedirs(path, exist_ok=True)

    log_level = config.get("logging", {}).get("level", "INFO")
    logger = setup_logger(level=log_level)

    macro_source = MacroStubSource()
    chart_renderer = PngRenderer()
    notifier = EmailNotifier()
    news_source = RssNewsSource()
    llm_client = OpenAIClient()
    news_summarizer = NewsSummarizer(news_source, llm_client)
    return {
        "logger": logger,
        "macro_source": macro_source,
        "chart_renderer": chart_renderer,
        "notifier": notifier,
        "news_summarizer": news_summarizer,
    }
