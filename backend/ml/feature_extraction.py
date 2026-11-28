"""
URL Feature Extraction Module (Phase 3)

Extracts purely lexical and structural features from a URL string.
IMPORTANT: Every feature extracted here depends ONLY on the URL itself,
ensuring 100% consistency between model training and live user predictions.
"""

from __future__ import annotations

import ipaddress
import re
from typing import Any
from urllib.parse import parse_qs, urlparse

import tldextract

# Configure tldextract to avoid network calls during inference/training
_EXTRACTOR = tldextract.TLDExtract(suffix_list_urls=None)

SUSPICIOUS_KEYWORDS = (
    "login",
    "signin",
    "verify",
    "update",
    "account",
    "secure",
    "banking",
    "paypal",
    "confirm",
    "password",
    "credential",
    "suspend",
    "wallet",
    "support",
    "billing",
    "security",
    "authenticate",
    "recover",
    "unlock",
    "webscr",
)

URL_SHORTENERS = frozenset(
    {
        "bit.ly",
        "tinyurl.com",
        "t.co",
        "goo.gl",
        "ow.ly",
        "is.gd",
        "buff.ly",
        "adf.ly",
        "tiny.cc",
        "rb.gy",
        "cutt.ly",
        "shorturl.at",
        "rebrand.ly",
        "bit.do",
        "mcaf.ee",
        "su.pr",
        "cli.gs",
        "v.gd",
    }
)

SPECIAL_CHARS_PATTERN = re.compile(r"[?=&%$!+*,;_~]")
HEX_ENCODING_PATTERN = re.compile(r"%[0-9a-fA-F]{2}")

FEATURE_NAMES: list[str] = [
    "url_length",
    "has_https",
    "has_ip",
    "num_dots",
    "num_hyphens",
    "num_subdomains",
    "num_special_chars",
    "has_at_symbol",
    "suspicious_keyword_count",
    "is_shortener",
    "domain_length",
    "path_length",
    "query_param_count",
    "digit_count",
    "has_unusual_pattern",
    "digit_ratio",
    "hyphen_in_domain",
    "tld_length",
]

FEATURE_DESCRIPTIONS: dict[str, str] = {
    "url_length": "Total character length of the URL",
    "has_https": "Whether the URL uses HTTPS (1 = Yes, 0 = No)",
    "has_ip": "Whether the hostname is an IP address instead of a domain",
    "num_dots": "Total number of dots (.) in the URL",
    "num_hyphens": "Total number of hyphens (-) in the URL",
    "num_subdomains": "Number of subdomain levels before the registered domain",
    "num_special_chars": "Count of special characters (? = & % $ ! + * , ; _ ~)",
    "has_at_symbol": "Presence of '@' symbol in the URL (can mask real host)",
    "suspicious_keyword_count": "Count of common phishing keywords (e.g., login, verify, secure)",
    "is_shortener": "Whether the domain belongs to a known URL shortening service",
    "domain_length": "Character length of the hostname/domain",
    "path_length": "Character length of the URL path",
    "query_param_count": "Number of query parameters in the URL",
    "digit_count": "Total number of numeric digits (0-9) in the URL",
    "has_unusual_pattern": "Presence of punycode (xn--), double slashes in path, heavy hex encoding, or non-standard port",
    "digit_ratio": "Proportion of digits relative to total URL length",
    "hyphen_in_domain": "Whether the hostname contains a hyphen (-)",
    "tld_length": "Character length of the top-level domain suffix",
}


def normalize_url(raw_url: str) -> str:
    """
    Normalize a URL for consistent comparison and feature extraction.
    - Strips leading/trailing whitespace.
    - Adds 'http://' if no scheme is present.
    - Lowercases scheme and hostname.
    - Removes default ports (:80 for http, :443 for https) and trailing slash on root.
    """
    url = raw_url.strip()
    if not url:
        return ""
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = f"http://{url}"

    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()

    if scheme == "http" and netloc.endswith(":80"):
        netloc = netloc[:-3]
    elif scheme == "https" and netloc.endswith(":443"):
        netloc = netloc[:-4]

    path = parsed.path or ""
    if path == "/":
        path = ""

    normalized = f"{scheme}://{netloc}{path}"
    if parsed.query:
        normalized += f"?{parsed.query}"
    return normalized


