import httpx
from bs4 import BeautifulSoup
from loguru import logger

from src import Article


def fetch_trending(settings: dict) -> list[Article]:
    cfg = settings["github"]
    url = "https://github.com/trending/python?since=daily"
    headers = {"User-Agent": "daily-news-bot/1.0"}

    try:
        with httpx.Client(follow_redirects=True, timeout=20) as client:
            resp = client.get(url, headers=headers)
            resp.raise_for_status()
    except Exception as e:
        logger.warning(f"[GitHub] 抓取失敗: {e}")
        return []

    soup = BeautifulSoup(resp.text, "lxml")
    projects: list[Article] = []

    for repo_row in soup.select("article.Box-row"):
        try:
            name_tag = repo_row.select_one("h2 a")
            if not name_tag:
                continue
            repo_path = name_tag["href"].strip("/")
            repo_url = f"https://github.com/{repo_path}"
            title = repo_path.replace("/", " / ")

            desc_tag = repo_row.select_one("p")
            description = desc_tag.get_text(strip=True) if desc_tag else ""

            stars_today = 0
            stars_tag = repo_row.select_one("span.d-inline-block.float-sm-right")
            if stars_tag:
                text = stars_tag.get_text(strip=True).replace(",", "").replace(" stars today", "").strip()
                try:
                    stars_today = int(text)
                except ValueError:
                    pass

            total_stars = 0
            for star_tag in repo_row.select("a[href*='/stargazers']"):
                text = star_tag.get_text(strip=True).replace(",", "").strip()
                try:
                    total_stars = int(text)
                    break
                except ValueError:
                    pass

            lang_tag = repo_row.select_one("span[itemprop='programmingLanguage']")
            language = lang_tag.get_text(strip=True) if lang_tag else ""

            projects.append(Article(
                title=title,
                url=repo_url,
                source="GitHub Trending",
                category="github",
                abstract=description,
                stars_today=stars_today,
                total_stars=total_stars,
                language=language,
            ))
        except Exception as e:
            logger.debug(f"[GitHub] 解析單筆失敗: {e}")
            continue

    logger.info(f"[GitHub] 抓取 {len(projects)} 個專案")

    # AI 相關性過濾
    ai_keywords = [kw.lower() for kw in cfg.get("ai_keywords", [])]
    min_stars = cfg.get("min_stars_today", 0)

    filtered = [
        p for p in projects
        if stars_today >= min_stars or any(
            kw in (p.title + " " + p.abstract).lower() for kw in ai_keywords
        )
    ]

    # 確保一定是 AI 相關
    ai_related = [
        p for p in filtered
        if any(kw in (p.title + " " + p.abstract).lower() for kw in ai_keywords)
    ]

    result = ai_related[: cfg["max_projects"]]
    logger.info(f"[GitHub] 過濾後保留 {len(result)} 個 AI 專案")
    return result
