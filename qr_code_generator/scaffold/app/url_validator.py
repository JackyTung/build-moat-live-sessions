from urllib.parse import urlparse

MAX_URL_LENGTH = 2048

BLOCKED_DOMAINS = {
    "evil.com",
    "malware.example.com",
    "phishing.example.com",
}


def is_blocked_domain(hostname: str | None) -> bool:
    if hostname is None:
        return True
    return hostname.lower() in BLOCKED_DOMAINS


def validate_url(url: str) -> str:
    """Format check, normalization, and blocklist validation."""
    normalized_input = url.strip()

    if len(normalized_input) > MAX_URL_LENGTH:
        raise ValueError("URL exceeds max length")

    parsed = urlparse(normalized_input)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Invalid scheme")

    if is_blocked_domain(parsed.hostname):
        raise ValueError("URL is on blocklist")

    normalized = normalized_input.lower().rstrip("/")
    if parsed.scheme == "http":
        normalized = normalized.replace("http://", "https://", 1)

    return normalized
