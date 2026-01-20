from datetime import datetime, timedelta, timezone
from typing import List, Optional
import feedparser
import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel


class AnthropicArticle(BaseModel):
    title: str
    description: str
    url: str
    guid: str
    published_at: datetime
    category: Optional[str] = None
    content_markdown: Optional[str] = None


class AnthropicScraper:
    def __init__(self):
        self.rss_urls = [
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml",
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_research.xml",
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_engineering.xml",
        ]

    def get_articles(self, hours: int = 336) -> List[AnthropicArticle]:
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        articles: List[AnthropicArticle] = []
        seen_guids = set()

        for rss_url in self.rss_urls:
            feed = feedparser.parse(rss_url)
            if not feed.entries:
                continue

            for entry in feed.entries:
                if getattr(entry, "published_parsed", None):
                    published_time = datetime(
                        *entry.published_parsed[:6], tzinfo=timezone.utc
                    )
                else:
                    published_time = datetime.now(timezone.utc)

                if published_time < cutoff_time:
                    continue

                guid = entry.get("id") or entry.get("link")
                if not guid or guid in seen_guids:
                    continue

                seen_guids.add(guid)

                articles.append(
                    AnthropicArticle(
                        title=entry.get("title", "").strip(),
                        description=(
                            entry.get("summary", "")
                            or entry.get("description", "")
                        ).strip(),
                        url=entry.get("link", ""),
                        guid=guid,
                        published_at=published_time,
                        category=entry.get("tags", [{}])[0].get("term")
                        if entry.get("tags")
                        else None,
                    )
                )

        return articles

    def fetch_article_markdown(self, url: str) -> Optional[str]:
        try:
            response = requests.get(
                url,
                timeout=15,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            article = soup.find("article") or soup.find("main")
            if not article:
                return None

            paragraphs = article.find_all("p")
            text = "\n\n".join(p.get_text(strip=True) for p in paragraphs)

            return text.strip() if text else None

        except Exception:
            return None

if __name__ == "__main__":
    scraper = AnthropicScraper()

    print("\nAnthropic Articles Fetched Successfully\n")

    articles = scraper.get_articles(hours=168)  

    print(f"Total articles fetched: {len(articles)}\n")

    for i, article in enumerate(articles[:5], start=1):
        print("=" * 60)
        print(f"{i}. {article.title}")
        print("URL:", article.url)
        print("Published:", article.published_at)