def get_registered_domain(url: str) -> str:
    """Extract the registered domain (e.g., 'example.com') for domain-grouped splitting."""
    normalized = normalize_url(url)
    if not normalized:
        return ""
    parsed = urlparse(normalized)
    host = parsed.hostname or ""
    if _is_ip_address(host):
        return host
    ext = _EXTRACTOR(host)
    if ext.domain and ext.suffix:
        return f"{ext.domain}.{ext.suffix}".lower()
    return host.lower()


def _is_ip_address(host: str) -> bool:
    """Return True if host is a valid IPv4 or IPv6 address."""
    if not host:
        return False
    cleaned = host.strip("[]")
    try:
        ipaddress.ip_address(cleaned)
        return True
    except ValueError:
        return False


def extract_url_features(url: str) -> dict[str, Any]:
    """
    Extract all URL-based lexical and structural features from a single URL.
    Returns a dictionary keyed by FEATURE_NAMES.
    """
    normalized = normalize_url(url)
    parsed = urlparse(normalized)
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    query = parsed.query or ""
    lower_url = normalized.lower()

    ext = _EXTRACTOR(host)
    subdomains = [s for s in ext.subdomain.split(".") if s] if ext.subdomain else []
    registered_domain = (
        f"{ext.domain}.{ext.suffix}".lower() if ext.domain and ext.suffix else host
    )

    url_length = len(normalized)
    has_https = 1 if parsed.scheme == "https" else 0
    has_ip = 1 if _is_ip_address(host) else 0
    num_dots = normalized.count(".")
    num_hyphens = normalized.count("-")
    num_subdomains = 0 if has_ip else len(subdomains)
    num_special_chars = len(SPECIAL_CHARS_PATTERN.findall(normalized))
    has_at_symbol = 1 if "@" in normalized else 0
    suspicious_keyword_count = sum(1 for kw in SUSPICIOUS_KEYWORDS if kw in lower_url)
    is_shortener = 1 if registered_domain in URL_SHORTENERS else 0
    domain_length = len(host)
    path_length = len(path)
    query_param_count = len(parse_qs(query, keep_blank_values=True)) if query else 0
    digit_count = sum(1 for ch in normalized if ch.isdigit())

    has_punycode = "xn--" in host
    has_double_slash_in_path = "//" in path
    has_heavy_hex = len(HEX_ENCODING_PATTERN.findall(normalized)) >= 3
    has_nonstandard_port = parsed.port is not None and parsed.port not in (80, 443)
    has_unusual_pattern = (
        1
        if (
            has_punycode
            or has_double_slash_in_path
            or has_heavy_hex
            or has_nonstandard_port
        )
        else 0
    )

    digit_ratio = round(digit_count / max(url_length, 1), 4)
    hyphen_in_domain = 1 if "-" in host else 0
    tld_length = len(ext.suffix) if ext.suffix else 0

    return {
        "url_length": url_length,
        "has_https": has_https,
        "has_ip": has_ip,
        "num_dots": num_dots,
        "num_hyphens": num_hyphens,
        "num_subdomains": num_subdomains,
        "num_special_chars": num_special_chars,
        "has_at_symbol": has_at_symbol,
        "suspicious_keyword_count": suspicious_keyword_count,
        "is_shortener": is_shortener,
        "domain_length": domain_length,
        "path_length": path_length,
        "query_param_count": query_param_count,
        "digit_count": digit_count,
        "has_unusual_pattern": has_unusual_pattern,
        "digit_ratio": digit_ratio,
        "hyphen_in_domain": hyphen_in_domain,
        "tld_length": tld_length,
    }


def extract_features_vector(url: str) -> list[float]:
    """Return an ordered numeric feature vector matching FEATURE_NAMES."""
    features = extract_url_features(url)
    return [float(features[name]) for name in FEATURE_NAMES]
