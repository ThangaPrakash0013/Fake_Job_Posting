"""
Optional advanced feature: fetch a publicly accessible job posting URL and
extract its content for analysis.

Safety constraints (see project requirement #19, Security):
  - Only http/https schemes are allowed.
  - Requests to loopback, link-local, and private-network addresses are
    blocked (basic SSRF protection) by resolving the hostname and checking
    the IP before connecting.
  - Response size is capped; requests time out quickly.
  - We do NOT bypass authentication, paywalls, or robots.txt — if the page
    is not publicly readable, extraction simply fails gracefully and the
    user is told to paste the text instead.
"""
from __future__ import annotations

import ipaddress
import logging
import socket
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class URLFetchError(Exception):
    pass


def _validate_public_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise URLFetchError("Only http/https URLs are supported.")
    if not parsed.hostname:
        raise URLFetchError("URL does not contain a valid hostname.")

    try:
        addrs = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror:
        raise URLFetchError("Could not resolve the hostname.")

    for family, _, _, _, sockaddr in addrs:
        ip_str = sockaddr[0]
        ip = ipaddress.ip_address(ip_str)
        if (
            ip.is_private or ip.is_loopback or ip.is_link_local
            or ip.is_multicast or ip.is_reserved or ip.is_unspecified
        ):
            raise URLFetchError("Refusing to fetch a URL that resolves to a private/internal address.")

    return url


def fetch_job_posting_text(url: str) -> dict:
    """
    Fetch a public job posting page and extract a best-effort title +
    description using simple readability heuristics (largest text block).

    Returns {"title": str, "description": str, "raw_length": int}
    Raises URLFetchError on any failure — callers should fall back to
    asking the user to paste the text directly.
    """
    settings = get_settings()
    if not settings.ENABLE_URL_ANALYSIS:
        raise URLFetchError("URL analysis is disabled on this deployment.")

    _validate_public_url(url)

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; FakeJobDetectorBot/1.0; +https://example.com/bot)"
    }
    try:
        with httpx.Client(follow_redirects=True, timeout=settings.URL_FETCH_TIMEOUT_SECONDS,
                           headers=headers) as client:
            with client.stream("GET", url) as resp:
                if resp.status_code >= 400:
                    raise URLFetchError(f"The page returned HTTP {resp.status_code}.")
                content_type = resp.headers.get("content-type", "")
                if "text/html" not in content_type and "text/plain" not in content_type:
                    raise URLFetchError("URL does not point to an HTML page.")

                chunks = []
                total = 0
                for chunk in resp.iter_bytes():
                    total += len(chunk)
                    if total > settings.URL_FETCH_MAX_BYTES:
                        break
                    chunks.append(chunk)
                html = b"".join(chunks).decode(resp.encoding or "utf-8", errors="ignore")
    except httpx.TimeoutException:
        raise URLFetchError("The request to fetch this URL timed out.")
    except httpx.RequestError as e:
        raise URLFetchError(f"Could not reach this URL: {e}")

    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()

    title = ""
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    h1 = soup.find("h1")
    if h1 and h1.get_text(strip=True):
        title = h1.get_text(strip=True)

    # Heuristic: pick the container with the most visible text as the
    # "main content" block (a lightweight readability approach).
    candidates = soup.find_all(["article", "main", "div", "section"])
    best_text = ""
    for c in candidates:
        text = c.get_text(separator="\n", strip=True)
        if len(text) > len(best_text):
            best_text = text
    if not best_text:
        best_text = soup.get_text(separator="\n", strip=True)

    description = best_text[:settings.MAX_TEXT_FIELD_LENGTH]

    if not description.strip():
        raise URLFetchError(
            "Could not extract readable job posting content from this page. "
            "Please paste the job description text directly instead."
        )

    return {"title": title, "description": description, "raw_length": len(html)}
