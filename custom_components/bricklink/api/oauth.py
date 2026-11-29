"""OAuth 1.0a HMAC-SHA1 request signing (RFC 5849), as BrickLink requires.

Kept in-house so the integration needs no extra PyPI packages.
"""

from __future__ import annotations

import base64
from collections.abc import Mapping
import hashlib
import hmac
import secrets
import time
from urllib.parse import quote, urlsplit, urlunsplit


def _enc(value: str) -> str:
    """Percent-encode per RFC 5849 section 3.6 (RFC 3986 unreserved set)."""
    return quote(value, safe="~")


def signature_base_string(method: str, url: str, params: Mapping[str, str]) -> str:
    """Build the signature base string from the method, URL and all params."""
    parts = urlsplit(url)
    base_url = urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), parts.path, "", "")
    )
    normalized = "&".join(
        f"{k}={v}" for k, v in sorted((_enc(k), _enc(v)) for k, v in params.items())
    )
    return "&".join((method.upper(), _enc(base_url), _enc(normalized)))


def sign(base_string: str, consumer_secret: str, token_secret: str) -> str:
    """Return the base64 HMAC-SHA1 signature of the base string."""
    key = f"{_enc(consumer_secret)}&{_enc(token_secret)}".encode()
    digest = hmac.new(key, base_string.encode(), hashlib.sha1).digest()
    return base64.b64encode(digest).decode()


def authorization_header(
    method: str,
    url: str,
    query: Mapping[str, str],
    *,
    consumer_key: str,
    consumer_secret: str,
    token: str,
    token_secret: str,
    nonce: str | None = None,
    timestamp: str | None = None,
) -> str:
    """Return the value of the Authorization header for one request."""
    oauth_params = {
        "oauth_consumer_key": consumer_key,
        "oauth_nonce": nonce or secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": timestamp or str(int(time.time())),
        "oauth_token": token,
        "oauth_version": "1.0",
    }
    base = signature_base_string(method, url, {**query, **oauth_params})
    oauth_params["oauth_signature"] = sign(base, consumer_secret, token_secret)
    return "OAuth " + ", ".join(
        f'{_enc(k)}="{_enc(v)}"' for k, v in sorted(oauth_params.items())
    )
