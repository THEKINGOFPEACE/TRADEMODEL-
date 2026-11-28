"""
Internet News & Market Sentiment Analyzer
Pulls live real-time financial news headlines and computes sentiment scores
using an asset-tailored financial lexicon.
"""

import re
import urllib.parse
import xml.etree.ElementTree as ET

try:
    import curl_cffi.requests as req_session
except ImportError:
    import requests as req_session

BULLISH_LEXICON = {
    # Strong (+2)
    "surge": 2, "surges": 2, "surging": 2, "skyrocket": 2, "skyrockets": 2, "breakout": 2,
    "all-time high": 2, "record high": 2, "massive gain": 2, "bull run": 2, "doubled down": 2,
    "capitulation low": 2, "outperform": 2, "blowout": 2,
    # Moderate (+1)
    "gain": 1, "gains": 1, "gaining": 1, "rally": 1, "rallies": 1, "climb": 1, "climbs": 1,
    "jump": 1, "jumps": 1, "rebound": 1, "rebounds": 1, "positive": 1, "upgrade": 1, "upgraded": 1,
    "beat": 1, "beats": 1, "growth": 1, "growing": 1, "profit": 1, "profitable": 1, "dividend": 1,
    "expansion": 1, "bullish": 1, "buy": 1, "innovation": 1, "partnership": 1, "adoption": 1,
    "inflows": 1, "green": 1, "optimism": 1, "milestone": 1, "accumulate": 1, "soar": 1, "soaring": 1,
}

BEARISH_LEXICON = {
    # Strong (-2)
    "crash": -2, "crashes": -2, "crashing": -2, "plunge": -2, "plunges": -2, "plunging": -2,
    "collapse": -2, "collapses": -2, "bankruptcy": -2, "liquidation": -2, "fraud": -2,
    "investigation": -2, "selloff": -2, "capitulation": -2, "plummet": -2, "bloodbath": -2,
    # Moderate (-1)
    "drop": -1, "drops": -1, "dropping": -1, "fall": -1, "falls": -1, "falling": -1,
    "loss": -1, "losses": -1, "decline": -1, "declines": -1, "declining": -1, "bearish": -1,
    "downgrade": -1, "downgraded": -1, "warning": -1, "struggle": -1, "struggles": -1,
    "delay": -1, "headwind": -1, "slump": -1, "recession": -1, "inflation": -1, "risk": -1,
    "deficit": -1, "outflows": -1, "sell": -1, "fears": -1, "dump": -1, "lawsuit": -1, "tumbles": -1,
}


def score_text(text: str) -> tuple[float, str]:
    """
    Computes a sentiment score (-1.0 to 1.0) and badge for a given headline.
    """
    lower = text.lower()
    score = 0
    words = re.findall(r"\b[a-z0-9\-]+\b", lower)

    for word, weight in BULLISH_LEXICON.items():
        if word in lower:
            score += weight

    for word, weight in BEARISH_LEXICON.items():
        if word in lower:
            score += weight

    if score > 0:
        return min(round(score / 3.0, 2), 1.0), "BULLISH"
    elif score < 0:
        return max(round(score / 3.0, 2), -1.0), "BEARISH"
    else:
        return 0.0, "NEUTRAL"


def fetch_internet_sentiment(symbol: str, asset_name: str = "") -> dict:
    """
    Fetches the latest online news for the asset from Google News RSS and analyzes market sentiment.
    Cleans exchange tickers (e.g. .NS, .BO, -USD, =F) for maximum headline discovery.
    """
    clean_sym = symbol.replace(".NS", "").replace(".BO", "").replace("-USD", "").replace("=F", "").replace("^", "")
    clean_name = asset_name
    if "-" in clean_name and clean_name.isupper():
        clean_name = clean_name.split("-")[-1]

    # Generate search queries to try
    queries = [
        f"{clean_name} {clean_sym} market news".strip(),
        f"{clean_name} news".strip(),
        f"{clean_sym} stock news".strip(),
    ]

    news_items = []
    bull_count = 0
    bear_count = 0
    neutral_count = 0
    total_score = 0.0

    for search_query in queries:
        try:
            encoded = urllib.parse.quote(search_query)
            url = f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en"
            resp = req_session.get(url, verify=False, timeout=5)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                items = root.findall(".//item")[:10]

                if items:
                    for item in items:
                        raw_title = item.find("title").text if item.find("title") is not None else ""
                        link = item.find("link").text if item.find("link") is not None else ""
                        pub_date = item.find("pubDate").text if item.find("pubDate") is not None else ""

                        publisher = "Financial News"
                        clean_title = raw_title
                        if " - " in raw_title:
                            parts = raw_title.rsplit(" - ", 1)
                            clean_title = parts[0]
                            publisher = parts[1]

                        sentiment_score, badge = score_text(clean_title)
                        total_score += sentiment_score

                        if badge == "BULLISH":
                            bull_count += 1
                        elif badge == "BEARISH":
                            bear_count += 1
                        else:
                            neutral_count += 1

                        news_items.append({
                            "title": clean_title,
                            "publisher": publisher,
                            "pub_date": pub_date,
                            "link": link,
                            "score": sentiment_score,
                            "badge": badge,
                        })
                    # Found news items, break query loop
                    break
        except Exception:
            continue

    total_articles = len(news_items)
    if total_articles > 0:
        avg_score = total_score / total_articles
        # Normalize into -100 to +100
        net_sentiment_score = int(round(avg_score * 100))
    else:
        net_sentiment_score = 0
        avg_score = 0.0

    if net_sentiment_score >= 20:
        overall_sentiment = "BULLISH"
    elif net_sentiment_score <= -20:
        overall_sentiment = "BEARISH"
    else:
        overall_sentiment = "NEUTRAL / BALANCED"

    bull_pct = round((bull_count / max(total_articles, 1)) * 100, 1)
    bear_pct = round((bear_count / max(total_articles, 1)) * 100, 1)
    neutral_pct = round((neutral_count / max(total_articles, 1)) * 100, 1)

    return {
        "sentiment_score": net_sentiment_score,
        "overall_sentiment": overall_sentiment,
        "bullish_pct": bull_pct,
        "bearish_pct": bear_pct,
        "neutral_pct": neutral_pct,
        "article_count": total_articles,
        "articles": news_items[:6],
    }


if __name__ == "__main__":
    res = fetch_internet_sentiment("BTC-USD", "Bitcoin")
    print("Sentiment Score:", res["sentiment_score"], res["overall_sentiment"])
    print("Bullish %:", res["bullish_pct"], "Bearish %:", res["bearish_pct"])
    for a in res["articles"][:3]:
        print(f"[{a['badge']}] {a['title']} ({a['publisher']})")
