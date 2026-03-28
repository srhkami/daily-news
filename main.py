import sys
from datetime import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv
from loguru import logger

load_dotenv()


def load_config() -> tuple[dict, dict]:
    settings = yaml.safe_load(Path("config/settings.yaml").read_text())
    sources = yaml.safe_load(Path("config/sources.yaml").read_text())
    return settings, sources


def setup_logging(settings: dict) -> None:
    log_cfg = settings.get("logging", {})
    logger.remove()
    logger.add(sys.stderr, level=log_cfg.get("level", "INFO"), colorize=True)
    log_file = log_cfg.get("file", "logs/app.log")
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    logger.add(log_file, level=log_cfg.get("level", "INFO"), rotation="10 MB", retention=5)


def main() -> None:
    settings, sources = load_config()
    setup_logging(settings)
    today = datetime.now()
    logger.info(f"=== 開始執行每日 AI 新知整理 ({today.strftime('%Y-%m-%d')}) ===")

    # 1. 抓取資料
    from src.collectors import arxiv_collector, rss_collector, github_collector
    from src.processors.content_filter import (
        load_seen_cache, save_seen_cache, deduplicate, filter_seen, update_cache
    )
    from src.processors.gemini_summarizer import summarize_all
    from src.formatters.markdown_formatter import generate_markdown, save_markdown
    from src.formatters.telegram_formatter import format_messages
    from src.senders.telegram_sender import TelegramSender

    raw_papers = arxiv_collector.fetch_papers(settings)
    raw_rss = rss_collector.fetch_articles(sources, settings)
    raw_github = github_collector.fetch_trending(settings)

    # 2. 過濾
    cache = load_seen_cache()
    seen_ids = {a.split("/")[-1] for a in cache.keys() if "arxiv" in a}

    papers = arxiv_collector.filter_papers(raw_papers, settings, seen_ids)

    raw_rss = deduplicate(filter_seen(raw_rss, cache))
    news = [a for a in raw_rss if a.category == "company_news"]
    blogs = [a for a in raw_rss if a.category == "tech_blog"]
    github = deduplicate(raw_github)

    all_articles = papers + news + blogs + github
    if not all_articles:
        logger.warning("今日沒有新文章，結束執行")
        return

    logger.info(f"精選：論文 {len(papers)}、新聞 {len(news)}、部落格 {len(blogs)}、GitHub {len(github)}")

    # 3. Gemini 摘要
    all_articles, overview = summarize_all(all_articles, settings)

    # 重新分類（摘要後物件已更新）
    papers_done = [a for a in all_articles if a.category == "arxiv"]
    news_done = [a for a in all_articles if a.category == "company_news"]
    blogs_done = [a for a in all_articles if a.category == "tech_blog"]
    github_done = [a for a in all_articles if a.category == "github"]

    # 4. 生成 Markdown
    md_content = generate_markdown(papers_done, news_done, blogs_done, github_done, overview, today)
    md_path = save_markdown(md_content, today, settings["output"]["base_dir"])

    # 5. 更新快取
    cache = update_cache(all_articles, cache)
    save_seen_cache(cache)

    # 6. 發送 Telegram
    messages = format_messages(
        papers_done, news_done, blogs_done, github_done, overview, today,
        settings["telegram"]["max_message_length"],
    )
    sender = TelegramSender(settings)
    sender.send_all(messages, md_path)

    logger.info("=== 每日任務完成 ===")


if __name__ == "__main__":
    main()
