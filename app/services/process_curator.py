import os
import json
import logging
from dataclasses import dataclass
from typing import List
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


env_path = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(dotenv_path=env_path)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class RankedArticle:
    digest_id: int
    rank: int
    relevance_score: float
    reasoning: str
    article_type: str


class CuratorAgent:
    def __init__(self, user_profile: dict):
        self.user_profile = user_profile

        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY not found in environment")

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1"
        )

        self.model = "openai/gpt-4o-mini"
        logger.info("CuratorAgent initialized")


    def rank_digests(self, digests: List[dict]) -> List[RankedArticle]:
        if not digests:
            print("No digests received")
            return []

        system_prompt = f"""
You are a news curator AI.

User profile:
Name: {self.user_profile.get("name")}
Background: {self.user_profile.get("background")}
Interests: {", ".join(self.user_profile.get("interests", []))}

Task:
- Rank ALL articles (OpenAI, Anthropic, others)
- Score relevance from 0 to 10
- Give short reasoning
- Do NOT skip any article

Return ONLY valid JSON array (no text, no markdown):

[
  {{
    "digest_id": 1,
    "article_type": "openai",
    "relevance_score": 8.5,
    "reasoning": "Short explanation"
  }}
]
"""

        articles_payload = [
            {
                "digest_id": d["id"],
                "article_type": d["article_type"],
                "title": d["title"],
                "summary": d["summary"]
            }
            for d in digests
        ]

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(articles_payload)}
            ],
            temperature=0.2
        )

        raw_content = response.choices[0].message.content.strip()

        print("\n===== RAW LLM RESPONSE =====")
        print(raw_content)
        print("============================\n")

       
        try:
            start = raw_content.index("[")
            end = raw_content.rindex("]") + 1
            ranked_raw = json.loads(raw_content[start:end])
        except Exception as e:
            logger.error("Failed to parse JSON from LLM response")
            logger.error(e)
            return []

        ranked_articles: List[RankedArticle] = []

        print("===== SUCCESSFULLY CURATED RESULTS =====\n")

        for idx, item in enumerate(ranked_raw, start=1):
            article = RankedArticle(
                digest_id=item["digest_id"],
                rank=idx,
                relevance_score=float(item["relevance_score"]),
                reasoning=item["reasoning"],
                article_type=item["article_type"]
            )

            ranked_articles.append(article)

            print(f"Rank: {article.rank}")
            print(f"Digest ID: {article.digest_id}")
            print(f"Type: {article.article_type.upper()}")
            print(f"Score: {article.relevance_score}/10")
            print(f"Reason: {article.reasoning}")
            print("-" * 50)

        return ranked_articles


if __name__ == "__main__":
    USER_PROFILE = {
        "name": "Harshil",
        "background": "Experienced AI engineer with deep interest in practical AI applications, research breakthroughs, and production-ready systems",
        "interests": [
            "Large Language Models (LLMs) and their applications",
            "Retrieval-Augmented Generation (RAG) systems",
            "AI agent architectures and frameworks",
            "Multimodal AI and vision-language models",
            "AI safety and alignment research",
            "Production AI systems and MLOps",
            "Real-world AI applications and case studies",
            "Technical tutorials and implementation guides",
            "Research papers with practical implications",
            "AI infrastructure and scaling challenges"
    ],

    }

    SAMPLE_DIGESTS = [
        {
            "id": 1,
            "title": "OpenAI releases new GPT model",
            "summary": "OpenAI announced a new model with better reasoning.",
            "article_type": "openai"
        },
        {
            "id": 2,
            "title": "Anthropic improves Claude safety",
            "summary": "Claude model receives safety and alignment updates.",
            "article_type": "anthropic"
        }
    ]

    agent = CuratorAgent(USER_PROFILE)
    agent.rank_digests(SAMPLE_DIGESTS)