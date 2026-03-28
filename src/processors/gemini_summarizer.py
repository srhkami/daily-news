import os
import time

from google import genai
from google.genai import types
from loguru import logger

from src import Article


def _init_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY", "")
    return genai.Client(api_key=api_key)


def _generate(client: genai.Client, model: str, prompt: str, temperature: float) -> str:
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=1024,
        ),
    )
    return response.text.strip()


def _summarize_paper(client: genai.Client, model: str, temperature: float, article: Article) -> tuple[str, list[str]]:
    prompt = f"""你是一位 AI 研究助理，請為以下學術論文提供繁體中文摘要。

標題：{article.title}
作者：{", ".join(article.authors)}
摘要（英文）：{article.abstract[:1500]}

請以繁體中文回覆，格式如下（不要加額外說明）：
【中文摘要】
用 2-3 句話說明這篇論文的核心貢獻與方法。

【重點貢獻】
• 第一點
• 第二點
• 第三點（若有）"""

    try:
        text = _generate(client, model, prompt, temperature)
        summary = ""
        points = []
        if "【中文摘要】" in text:
            parts = text.split("【重點貢獻】")
            summary = parts[0].replace("【中文摘要】", "").strip()
            if len(parts) > 1:
                for line in parts[1].strip().splitlines():
                    line = line.strip().lstrip("•").strip()
                    if line:
                        points.append(line)
        else:
            summary = text
        return summary, points[:3]
    except Exception as e:
        logger.warning(f"[Gemini] 論文摘要失敗 ({article.title[:40]}): {e}")
        return "", []


def _summarize_article(client: genai.Client, model: str, temperature: float, article: Article) -> str:
    prompt = f"""你是一位 AI 科技記者，請為以下文章提供繁體中文摘要。

標題：{article.title}
來源：{article.source}
內容摘要（英文）：{article.abstract[:1000]}

請用繁體中文，2-3 句話說明這篇文章的重點及其對 AI 領域的意義。直接輸出摘要，不要加任何前置說明。"""

    try:
        return _generate(client, model, prompt, temperature)
    except Exception as e:
        logger.warning(f"[Gemini] 文章摘要失敗 ({article.title[:40]}): {e}")
        return ""


def _summarize_github(client: genai.Client, model: str, temperature: float, article: Article) -> str:
    prompt = f"""請為以下 GitHub 專案提供繁體中文說明。

專案名稱：{article.title}
專案描述（英文）：{article.abstract}

請用繁體中文，1-2 句話說明這個專案是什麼、有什麼用途。直接輸出說明，不要加任何前置說明。"""

    try:
        return _generate(client, model, prompt, temperature)
    except Exception as e:
        logger.warning(f"[Gemini] GitHub 摘要失敗 ({article.title[:40]}): {e}")
        return article.abstract


def _generate_overview(client: genai.Client, model: str, temperature: float, all_articles: list[Article]) -> str:
    titles = "\n".join(f"- {a.title}" for a in all_articles[:20])
    prompt = f"""你是 AI 領域的資深分析師，根據以下今日 AI 新知標題，用繁體中文寫一段 3-5 句的今日重點總覽，
說明今天 AI 領域最值得關注的趨勢與發展方向。語氣專業但易讀。

今日標題列表：
{titles}

直接輸出總覽段落，不要加標題或前置說明。"""

    try:
        return _generate(client, model, prompt, temperature)
    except Exception as e:
        logger.warning(f"[Gemini] 總覽生成失敗: {e}")
        return "今日 AI 領域有多項重要進展，涵蓋大型語言模型、多模態技術及效率優化等方向。"


def summarize_all(articles: list[Article], settings: dict) -> tuple[list[Article], str]:
    client = _init_client()
    model = settings["gemini"]["model"]
    temperature = settings["gemini"]["temperature"]
    batch_size = settings["gemini"]["batch_size"]
    delay = settings["gemini"]["rate_limit_delay"]

    logger.info(f"[Gemini] 開始摘要 {len(articles)} 篇內容...")

    for i, article in enumerate(articles):
        if i > 0 and i % batch_size == 0:
            time.sleep(delay)

        if article.category == "arxiv":
            summary, points = _summarize_paper(client, model, temperature, article)
            article.summary_zh = summary
            article.key_points = points
        elif article.category == "github":
            article.summary_zh = _summarize_github(client, model, temperature, article)
        else:
            article.summary_zh = _summarize_article(client, model, temperature, article)

        logger.debug(f"[Gemini] ({i+1}/{len(articles)}) {article.title[:50]}")

    overview = _generate_overview(client, model, temperature, articles)
    logger.info("[Gemini] 摘要完成")
    return articles, overview
