import os
import json
from datetime import datetime
from typing import List, Optional

from openai import OpenAI
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


class EmailIntroduction(BaseModel):
    greeting: str
    introduction: str


class RankedArticleDetail(BaseModel):
    digest_id: str
    rank: int
    relevance_score: float
    title: str
    summary: str
    url: str
    article_type: str
    reasoning: Optional[str] = None


class EmailDigestResponse(BaseModel):
    introduction: EmailIntroduction
    articles: List[RankedArticleDetail]
    total_ranked: int
    top_n: int

    def to_markdown(self) -> str:
        md = f"{self.introduction.greeting}\n\n"
        md += f"{self.introduction.introduction}\n\n---\n\n"

        for article in self.articles:
            md += f"## {article.title}\n\n"
            md += f"{article.summary}\n\n"
            if article.url:
                md += f"[Read more →]({article.url})\n\n"
            md += "---\n\n"

        return md


EMAIL_SYSTEM_PROMPT = """
You are an expert AI email writer.

Write a friendly, professional daily AI news email introduction.
Rules:
- Greet user by name
- Mention today's date
- 2–3 sentences only
- Preview what kind of AI news is inside
- Return ONLY valid JSON

JSON format:
{
  "greeting": "string",
  "introduction": "string"
}
"""


class EmailAgent:
    def __init__(self, user_profile: dict):
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY not found")

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1"
        )

        self.model = "openai/gpt-4o-mini"
        self.user_profile = user_profile

    def generate_introduction(
        self,
        ranked_articles: List[RankedArticleDetail]
    ) -> EmailIntroduction:

        date_str = datetime.now().strftime("%B %d, %Y")

        if not ranked_articles:
            return EmailIntroduction(
                greeting=f"Hey {self.user_profile['name']}, here’s your AI news digest for {date_str}.",
                introduction="No AI articles were ranked today."
            )

        article_lines = "\n".join(
            f"- {a.title} (score {a.relevance_score}/10)"
            for a in ranked_articles[:10]
        )

        user_prompt = f"""
User name: {self.user_profile['name']}
Date: {date_str}

Top AI articles:
{article_lines}
"""

        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0.6,
            messages=[
                {"role": "system", "content": EMAIL_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ]
        )

        raw = response.choices[0].message.content.strip()

        try:
            data = json.loads(raw)
            return EmailIntroduction(**data)
        except Exception:
            
            return EmailIntroduction(
                greeting=f"Hey {self.user_profile['name']}, here’s your AI news digest for {date_str}.",
                introduction="Here are the top AI articles curated based on your interests."
            )

    def create_email_digest_response(
        self,
        ranked_articles: List[RankedArticleDetail],
        total_ranked: int,
        limit: int = 10
    ) -> EmailDigestResponse:

        top_articles = ranked_articles[:limit]
        intro = self.generate_introduction(top_articles)

        return EmailDigestResponse(
            introduction=intro,
            articles=top_articles,
            total_ranked=total_ranked,
            top_n=limit
        )