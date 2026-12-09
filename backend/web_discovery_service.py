
import json
import os
import logging

from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Literal
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit

from pydantic import BaseModel, Field, model_validator

from backend.discovery_service import normalize_text


logger = logging.getLogger(__name__)

TAVILY_SEARCH_URL = "https://api.tavily.com/search"

CATEGORY_QUERIES = {
    "Road": "সড়ক দুর্ঘটনা",
    "Railway": "ট্রেন দুর্ঘটনা লাইনচ্যুত",
    "Level Crossing": "রেলক্রসিংয়ে ট্রেনের ধাক্কা",
    "All categories": "সড়ক রেলপথ দুর্ঘটনা"
}

CATEGORY_TERMS = {
    "Road": [
        "সড়ক", "সড়ক", "মহাসড়ক", "মহাসড়ক",
        "বাস", "ট্রাক", "মোটরসাইকেল", "গাড়ি",
        "অটোরিকশা", "road", "bus", "truck"
    ],
    "Railway": [
        "ট্রেন", "রেল", "লাইনচ্যুত",
        "train", "railway", "derailment"
    ],
    "Level Crossing": [
        "রেলক্রসিং", "রেল ক্রসিং", "রেলগেট",
        "রেল গেট", "লেভেল ক্রসিং", "level crossing"
    ]
}

ACCIDENT_TERMS = [
    "দুর্ঘটনা", "সংঘর্ষ", "ধাক্কা", "চাপায়",
    "চাপায়", "কাটা", "লাইনচ্যুত", "নিহত",
    "আহত", "মৃত্যু", "crash", "accident",
    "collision", "derailment", "killed", "injured"
]


class WebDiscoveryRequest(BaseModel):

    category: Literal[
        "Road", "Railway", "Level Crossing", "All categories"
    ] = "All categories"

    start_date: date
    end_date: date

    keywords: str = Field(default="", max_length=150)

    max_results: int = Field(default=10, ge=1, le=20)

    @model_validator(mode="after")
    def validate_dates(self):

        if self.start_date > self.end_date:
            raise ValueError(
                "Start date must not be later than end date."
            )

        return self


class WebDiscoveryError(Exception):
    pass


def contains_terms(text, terms):

    normalized = normalize_text(text)

    return any(
        normalize_text(term) in normalized
        for term in terms
    )


def matches_category(title, category):

    accident_match = contains_terms(title, ACCIDENT_TERMS)

    crossing_match = contains_terms(
        title,
        CATEGORY_TERMS["Level Crossing"]
    )

    railway_match = contains_terms(
        title,
        CATEGORY_TERMS["Railway"]
    )

    road_match = contains_terms(
        title,
        CATEGORY_TERMS["Road"]
    )

    if not accident_match:
        return False

    if category == "Level Crossing":
        return crossing_match

    if category == "Railway":
        return railway_match and not crossing_match

    if category == "Road":
        return road_match and not railway_match and not crossing_match

    return road_match or railway_match or crossing_match


def normalize_article_url(value):

    try:
        parsed = urlsplit(value)
    except ValueError:
        return None

    if (
        parsed.scheme not in ("http", "https")
        or parsed.hostname not in (
            "prothomalo.com",
            "www.prothomalo.com"
        )
        or parsed.username
        or parsed.password
    ):
        return None

    path = parsed.path.rstrip("/")

    # Normalize accelerated mobile article URLs
    if path.startswith("/amp/story/"):
        path = path.replace("/amp/story/", "/", 1)

    if not path or path.startswith(("/opinion/", "/topic/")):
        return None

    return urlunsplit((
        "https",
        "www.prothomalo.com",
        path,
        "",
        ""
    ))


def normalize_publication_date(value):

    if not value:
        return None

    try:
        return parsedate_to_datetime(value).date()

    except (ValueError, TypeError, OverflowError):

        try:
            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            ).date()

        except (ValueError, AttributeError):
            return None


