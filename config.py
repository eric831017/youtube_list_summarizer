import os
from dotenv import load_dotenv

load_dotenv()

PLAYLIST_URL = os.environ["PLAYLIST_URL"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")

DB_PATH = os.getenv("DB_PATH", "data/videos.db")
LOG_PATH = os.getenv("LOG_PATH", "logs/run.log")

WHISPER_MAX_DURATION = int(os.getenv("WHISPER_MAX_DURATION", "3600"))  # 60 min in seconds
NO_SUBTITLE_MAX_DURATION = int(os.getenv("NO_SUBTITLE_MAX_DURATION", "3600"))
