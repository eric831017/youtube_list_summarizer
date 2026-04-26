import logging
import os
import tempfile

import yt_dlp

import config

_model = None


def _load_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8")
    return _model


def whisper_transcribe(video_id: str) -> str:
    url = f"https://www.youtube.com/watch?v={video_id}"
    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = _download_audio(url, tmpdir)
        return _transcribe_audio(audio_path)


def _download_audio(url: str, output_dir: str) -> str:
    ydl_opts = {
        "quiet": True,
        "format": "bestaudio/best",
        "outtmpl": os.path.join(output_dir, "audio.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "64",
            }
        ],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    audio_path = os.path.join(output_dir, "audio.mp3")
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio download failed for {url}")
    return audio_path


def _transcribe_audio(audio_path: str) -> str:
    model = _load_model()
    segments, _ = model.transcribe(audio_path, beam_size=5)
    lines = [seg.text.strip() for seg in segments if seg.text.strip()]
    return "\n".join(lines)
