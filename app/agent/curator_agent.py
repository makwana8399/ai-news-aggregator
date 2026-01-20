import os
import json
import logging
import re
from typing import List
from dotenv import load_dotenv
from openai import OpenAI
from dataclasses import dataclass

load_dotenv()
logger = logging.getLogger(__name__)


@dataclass
class RankedArticle:
    digest_id: str  
    rank: int
    relevance_score: float
    reasoning: str


class CuratorAgent:
    def __init__(self, user_profile: dict):
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY missing")

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1"
        )

        self.model = "openai/gpt-4o-mini"
        self.user_profile = user_profile
        logger.info("CuratorAgent initialized")


    def _extract_json(self, text: str) -> list:
        """
        Safely extract JSON array from LLM output
        """
        match = re.search(r"\[\s*{.*?}\s*\]", text, re.DOTALL)
        if not match:
            raise ValueError("No valid JSON array found")

        return json.loads(match.group())


    def rank_digests(self, digests: List[dict]) -> List[RankedArticle]:
        if not digests:
            return []

        system_prompt = f"""
You are a news curator AI.

User profile:
Name: {self.user_profile.get("name")}
Background: {self.user_profile.get("background")}
Interests: {", ".join(self.user_profile.get("interests", []))}

TASK:
- Rank ALL articles by relevance
- Score from 0 to 10
- Short reasoning

STRICT RULES:
- Return ONLY valid JSON
- NO markdown
- NO explanations
- NO text outside JSON

FORMAT:
[
  {{
    "digest_id": "same id you received",
    "relevance_score": 8.5,
    "reasoning": "Short explanation"
  }}
]
"""

        articles = [
            {
                "digest_id": str(d["id"]),   
                "title": d["title"],
                "summary": d["summary"],
                "type": d["article_type"]
            }
            for d in digests
        ]

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(articles)}
                ],
                temperature=0.2,
            )

            raw_text = response.choices[0].message.content.strip()
            logger.debug(f"Raw curator output:\n{raw_text}")

            ranked_raw = self._extract_json(raw_text)

            ranked_articles: List[RankedArticle] = []

            for idx, item in enumerate(ranked_raw, start=1):
                ranked_articles.append(
                    RankedArticle(
                        digest_id=str(item["digest_id"]),  
                        rank=idx,
                        relevance_score=float(item["relevance_score"]),
                        reasoning=item["reasoning"].strip(),
                    )
                )

            return ranked_articles

        except Exception as e:
            logger.error(f"CuratorAgent error: {e}")
            return []