from datetime import datetime, timedelta, timezone
from typing import List, Optional
import os
import feedparser
from pydantic import BaseModel

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound
from youtube_transcript_api.proxies import WebshareProxyConfig


class Transcript(BaseModel):
    text: str


class ChannelVideo(BaseModel):
    title: str
    url: str
    video_id: str
    published_at: datetime
    description: str
    transcript: Optional[str] = None


class YouTubeScraper:
    def __init__(self):
        proxy_config = None
        proxy_username = os.getenv("PROXY_USERNAME")
        proxy_password = os.getenv("PROXY_PASSWORD")

        if proxy_username and proxy_password:
            print("[INFO] Webshare proxy enabled")
            proxy_config = WebshareProxyConfig(
                proxy_username=proxy_username,
                proxy_password=proxy_password,
            )
        else:
            print("[WARN] Running without proxy")

        self.transcript_api = YouTubeTranscriptApi(proxy_config=proxy_config)

    def _get_rss_url(self, channel_id: str) -> str:
        return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"

    def _extract_video_id(self, video_url: str) -> str:
        if "watch?v=" in video_url:
            return video_url.split("v=")[1].split("&")[0]
        if "/shorts/" in video_url:
            return video_url.split("/shorts/")[1].split("?")[0]
        if "youtu.be/" in video_url:
            return video_url.split("youtu.be/")[1].split("?")[0]
        return video_url

    def get_transcript(self, video_id: str) -> Optional[Transcript]:
        try:
            transcript = self.transcript_api.fetch(video_id)
            text = " ".join([s.text for s in transcript.snippets])
            return Transcript(text=text)

        except (TranscriptsDisabled, NoTranscriptFound):
            print(f"[SKIP] Transcript not available → {video_id}")
            return None

        except Exception as e:
            print(f"[ERROR] Transcript fetch failed → {video_id}: {e}")
            return None

    def get_latest_videos(
        self, channel_id: str, hours: int
    ) -> List[ChannelVideo]:

        feed = feedparser.parse(self._get_rss_url(channel_id))
        if not feed.entries:
            return []

        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        videos: List[ChannelVideo] = []

        for entry in feed.entries:
            if "/shorts/" in entry.link:
                continue

            published_time = datetime(
                *entry.published_parsed[:6],
                tzinfo=timezone.utc,
            )

            if published_time < cutoff_time:
                continue

            video_id = self._extract_video_id(entry.link)

            videos.append(
                ChannelVideo(
                    title=entry.title,
                    url=entry.link,
                    video_id=video_id,
                    published_at=published_time,
                    description=entry.get("summary", ""),
                )
            )

        return videos

    def scrape_channel(
        self, channel_id: str, hours: int
    ) -> List[ChannelVideo]:

        videos = self.get_latest_videos(channel_id, hours)
        results: List[ChannelVideo] = []

        print(f"[INFO] Found {len(videos)} videos")

        for idx, video in enumerate(videos, start=1):
            print(f"[{idx}/{len(videos)}] Fetching transcript → {video.video_id}")

            transcript = self.get_transcript(video.video_id)

            results.append(
                video.model_copy(
                    update={
                        "transcript": transcript.text if transcript else None
                    }
                )
            )

        return results

if __name__ == "__main__":
    scraper = YouTubeScraper()

    CHANNEL_ID = "UCawZsQWqfGSbCI5yjkdVkTA"  

    VIDEO_ID = "eC85AquemOU"

    HOURS = 336  

    print("\n--- Single video test ---")
    t = scraper.get_transcript(VIDEO_ID)
    if t:
        print(t.text[:1000])
    else:
        print("Transcript not available")

    print("\n--- Channel scrape ---")
    videos = scraper.scrape_channel(
        CHANNEL_ID,
        hours=HOURS,
    )

    print(f"\nScraped Videos Successfully!! {len(videos)} videos")