from datetime import datetime, timedelta, timezone
from typing import List, Optional
import feedparser
from pydantic import BaseModel


class OpenAIArticle(BaseModel):
    title: str
    description: str
    url: str
    guid: str
    published_at: datetime
    category: Optional[str] = None


class OpenAIScraper:
    def __init__(self):
        self.rss_url = "https://openai.com/news/rss.xml"

    def get_articles(self, hours: int = 336) -> List[OpenAIArticle]:
        feed = feedparser.parse(self.rss_url)

        print(f"RSS feed entries found: {len(feed.entries)}")

        if not feed.entries:
            return []

        now = datetime.now(timezone.utc)
        cutoff_time = now - timedelta(hours=hours)
        articles: List[OpenAIArticle] = []

        for entry in feed.entries:
            published_parsed = (
                getattr(entry, "published_parsed", None)
                or getattr(entry, "updated_parsed", None)
            )

            if not published_parsed:
                continue

            published_time = datetime(*published_parsed[:6], tzinfo=timezone.utc)

            if published_time >= cutoff_time:
                articles.append(
                    OpenAIArticle(
                        title=entry.get("title", "").strip(),
                        description=entry.get("summary", "").strip(),
                        url=entry.get("link", ""),
                        guid=entry.get("id", entry.get("link", "")),
                        published_at=published_time,
                        category="OpenAI",
                    )
                )

        return articles


if __name__ == "__main__":
    scraper = OpenAIScraper()
    articles = scraper.get_articles(hours=96)

    print("\n" + "=" * 70)
    print(f"OpenAI Artciles Fetched Successfully: {len(articles)}")
    print("=" * 70)

    for idx, article in enumerate(articles, start=1):
        print("\n" + "-" * 70)
        print(f"ARTICLE #{idx}")
        print("-" * 70)

        print(f"Title       : {article.title}")
        print(
            f"Published   : {article.published_at.strftime('%Y-%m-%d')} "
            f"(time not provided by RSS, defaulted to 00:00 UTC)"
        )
        print(f"Category    : {article.category}")
        print(f"URL         : {article.url}")
        print(f"GUID        : {article.guid}")

        print("\nDescription :")
        print(article.description or "No description available")

    print("\n" + "=" * 70)
    print("OpenAI Articles Scraped Successfully.")
    print("=" * 70)