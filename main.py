import logging
import sys

import config
import db as db_module
import playlist
import summarizer
import telegram_push as telegram
import transcribe

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)


def main():
    database = db_module.DB(config.DB_PATH)

    new_videos = playlist.get_new_videos(config.PLAYLIST_URL, database)
    if not new_videos:
        logging.info("No new videos to process")
        return

    for video in new_videos:
        logging.info(f"Processing: {video.id} — {video.title}")
        try:
            transcript = playlist.get_transcript(video.id)

            if not transcript:
                if video.duration > config.WHISPER_MAX_DURATION:
                    logging.warning(f"Skipping {video.id}: no subtitle, duration {video.duration}s > limit")
                    database.mark_skipped(video.id, "whisper_too_long")
                    telegram.notify_skip(video, "whisper_too_long")
                    continue
                logging.info(f"No subtitle found, using Whisper for {video.id}")
                transcript = transcribe.whisper_transcribe(video.id)

            summary = summarizer.summarize(video, transcript)
            telegram.send_summary(video, summary)
            database.mark_sent(video.id, summary)
            logging.info(f"Done: {video.id}")

        except Exception as e:
            database.mark_error(video.id, str(e))
            logging.exception(f"Failed: {video.id}")


if __name__ == "__main__":
    main()
