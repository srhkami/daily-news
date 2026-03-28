# daily-news — AI 日報自動整理系統

每天自動抓取 AI 最新資訊，透過 Gemini API 生成繁體中文摘要，彙整成 Markdown 日報並發送到 Telegram。

## 執行方式

```bash
# 單次執行（手動測試）
uv run python main.py

# 查看當日輸出
cat output/$(date +%Y-%m-%d)/daily_news.md
```

## 必要環境變數（.env）

| 變數 | 說明 |
|------|------|
| `GEMINI_API_KEY` | Google AI Studio API Key |
| `TELEGRAM_BOT_TOKEN` | Telegram Bot Token（從 @BotFather 取得） |
| `TELEGRAM_CHANNEL_ID` | Telegram 頻道 ID 或 `@頻道名稱` |
| `GITHUB_TOKEN` | （可選）提高 GitHub API 速率限制 |

## 專案架構

```
src/
├── collectors/       # 資料抓取
│   ├── arxiv_collector.py    # ArXiv 論文（五層過濾，~400 篇 → 8 篇）
│   ├── rss_collector.py      # RSS Feeds（非同步並行）
│   └── github_collector.py   # GitHub Trending 爬蟲
├── processors/
│   ├── gemini_summarizer.py  # Gemini API 批次摘要
│   └── content_filter.py     # 去重 + seen_articles.json 快取
├── formatters/
│   ├── markdown_formatter.py # 生成 Markdown 日報
│   └── telegram_formatter.py # HTML 格式 + 自動分段（≤4000 字元）
└── senders/
    └── telegram_sender.py    # 發送訊息 + 附送 .md 檔案
```

## 設定檔

- `config/settings.yaml` — 排程時間、Gemini 模型、各來源數量上限等
- `config/sources.yaml` — RSS 來源清單（AI 公司 Blog + 技術部落格）

## 排程（Cron）

```bash
crontab -e
# 每天台灣時間 08:00 執行
0 8 * * * cd /path/to/daily-news && uv run python main.py >> logs/cron.log 2>&1
```

## 資料來源

| 類型 | 來源 | 每日上限 |
|------|------|---------|
| ArXiv 論文 | cs.AI / cs.LG / cs.CL / cs.CV / stat.ML | 8 篇 |
| 產品新聞 | OpenAI / Anthropic / Google / Meta / Microsoft Blog | 11 則（含部落格） |
| 技術部落格 | HuggingFace / The Gradient / Lilian Weng 等 | 同上 |
| GitHub Trending | Python 熱門 AI 專案 | 4 個 |

## 快取機制

已處理的文章 URL 存於 `cache/seen_articles.json`，防止重複處理（保留最近 500 筆）。
