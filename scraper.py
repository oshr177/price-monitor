"""Fetch product pages and extract prices, politely and within robots.txt rules.

Design goals (these are also selling points to clients):
- Respect every site's robots.txt before fetching anything.
- Identify ourselves honestly with a real User-Agent.
- Rate-limit between requests (handled in price_monitor.py).
- Fail safe: if we cannot even reach a site's robots.txt, we skip it.
"""
import re
import logging
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# One RobotFileParser per domain so we only fetch robots.txt once per run.
_robots_cache = {}


def _get_robot_parser(base, user_agent):
    """Return a RobotFileParser for `base`, or None if robots.txt is unreachable.

    - Network error reaching robots.txt -> None (caller will skip, to be safe).
    - 4xx (no robots.txt published)      -> allow everything (web standard).
    - 200                                -> parse and honor the real rules.
    """
    rp = RobotFileParser()
    robots_url = f"{base}/robots.txt"
    try:
        resp = requests.get(robots_url, headers={"User-Agent": user_agent}, timeout=10)
    except requests.RequestException as e:
        logger.warning("Could not reach %s (%s); skipping this site to be safe.", robots_url, e)
        return None
    if resp.status_code >= 400:
        rp.parse([])  # no rules published == nothing disallowed
    else:
        rp.parse(resp.text.splitlines())
    return rp


def _can_fetch(url, user_agent):
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    if base not in _robots_cache:
        _robots_cache[base] = _get_robot_parser(base, user_agent)
    rp = _robots_cache[base]
    if rp is None:
        return False
    return rp.can_fetch(user_agent, url)


# Matches the first number-ish chunk, e.g. "1,234.56" inside "$1,234.56 only!"
_PRICE_RE = re.compile(r"\d[\d.,\s]*\d|\d")


def parse_price(text):
    """Extract a float from messy price text: '$1,234.56', 'RM 99.00', '¥1,980', '1.299,00 €'."""
    if text is None:
        return None
    cleaned = text.replace("\xa0", " ")
    m = _PRICE_RE.search(cleaned)
    if not m:
        return None
    raw = m.group(0).strip().replace(" ", "")

    if "," in raw and "." in raw:
        # The separator that appears last is the decimal separator.
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")  # European: 1.299,00
        else:
            raw = raw.replace(",", "")                    # US: 1,299.00
    elif "," in raw:
        # ",99" looks like a decimal; "1,980" looks like a thousands group.
        raw = raw.replace(",", ".") if re.search(r",\d{1,2}$", raw) else raw.replace(",", "")

    try:
        return float(raw)
    except ValueError:
        return None


def fetch_price(product, user_agent, timeout=20):
    """Fetch one product's page and return its parsed price (float) or None."""
    url = product["url"]
    if not _can_fetch(url, user_agent):
        logger.warning("robots.txt disallows (or blocks) %s -- skipping.", url)
        return None

    resp = requests.get(url, headers={"User-Agent": user_agent}, timeout=timeout)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "lxml")
    el = soup.select_one(product["selector"])
    if el is None:
        logger.warning("Selector '%s' matched nothing on %s", product["selector"], url)
        return None

    # Price may live in an attribute (e.g. data-price) or in the element text.
    attr = product.get("attribute")
    text = el.get(attr) if attr else el.get_text()
    return parse_price(text)
