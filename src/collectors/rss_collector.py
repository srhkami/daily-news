import asyncio
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

import feedparser
import httpx
from loguru import logger

from src import Article


async def _fetch_feed(client: httpx.AsyncClient, source: dict, timeout: int) -> list[Article]:
    try:
        resp = await client.get(source["url"], timeout=timeout)
        resp.raise_for_status()
        feed = feedparser.parse(resp.text)
        articles = []
        for entry in feed.entries:
            published = None
            for field in ["published", "updated"]:
                raw = entry.get(field)
                if raw:
                    try:
                        published = parsedate_to_datetime(raw)
                        if published.tzinfo is None:
                            published = published.replace(tzinfo=timezone.utc)
                    except Exception:
                        pass
                    break

            articles.append(Article(
                title=entry.get("title", "").strip(),
                url=entry.get("link", ""),
                source=source["name"],
                category=source["category"],
                published=published,
                abstract=entry.get("summary", "").strip(),
            ))
        logger.debug(f"[RSS] {source['name']}: {len(articles)} 篇")
        return articles
    except Exception as e:
        logger.warning(f"[RSS] {source['name']} 抓取失敗: {e}")
        return []


async def _fetch_all(sources: list[dict], timeout: int, concurrency: int) -> list[Article]:
    semaphore = asyncio.Semaphore(concurrency)

    async def guarded(client, source):
        async with semaphore:
            return await _fetch_feed(client, source, timeout)

    async with httpx.AsyncClient(follow_redirects=True, headers={"User-Agent": "daily-news-bot/1.0"}) as client:
        tasks = [guarded(client, s) for s in sources]
        results = await asyncio.gather(*tasks)

    all_articles = []
    for batch in results:
        all_articles.extend(batch)
    return all_articles


def fetch_articles(sources_cfg: dict, settings: dict) -> list[Article]:
    cfg = settings["rss"]
    cutoff = datetime.now(timezone.utc) - timedelta(hours=cfg["lookback_hours"])

    all_sources = []
    for group in sources_cfg["rss_sources"].values():
        all_sources.extend(group)

    raw = asyncio.run(_fetch_all(all_sources, cfg["request_timeout"], cfg["concurrent_requests"]))
    logger.info(f"[RSS] 抓取 {len(raw)} 篇原始文章")

    # 時間過濾
    filtered = [
        a for a in raw
        if a.published is None or a.published >= cutoff
    ]

    # 每來源限制
    per_source: dict[str, list[Article]] = {}
    for a in filtered:
        per_source.setdefault(a.source, []).append(a)

    selected: list[Article] = []
    for source_articles in per_source.values():
        source_articles.sort(key=lambda a: a.published or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        selected.extend(source_articles[: cfg["max_articles_per_source"]])

    selected.sort(key=lambda a: a.published or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    result = selected[: cfg["max_articles_total"]]
    logger.info(f"[RSS] 過濾後保留 {len(result)} 篇")
    return result
