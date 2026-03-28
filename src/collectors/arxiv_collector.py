import arxiv
from datetime import datetime, timezone, timedelta
from loguru import logger
from src import Article


def fetch_papers(settings: dict) -> list[Article]:
    cfg = settings["arxiv"]
    cutoff = datetime.now(timezone.utc) - timedelta(hours=cfg["lookback_hours"])
    categories = cfg["categories"]
    query = " OR ".join(f"cat:{c}" for c in categories)

    client = arxiv.Client(page_size=100, num_retries=3, delay_seconds=3)
    search = arxiv.Search(
        query=query,
        max_results=cfg["max_results_per_query"],
        sort_by=arxiv.SortCriterion.SubmittedDate,
        sort_order=arxiv.SortOrder.Descending,
    )

    raw: list[Article] = []
    try:
        for result in client.results(search):
            if result.published < cutoff:
                break
            raw.append(
                Article(
                    title=result.title,
                    url=result.entry_id,
                    source="ArXiv",
                    category="arxiv",
                    published=result.published,
                    abstract=result.summary.replace("\n", " "),
                    authors=[str(a) for a in result.authors[:5]],
                    arxiv_id=result.get_short_id(),
                    arxiv_categories=result.categories,
                )
            )
    except Exception as e:
        logger.warning(f"ArXiv 抓取異常: {e}")

    logger.info(f"[ArXiv] 抓取 {len(raw)} 篇原始論文")
    return raw


def _score(article: Article, cfg: dict) -> float:
    text = (article.title + " " + article.abstract).lower()
    score = 0.0

    for kw in cfg.get("whitelist_keywords", []):
        if kw in text:
            score += 1.5
            break

    for inst in cfg.get("top_institutions", []):
        combined = " ".join(article.authors).lower()
        if inst in combined or inst in article.abstract.lower():
            score += 3.0
            break

    if len(article.abstract) > 200:
        score += 1.0
    if len(article.abstract) < 100:
        score -= 3.0

    for marker in ["outperform", "state-of-the-art", "sota", "%", "accuracy", "benchmark"]:
        if marker in article.abstract.lower():
            score += 2.0
            break

    high_cats = {"cs.CL": 2, "cs.LG": 1.5, "cs.AI": 1, "cs.CV": 1}
    for cat, bonus in high_cats.items():
        if cat in article.arxiv_categories:
            score += bonus
            break

    if len(article.arxiv_categories) >= 3:
        score += 1.0

    return score


def filter_papers(raw: list[Article], settings: dict, seen_ids: set[str]) -> list[Article]:
    cfg = settings["arxiv"]

    # 快取過濾
    papers = [a for a in raw if a.arxiv_id not in seen_ids]

    # 關鍵字白名單（至少命中一個）
    whitelist = [kw.lower() for kw in cfg.get("whitelist_keywords", [])]
    if whitelist:
        papers = [
            a for a in papers
            if any(kw in (a.title + " " + a.abstract).lower() for kw in whitelist)
        ]

    # 品質評分排序
    papers.sort(key=lambda a: _score(a, cfg), reverse=True)

    # 多樣性選擇（每子領域上限）
    buckets = {"NLP": [], "CV": [], "Efficiency": [], "Other": []}
    limits = {"NLP": 3, "CV": 2, "Efficiency": 2, "Other": 2}

    def classify(a: Article) -> str:
        cats = set(a.arxiv_categories)
        if "cs.CL" in cats:
            return "NLP"
        if "cs.CV" in cats:
            return "CV"
        text = (a.title + " " + a.abstract).lower()
        if any(kw in text for kw in ["efficient", "pruning", "quantiz", "distill", "compress"]):
            return "Efficiency"
        return "Other"

    selected: list[Article] = []
    for paper in papers:
        bucket = classify(paper)
        if len(buckets[bucket]) < limits[bucket] and len(selected) < cfg["max_papers_final"]:
            buckets[bucket].append(paper)
            selected.append(paper)
        if len(selected) >= cfg["max_papers_final"]:
            break

    logger.info(f"[ArXiv] 過濾後保留 {len(selected)} 篇")
    return selected
