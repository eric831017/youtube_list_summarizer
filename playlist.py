import logging
from typing import Optional

import yt_dlp

from db import DB, Video


def get_new_videos(playlist_url: str, db: DB) -> list[Video]:
    ydl_opts = {
        "quiet": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
        "ignoreerrors": True,
    }
    videos = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(playlist_url, download=False)
        if not info or "entries" not in info:
            logging.warning("No entries found in playlist")
            return []
        for entry in info["entries"]:
            if not entry:
                continue
            vid_id = entry.get("id", "")
            if not vid_id or db.is_known(vid_id):
                continue
            video = Video(
                id=vid_id,
                url=f"https://www.youtube.com/watch?v={vid_id}",
                title=entry.get("title", ""),
                duration=int(entry.get("duration") or 0),
                channel=entry.get("channel", entry.get("uploader", "")),
                upload_date=entry.get("upload_date", ""),
            )
            db.insert(video)
            videos.append(video)
    logging.info(f"Found {len(videos)} new videos")
    return videos


def get_transcript(video_id: str) -> Optional[str]:
    url = f"https://www.youtube.com/watch?v={video_id}"
    ydl_opts = {
        "quiet": True,
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["zh-Hant", "zh-Hans", "zh", "en"],
        "subtitlesformat": "vtt",
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                return None
            subtitles = info.get("subtitles") or {}
            auto_subs = info.get("automatic_captions") or {}
            for lang in ["zh-Hant", "zh-Hans", "zh", "en"]:
                for source in [subtitles, auto_subs]:
                    if lang in source:
                        return _extract_vtt_text(source[lang])
    except Exception as e:
        logging.warning(f"Subtitle fetch failed for {video_id}: {e}")
    return None


def _extract_vtt_text(sub_formats: list) -> Optional[str]:
    for fmt in sub_formats:
        if fmt.get("ext") == "vtt" and fmt.get("url"):
            import requests
            try:
                resp = requests.get(fmt["url"], timeout=30)
                resp.raise_for_status()
                return _parse_vtt(resp.text)
            except Exception as e:
                logging.warning(f"VTT download failed: {e}")
    return None


def _parse_vtt(vtt_text: str) -> str:
    lines = []
    for line in vtt_text.splitlines():
        line = line.strip()
        if not line or line.startswith("WEBVTT") or "-->" in line or line.isdigit():
            continue
        # strip VTT tags like <c>, <00:00:00.000>
        import re
        line = re.sub(r"<[^>]+>", "", line)
        if line:
            lines.append(line)
    # deduplicate consecutive identical lines (auto-caption duplicates)
    deduped = []
    prev = None
    for line in lines:
        if line != prev:
            deduped.append(line)
            prev = line
    return "\n".join(deduped)
