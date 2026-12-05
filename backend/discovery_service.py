
import json
import re
import unicodedata
import xml.etree.ElementTree as ET

from urllib.request import urlopen, Request
from urllib.parse import urlsplit


# Configured news discovery sources
NEWS_FEEDS = [
    {
        "source": "Prothom Alo",
        "language": "bn",
        "url": "https://www.prothomalo.com/stories.rss"
    },
    {
        "source": "bdnews24 English",
        "language": "en",
        "url": (
            "https://prod-qt-images.s3.amazonaws.com/"
            "production/bdnews24-english/feed.xml"
        )
    }
]


# Bengali accident-related keywords
BENGALI_KEYWORDS = [
    "দুর্ঘটনা",
    "সংঘর্ষ",
    "মুখোমুখি সংঘর্ষ",
    "ট্রেনের ধাক্কা",
    "ট্রেনে কাটা",
    "বাসের ধাক্কা",
    "ট্রাকের ধাক্কা",
    "গাড়ির ধাক্কা",
    "চাপায়",
    "লাইনচ্যুত",
    "রেলক্রসিং",
    "লেভেল ক্রসিং",
    "নিয়ন্ত্রণ হারিয়ে"
]


# English accident-related keywords
ENGLISH_PATTERN = re.compile(
    r"\b(accidents?|crash(?:es|ed)?|"
    r"collisions?|derail(?:ment|ments|ed|s)?|"
    r"road deaths?|road fatalities|"
    r"train hits?|train struck|"
    r"level crossings?|run over)\b",
    re.IGNORECASE
)

# Explicit indicators of out-of-scope accidents
EXCLUSION_KEYWORDS = [
    "বিমান",
    "উড়োজাহাজ",
    "হেলিকপ্টার",
    "এফ-১৬",
    "এফ-৩৫",
    "aircraft",
    "airplane",
    "helicopter",
    "fighter jet",
    "f-16",
    "f-35",
    "plane crash",
    "stock market crash",
    "market crash",
    "server crash"
]


# Road and railway transport indicators
TRANSPORT_KEYWORDS = [
    "সড়ক",
    "মহাসড়ক",
    "রাস্তা",
    "বাস",
    "ট্রাক",
    "মোটরসাইকেল",
    "অটোরিকশা",
    "ট্রেন",
    "রেল",
    "road",
    "highway",
    "motorway",
    "bus",
    "truck",
    "motorcycle",
    "train",
    "railway",
    "railroad",
    "level crossing"
]


# Normalize text for keyword matching
def normalize_text(value):

    return unicodedata.normalize(
        "NFC", value
    ).strip().casefold()



# Identify potentially relevant transportation headlines
def is_accident_related(title):

    normalized = normalize_text(title)

    bengali_match = any(
        normalize_text(keyword) in normalized
        for keyword in BENGALI_KEYWORDS
    )

    english_match = bool(
        ENGLISH_PATTERN.search(normalized)
    )

    accident_match = bengali_match or english_match

    if not accident_match:
        return False

    exclusion_match = any(
        normalize_text(keyword) in normalized
        for keyword in EXCLUSION_KEYWORDS
    )

    transport_match = any(
        normalize_text(keyword) in normalized
        for keyword in TRANSPORT_KEYWORDS
    )

    # Reject clearly out-of-scope accident reports
    if exclusion_match and not transport_match:
        return False

    return True



# Remove XML namespace from a tag
def local_name(tag):

    return tag.rsplit("}", 1)[-1]


# Find a direct child element's text
def get_field(element, *names):

    for name in names:

        for child in element:

            if local_name(child.tag) == name:

                if child.text and child.text.strip():
                    return child.text.strip()

    return None


# Retrieve RSS or Atom article links
def get_article_url(element):

    for child in element:

        if local_name(child.tag) != "link":
            continue

        href = child.get("href")

        if href:

            relation = child.get("rel", "alternate")

            if relation == "alternate":
                return href.strip()

        elif child.text:

            return child.text.strip()

    return None


# Parse RSS and Atom news metadata
def parse_feed(content, source, language):

    root = ET.fromstring(content)

    root_name = local_name(root.tag).lower()

    if root_name in ("rss", "rdf"):

        feed_format = "RSS"

        entries = [
            element for element in root.iter()
            if local_name(element.tag) == "item"
        ]

    elif root_name == "feed":

        feed_format = "Atom"

        entries = [
            element for element in root
            if local_name(element.tag) == "entry"
        ]

    else:

        raise ValueError(
            f"Unsupported feed format: {root.tag}"
        )

    candidates = []

    seen_urls = set()

    for entry in entries:

        title = get_field(entry, "title")

        url = get_article_url(entry)

        if not title or not url:
            continue

        # Accept only valid web links
        parsed_url = urlsplit(url)

        if (
            parsed_url.scheme not in ("http", "https")
            or not parsed_url.hostname
        ):
            continue

        # Remove exact duplicate URLs
        if url in seen_urls:
            continue

        if not is_accident_related(title):
            continue

        seen_urls.add(url)

        candidates.append({
            "source": source,
            "language": language,
            "title": title,
            "source_url": url,
            "published_raw": get_field(
                entry,
                "pubDate",
                "published",
                "updated",
                "date"
            ),
            "discovery_status": "candidate"
        })

    return feed_format, len(entries), candidates


