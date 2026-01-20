import sys
from pathlib import Path
import logging
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from app.agent.email_agent import EmailAgent, RankedArticleDetail, EmailDigestResponse
from app.agent.curator_agent import CuratorAgent
from app.profiles.user_profile import USER_PROFILE
from app.database.repository import Repository
from app.services.email_service import send_email, digest_to_html

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def generate_email_digest(hours: int = 24, top_n: int = 10) -> EmailDigestResponse:
    repo = Repository()
    curator = CuratorAgent(USER_PROFILE)
    email_agent = EmailAgent(USER_PROFILE)

    digests = repo.get_recent_digests(hours=hours)

    if not digests:
        raise ValueError("No digests found in DB")

    logger.info(f"Ranking {len(digests)} digests")
    ranked_articles = curator.rank_digests(digests)

    if not ranked_articles:
        raise ValueError("Curator returned no ranked articles")

    article_details = []
    for a in ranked_articles[:top_n]:
        d = next(d for d in digests if d["id"] == a.digest_id)

        article_details.append(
            RankedArticleDetail(
                digest_id=a.digest_id,
                rank=a.rank,
                relevance_score=a.relevance_score,
                reasoning=a.reasoning,
                title=d["title"],
                summary=d["summary"],
                url=d.get("url", ""),
                article_type=d["article_type"],
            )
        )

    logger.info("Generating email digest content")
    return email_agent.create_email_digest_response(
        ranked_articles=article_details,
        total_ranked=len(ranked_articles),
        limit=top_n,
    )


def send_digest_email(hours: int = 96, top_n: int = 10):
    result = generate_email_digest(hours, top_n)

    markdown = result.to_markdown()
    html = digest_to_html(result)

    send_email(
        subject="Daily AI News Digest",
        body_text=markdown,
        body_html=html,
    )

    logger.info("Email sent successfully")


if __name__ == "__main__":
    send_digest_email()