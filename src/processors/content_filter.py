import json
from pathlib import Path

from loguru import logger
from rapidfuzz import fuzz

from src import Article

CACHE_PATH = Path("cache/seen_articles.json")


def load_seen_cache() -> dict:
    if CACHE_PATH.exists():
        try:
            return json.loads(CACHE_PATH.read_text())
        except Exception:
            pass
    return {}


def save_seen_cache(cache: dict) -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2))


def deduplicate(articles: list[Article]) -> list[Article]:
    unique: list[Article] = []
    for candidate in articles:
        is_dup = any(
            fuzz.ratio(candidate.title.lower(), existing.title.lower()) > 85
            for existing in unique
        )
        if not is_dup:
            unique.append(candidate)
    removed = len(articles) - len(unique)
    if removed:
        logger.debug(f"[Filter] 去重移除 {removed} 篇")
    return unique


def filter_seen(articles: list[Article], cache: dict) -> list[Article]:
    seen_urls = set(cache.keys())
    return [a for a in articles if a.url not in seen_urls]


def update_cache(articles: list[Article], cache: dict) -> dict:
    from datetime import datetime
    for a in articles:
        cache[a.url] = datetime.now().isoformat()
    # 保留最近 500 筆
    if len(cache) > 500:
        keys = list(cache.keys())
        for k in keys[:-500]:
            del cache[k]
    return cache