def search_web_reports(criteria: WebDiscoveryRequest):

    api_key = os.getenv("TAVILY_API_KEY", "").strip()

    if not api_key:
        raise WebDiscoveryError(
            "Web search API key is not configured."
        )

    query = CATEGORY_QUERIES[criteria.category]

    if criteria.keywords.strip():
        query += " " + criteria.keywords.strip()

    payload = {
        "query": query,
        "search_depth": "basic",
        "topic": "general",
        "max_results": criteria.max_results,
        "include_domains": ["prothomalo.com"],
        "include_domains_mode": "restrict",
        "start_date": criteria.start_date.isoformat(),
        "end_date": criteria.end_date.isoformat(),
        "include_published_date": True,
        "filter_by_published_date": False,
        "include_answer": False,
        "include_raw_content": False,
        "auto_parameters": False,
        "include_usage": True
    }

    request = Request(
        TAVILY_SEARCH_URL,
        data=json.dumps(
            payload,
            ensure_ascii=False
        ).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json; charset=utf-8"
        },
        method="POST"
    )

    try:

        with urlopen(request, timeout=40) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

    except HTTPError as error:

        logger.warning(
            "Web discovery provider HTTP status: %s",
            error.code
        )

        if error.code in (429, 432, 433):
            raise WebDiscoveryError(
                "Search quota or rate limit reached."
            ) from None

        raise WebDiscoveryError(
            "The search provider rejected the request."
        ) from None

    except (URLError, TimeoutError, ValueError):

        raise WebDiscoveryError(
            "The search provider is temporarily unavailable."
        ) from None

    candidates = []
    seen_urls = set()

    retrieved_at = datetime.now(timezone.utc).isoformat()

    for article in result.get("results", []):

        title = str(article.get("title") or "").strip()

        source_url = normalize_article_url(
            article.get("url") or ""
        )

        if not title or not source_url:
            continue

        if source_url in seen_urls:
            continue

        published_date = normalize_publication_date(
            article.get("published_date")
        )

        if published_date is not None:

            if not (
                criteria.start_date
                <= published_date
                <= criteria.end_date
            ):
                continue

            date_status = "within_range"

        else:

            date_status = "requires_verification"

        seen_urls.add(source_url)

        candidates.append({
            "source": "Prothom Alo",
            "language": "bn",
            "title": title,
            "source_url": source_url,
            "publication_date": (
                published_date.isoformat()
                if published_date is not None
                else None
            ),
            "date_status": date_status,
            "published_raw": article.get("published_date"),
            "preview": str(article.get("content") or "")[:300],
            "search_score": float(article.get("score") or 0),
            "keyword_match": matches_category(
                title,
                criteria.category
            ),
            "requested_category": criteria.category,
            "retrieved_at": retrieved_at,
            "discovery_status": "candidate"
        })

    # Prioritize relevant headlines without silently discarding
    # potentially relevant reports requiring manual review.
    candidates.sort(
        key=lambda item: (
            item["keyword_match"],
            item["search_score"]
        ),
        reverse=True
    )

    credits = result.get("usage", {}).get("credits")

    logger.info(
        "Targeted web discovery completed: "
        "returned=%s, candidates=%s, credits=%s",
        len(result.get("results", [])),
        len(candidates),
        credits
    )

    return {
        "provider": "Tavily",
        "source": "Prothom Alo",
        "query": query,
        "criteria": criteria.model_dump(mode="json"),
        "retrieved_at": retrieved_at,
        "returned_results": len(result.get("results", [])),
        "total_candidates": len(candidates),
        "keyword_matched_candidates": sum(
            item["keyword_match"] for item in candidates
        ),
        "credits_used": credits,
        "dated_candidates": sum(
            item["date_status"] == "within_range"
            for item in candidates
        ),
        "undated_candidates": sum(
            item["date_status"] == "requires_verification"
            for item in candidates
        ),
        "candidates": candidates
    }