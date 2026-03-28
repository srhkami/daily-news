import asyncio
import os
import time
from pathlib import Path

import httpx
from loguru import logger


class TelegramSender:
    def __init__(self, settings: dict):
        self.token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self.channel_id = os.environ.get("TELEGRAM_CHANNEL_ID", "")
        self.delay = settings["telegram"]["message_delay"]
        self.parse_mode = settings["telegram"]["parse_mode"]
        self.send_document = settings["telegram"]["send_document"]
        self.base_url = f"https://api.telegram.org/bot{self.token}"

    def _send_message(self, text: str) -> bool:
        with httpx.Client(timeout=30) as client:
            try:
                resp = client.post(
                    f"{self.base_url}/sendMessage",
                    json={
                        "chat_id": self.channel_id,
                        "text": text,
                        "parse_mode": self.parse_mode,
                        "disable_web_page_preview": True,
                    },
                )
                data = resp.json()
                if not data.get("ok"):
                    logger.warning(f"[Telegram] 發送失敗: {data.get('description')}")
                    return False
                return True
            except Exception as e:
                logger.warning(f"[Telegram] 請求異常: {e}")
                return False

    def _send_file(self, file_path: Path) -> bool:
        with httpx.Client(timeout=60) as client:
            try:
                with open(file_path, "rb") as f:
                    resp = client.post(
                        f"{self.base_url}/sendDocument",
                        data={"chat_id": self.channel_id, "caption": "📎 完整 Markdown 日報"},
                        files={"document": (file_path.name, f, "text/markdown")},
                    )
                data = resp.json()
                if not data.get("ok"):
                    logger.warning(f"[Telegram] 檔案發送失敗: {data.get('description')}")
                    return False
                return True
            except Exception as e:
                logger.warning(f"[Telegram] 檔案發送異常: {e}")
                return False

    def send_all(self, messages: list[str], doc_path: Path | None = None) -> None:
        if not self.token or not self.channel_id:
            logger.error("[Telegram] 缺少 BOT_TOKEN 或 CHANNEL_ID，跳過發送")
            return

        logger.info(f"[Telegram] 開始發送 {len(messages)} 則訊息...")
        for i, msg in enumerate(messages):
            success = self._send_message(msg)
            if success:
                logger.debug(f"[Telegram] 第 {i+1}/{len(messages)} 則發送成功")
            if i < len(messages) - 1:
                time.sleep(self.delay)

        if self.send_document and doc_path and doc_path.exists():
            time.sleep(self.delay)
            self._send_file(doc_path)
            logger.info("[Telegram] 原始檔案已發送")

        logger.info("[Telegram] 發送完成")
