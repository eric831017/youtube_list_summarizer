import json
import logging
import subprocess

from google import genai
from google.genai import types

import config

SUMMARY_PROMPT_TEMPLATE = """\
你是一個 YouTube 影片摘要助手。請根據以下字幕產出摘要，
全部使用繁體中文，遵守以下格式：

1. tldr：一句話（不超過 30 字）描述影片核心
2. bullets：3-5 個重點，每點不超過 40 字
3. recommendation：三選一
   - "值得完整觀看"（內容深度高、有獨特觀點）
   - "看摘要即可"（資訊性內容、重點明確）
   - "可跳過"（內容稀薄、主要是行銷或重複資訊）

回傳純 JSON，不要加 markdown code fence：
{{"tldr": "...", "bullets": ["...", "..."], "recommendation": "..."}}

字幕：
{transcript}
"""

GEMINI_URL_PROMPT = """\
你是一個 YouTube 影片摘要助手。請根據以下 YouTube 影片產出摘要，
全部使用繁體中文，遵守以下格式：

1. tldr：一句話（不超過 30 字）描述影片核心
2. bullets：3-5 個重點，每點不超過 40 字
3. recommendation：三選一
   - "值得完整觀看"（內容深度高、有獨特觀點）
   - "看摘要即可"（資訊性內容、重點明確）
   - "可跳過"（內容稀薄、主要是行銷或重複資訊）

回傳純 JSON，不要加 markdown code fence：
{"tldr": "...", "bullets": ["...", "..."], "recommendation": "..."}
"""


class QuotaExceeded(Exception):
    pass


class GeminiError(Exception):
    pass


def summarize(video, transcript: str) -> dict:
    try:
        return _gemini_summarize(video.url)
    except (QuotaExceeded, GeminiError) as e:
        logging.warning(f"Gemini failed: {e}, falling back to Claude Code CLI")
    return _claude_code_summarize(transcript)


def _gemini_summarize(video_url: str) -> dict:
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    try:
        response = client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=[GEMINI_URL_PROMPT, video_url],
            config=types.GenerateContentConfig(temperature=0.3),
        )
        text = response.text.strip()
        return _parse_json(text)
    except Exception as e:
        err_str = str(e).lower()
        if "quota" in err_str or "429" in err_str or "resource_exhausted" in err_str:
            raise QuotaExceeded(str(e))
        raise GeminiError(str(e))


def _claude_code_summarize(transcript: str) -> dict:
    prompt = SUMMARY_PROMPT_TEMPLATE.format(transcript=transcript)
    result = subprocess.run(
        ["claude", "-p", prompt, "--output-format", "json"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Claude Code CLI error: {result.stderr[:500]}")
    return _parse_json(json.loads(result.stdout)["result"])


def _parse_json(text: str) -> dict:
    # strip accidental markdown fences
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])
    data = json.loads(text)
    if not {"tldr", "bullets", "recommendation"}.issubset(data):
        raise ValueError(f"Missing keys in summary JSON: {data}")
    return data
