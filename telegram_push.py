import logging

import requests

import config
from db import Video

_API = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}"


def send_summary(video: Video, summary: dict):
    duration_str = _fmt_duration(video.duration)
    rec = summary.get("recommendation", "")
    rec_emoji = {"值得完整觀看": "🟢", "看摘要即可": "🟡", "可跳過": "🔴"}.get(rec, "⚪")
    bullets = "\n".join(f"• {b}" for b in summary.get("bullets", []))
    text = (
        f"📺 <b>{_esc(video.title)}</b>\n"
        f"🕐 {duration_str}  |  📡 {_esc(video.channel)}\n"
        f"\n"
        f"<b>TL;DR</b>\n{_esc(summary.get('tldr', ''))}\n"
        f"\n"
        f"<b>重點</b>\n{_esc(bullets)}\n"
        f"\n"
        f"{rec_emoji} <b>{_esc(rec)}</b>\n"
        f"\n"
        f"🔗 {video.url}"
    )
    _send(text)


def notify_skip(video: Video, reason: str = ""):
    reason_map = {
        "too_long_no_subtitle": "無字幕且影片過長",
        "whisper_too_long": "無字幕且影片超過 60 分鐘（跳過 Whisper）",
    }
    reason_str = reason_map.get(reason, reason or "已跳過")
    text = (
        f"⏭ <b>已跳過</b>：{_esc(video.title)}\n"
        f"原因：{reason_str}\n"
        f"🔗 {video.url}"
    )
    _send(text)


def _send(text: str):
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(f"{_API}/sendMessage", json=payload, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        logging.error(f"Telegram send failed: {e}")


def _esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
    )


def _fmt_duration(seconds: int) -> str:
    if seconds <= 0:
        return "未知時長"
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"