# Retrieve public feed metadata
def fetch_feed(url):

    request = Request(
        url,
        headers={
            "User-Agent": "AccidentLens-BD/1.0"
        }
    )

    with urlopen(request, timeout=15) as response:

        content = response.read(2000001)

    if len(content) > 2000000:

        raise ValueError(
            "Feed exceeds maximum permitted size."
        )

    if b"<!DOCTYPE" in content.upper():

        raise ValueError(
            "XML document type declarations are not supported."
        )

    return content


# Discover candidate accident reports
def discover_accident_reports():

    all_candidates = []

    source_results = []

    seen_urls = set()

    for feed in NEWS_FEEDS:

        try:

            content = fetch_feed(feed["url"])

            feed_format, total_entries, candidates = parse_feed(
                content,
                feed["source"],
                feed["language"]
            )

            source_results.append({
                "source": feed["source"],
                "status": "success",
                "feed_format": feed_format,
                "available_articles": total_entries,
                "candidate_articles": len(candidates)
            })

            for candidate in candidates:

                url = candidate["source_url"]

                if url not in seen_urls:

                    all_candidates.append(candidate)

                    seen_urls.add(url)

        except Exception as error:

            source_results.append({
                "source": feed["source"],
                "status": "failed",
                "error_type": type(error).__name__
            })

    return {
        "sources": source_results,
        "total_candidates": len(all_candidates),
        "candidates": all_candidates
    }


# Verify the discovery service
def main():

    print("AccidentLens BD - Accident News Discovery")
    print("=" * 60)

    # Verify bilingual keyword filtering
    assert is_accident_related(
        "গাজীপুরে সড়ক দুর্ঘটনায় দুইজন নিহত"
    )

    assert is_accident_related(
        "Passenger train derailed near Sylhet"
    )

    assert not is_accident_related(
        "Annual education conference held in Dhaka"
    )

    print("Bilingual keyword filtering: PASSED")

    # Verify out-of-scope accident filtering
    assert not is_accident_related(
        "মার্কিন এফ-১৬ বিধ্বস্ত: দুর্ঘটনা, নাকি হামলা?"
    )

    assert not is_accident_related(
        "Military investigates US F-16 crash"
    )

    assert not is_accident_related(
        "Stock market crash causes concern"
    )

    # Retain potentially relevant accident reports
    assert is_accident_related(
        "স্বামীর দুর্ঘটনার খবর পেয়ে রাতভর খোঁজাখুঁজি"
    )

    # Retain mixed transport cases for human review
    assert is_accident_related(
        "Aircraft crashes onto highway"
    )

    print("Transportation scope filtering: PASSED")


    # Verify RSS parsing with fictional metadata
    rss_sample = b"""
    <rss version="2.0">
      <channel>
        <item>
          <title>Bus crash in Gazipur</title>
          <link>https://example.com/report1</link>
        </item>
        <item>
          <title>Bus crash in Gazipur</title>
          <link>https://example.com/report1</link>
        </item>
        <item>
          <title>Education conference</title>
          <link>https://example.com/report2</link>
        </item>
      </channel>
    </rss>
    """

    feed_format, count, candidates = parse_feed(
        rss_sample, "Synthetic RSS", "en"
    )

    assert feed_format == "RSS"
    assert count == 3
    assert len(candidates) == 1

    print("RSS parsing and duplicate filtering: PASSED")

    # Verify Atom parsing with fictional metadata
    atom_sample = b"""
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <title>Train derailment in Sylhet</title>
        <link rel="alternate"
              href="https://example.com/report3"/>
        <published>2026-11-18T06:30:00Z</published>
      </entry>
    </feed>
    """

    feed_format, count, candidates = parse_feed(
        atom_sample, "Synthetic Atom", "en"
    )

    assert feed_format == "Atom"
    assert count == 1
    assert len(candidates) == 1

    print("Atom parsing: PASSED")

    # Test configured live feeds
    print("\nLive news discovery")
    print("-" * 60)

    results = discover_accident_reports()

    print(json.dumps(
        results,
        ensure_ascii=False,
        indent=2
    ))


if __name__ == "__main__":
    main()