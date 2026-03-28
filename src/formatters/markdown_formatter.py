from datetime import datetime
from pathlib import Path

from loguru import logger

from src import Article


def _format_paper(article: Article, idx: int) -> str:
    authors = ", ".join(article.authors[:3])
    if len(article.authors) > 3:
        authors += " et al."
    cats = " | ".join(article.arxiv_categories[:3])
    date_str = article.published.strftime("%Y-%m-%d") if article.published else "N/A"

    lines = [
        f"### {idx}. [{article.title}]({article.url})",
        f"**分類**: {cats} | **作者**: {authors} | **提交**: {date_str}",
        "",
        f"**中文摘要**: {article.summary_zh}" if article.summary_zh else "",
        "",
    ]
    if article.key_points:
        lines.append("**重點貢獻**:")
        for point in article.key_points:
            lines.append(f"- {point}")
        lines.append("")
    lines.append("---")
    lines.append("")
    return "\n".join(l for l in lines)


def _format_news(article: Article, idx: int) -> str:
    date_str = article.published.strftime("%Y-%m-%d") if article.published else ""
    date_info = f" | **日期**: {date_str}" if date_str else ""

    lines = [
        f"### {idx}. [{article.title}]({article.url})",
        f"**來源**: {article.source}{date_info}",
        "",
        article.summary_zh or article.abstract[:200],
        "",
        "---",
        "",
    ]
    return "\n".join(lines)


def _format_github(article: Article, idx: int) -> str:
    stars_today = f"⭐ +{article.stars_today:,}" if article.stars_today else ""
    total = f"| **總 Star**: {article.total_stars:,}" if article.total_stars else ""
    lang = f"**語言**: {article.language} | " if article.language else ""

    lines = [
        f"### {idx}. [{article.title}]({article.url})",
        f"{lang}**今日 Star**: {stars_today} {total}".strip(" |"),
        "",
        article.summary_zh or article.abstract,
        "",
        "---",
        "",
    ]
    return "\n".join(lines)


def generate_markdown(
    papers: list[Article],
    news: list[Article],
    blogs: list[Article],
    github: list[Article],
    overview: str,
    date: datetime,
) -> str:
    date_str = date.strftime("%Y-%m-%d")
    total = len(papers) + len(news) + len(blogs) + len(github)

    sections = [
        f"# AI 日報 — {date_str}",
        "",
        f"> 今日共整理 **{total}** 篇內容：論文 {len(papers)} 篇、產品新聞 {len(news)} 則、技術部落格 {len(blogs)} 篇、GitHub 熱門 {len(github)} 個",
        "",
        "---",
        "",
        "## 今日重點總覽",
        "",
        overview,
        "",
        "---",
        "",
    ]

    if papers:
        sections += ["## 一、ArXiv 精選論文", ""]
        for i, p in enumerate(papers, 1):
            sections.append(_format_paper(p, i))

    all_news = news + blogs
    if all_news:
        sections += ["## 二、產品動態與技術部落格", ""]
        for i, n in enumerate(all_news, 1):
            sections.append(_format_news(n, i))

    if github:
        sections += ["## 三、GitHub 熱門 AI 專案", ""]
        for i, g in enumerate(github, 1):
            sections.append(_format_github(g, i))

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M CST")
    sections += [
        f"*本日報由 AI 自動生成 | 使用 Gemini 摘要 | 生成時間: {now_str}*",
    ]

    return "\n".join(sections)


def save_markdown(content: str, date: datetime, base_dir: str = "output") -> Path:
    date_str = date.strftime("%Y-%m-%d")
    output_dir = Path(base_dir) / date_str
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "daily_news.md"
    output_path.write_text(content, encoding="utf-8")
    logger.info(f"[Markdown] 已儲存至 {output_path}")
    return output_path
