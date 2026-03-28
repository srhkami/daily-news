import html
from datetime import datetime

from src import Article


def _e(text: str) -> str:
    """HTML escape"""
    return html.escape(str(text))


def _link(text: str, url: str) -> str:
    return f'<a href="{_e(url)}">{_e(text)}</a>'


def _header_message(
    papers: list[Article],
    news: list[Article],
    blogs: list[Article],
    github: list[Article],
    overview: str,
    date: datetime,
) -> str:
    date_str = date.strftime("%Y-%m-%d")
    total = len(papers) + len(news) + len(blogs) + len(github)

    lines = [
        f"<b>📅 AI 日報 {date_str}</b>",
        "",
        f"今日共整理 <b>{total}</b> 篇內容",
        f"• 📄 論文 {len(papers)} 篇",
        f"• 📢 產品新聞 {len(news)} 則",
        f"• ✍️ 技術部落格 {len(blogs)} 篇",
        f"• ⭐ GitHub 熱門 {len(github)} 個",
        "",
        "<b>今日重點總覽</b>",
        _e(overview),
    ]
    return "\n".join(lines)


def _paper_message(article: Article, idx: int, total: int) -> str:
    authors = ", ".join(article.authors[:3])
    if len(article.authors) > 3:
        authors += " et al."
    cats = " | ".join(article.arxiv_categories[:2])

    lines = [
        f"<b>📄 ArXiv 精選論文 {idx}/{total}</b>",
        "",
        f"<b>{_link(article.title, article.url)}</b>",
        f"<i>{_e(cats)}</i>",
        f"<i>{_e(authors)}</i>",
        "",
        _e(article.summary_zh) if article.summary_zh else _e(article.abstract[:300]),
    ]
    if article.key_points:
        lines.append("")
        lines.append("<b>重點貢獻：</b>")
        for point in article.key_points:
            lines.append(f"• {_e(point)}")
    return "\n".join(lines)


def _news_message(article: Article, idx: int, total: int) -> str:
    icon = "📢" if article.category == "company_news" else "✍️"
    category_label = "產品動態" if article.category == "company_news" else "技術部落格"
    date_str = article.published.strftime("%Y-%m-%d") if article.published else ""

    lines = [
        f"<b>{icon} {category_label} {idx}/{total}</b>",
        "",
        f"<b>{_link(article.title, article.url)}</b>",
        f"<i>{_e(article.source)}{' | ' + date_str if date_str else ''}</i>",
        "",
        _e(article.summary_zh) if article.summary_zh else _e(article.abstract[:300]),
    ]
    return "\n".join(lines)


def _github_message(article: Article, idx: int, total: int) -> str:
    stars_today = f"⭐ +{article.stars_today:,}" if article.stars_today else ""
    lang = f" | {article.language}" if article.language else ""

    lines = [
        f"<b>🔥 GitHub 熱門 AI 專案 {idx}/{total}</b>",
        "",
        f"<b>{_link(article.title, article.url)}</b>",
        f"<i>{stars_today}{lang}</i>",
        "",
        _e(article.summary_zh) if article.summary_zh else _e(article.abstract[:200]),
    ]
    return "\n".join(lines)


def split_long_message(text: str, max_len: int = 4000) -> list[str]:
    if len(text) <= max_len:
        return [text]

    parts = []
    while len(text) > max_len:
        split_at = text.rfind("\n", 0, max_len)
        if split_at == -1:
            split_at = max_len
        parts.append(text[:split_at])
        text = text[split_at:].lstrip("\n")
    if text:
        parts.append(text)
    return parts


def format_messages(
    papers: list[Article],
    news: list[Article],
    blogs: list[Article],
    github: list[Article],
    overview: str,
    date: datetime,
    max_len: int = 4000,
) -> list[str]:
    messages: list[str] = []

    # 封面訊息
    header = _header_message(papers, news, blogs, github, overview, date)
    messages.extend(split_long_message(header, max_len))

    # 論文
    for i, paper in enumerate(papers, 1):
        msg = _paper_message(paper, i, len(papers))
        messages.extend(split_long_message(msg, max_len))

    # 新聞與部落格
    all_news = news + blogs
    for i, article in enumerate(all_news, 1):
        msg = _news_message(article, i, len(all_news))
        messages.extend(split_long_message(msg, max_len))

    # GitHub
    for i, project in enumerate(github, 1):
        msg = _github_message(project, i, len(github))
        messages.extend(split_long_message(msg, max_len))

    return messages
