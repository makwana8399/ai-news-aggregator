import os
from typing import Optional
from pydantic import BaseModel
from dotenv import load_dotenv
from pathlib import Path
from openai import OpenAI

env_path = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(dotenv_path=env_path)


class DigestOutput(BaseModel):
    title: str
    summary: str


PROMPT = """You are an expert AI news analyst.
Create a short, clear digest of AI-related content."""


class DigestAgent:
    def __init__(self):
        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY not found in environment")

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1"
        )

        self.model = "openai/gpt-4o-mini"
        self.system_prompt = PROMPT

    def generate_digest(self, title: str, content: str, article_type: str) -> Optional[DigestOutput]:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {
                        "role": "user",
                        "content": f"{article_type}\nTitle: {title}\n\n{content[:8000]}"
                    }
                ],
                temperature=0.7
            )

            text = response.choices[0].message.content
            return DigestOutput(title=title[:60], summary=text)

        except Exception as e:
            print("Digest generation failed:", e)
            return None