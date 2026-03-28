from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Article:
    title: str
    url: str
    source: str
    category: str  # "arxiv" | "company_news" | "tech_blog" | "github"
    published: Optional[datetime] = None
    abstract: str = ""
    authors: list[str] = field(default_factory=list)
    institution: str = ""
    arxiv_id: str = ""
    arxiv_categories: list[str] = field(default_factory=list)
    stars_today: int = 0
    total_stars: int = 0
    language: str = ""
    summary_zh: str = ""
    key_points: list[str] = field(default_factory=list)
