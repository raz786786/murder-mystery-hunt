import ipaddress
import re
import time
from collections import defaultdict, deque
from urllib.parse import urlparse

from fastapi import HTTPException, Request, status

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB (safe under Vercel & fast on mobile)

# Magic byte signatures for safe raster images only (blocks SVG/HTML/JS/EXE)
_JPEG_MAGIC = b"\xff\xd8\xff"
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_GIF_MAGICS = (b"GIF87a", b"GIF89a")


def validate_image_upload(content: bytes, content_type: str | None) -> str:
    """
    Validate uploaded image size, MIME type, and actual magic bytes.
    Returns normalized safe MIME type or raises HTTPException.
    """
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image exceeds 5MB limit. Please compress or retake.",
        )

    mime = (content_type or "").split(";")[0].strip().lower()
    if mime == "image/svg+xml" or (mime and not mime.startswith("image/")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only raster image files (JPG, PNG, WEBP) are accepted.",
        )

    if content.startswith(_JPEG_MAGIC):
        return "image/jpeg"
    if content.startswith(_PNG_MAGIC):
        return "image/png"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    if content.startswith(_GIF_MAGICS):
        return "image/gif"

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid image file signature. Only genuine JPG, PNG, WEBP, or GIF images are allowed.",
    )


def validate_external_image_url(url: str) -> str:
    """
    Prevent SSRF and XSS (javascript:) in Admin-supplied image URLs.
    Allows only https:// public URLs (or safe data:image/ in local demo mode).
    """
    clean = (url or "").strip()
    if not clean:
        raise HTTPException(status_code=400, detail="Image URL cannot be empty.")

    if clean.startswith("data:image/jpeg;base64,") or clean.startswith("data:image/png;base64,") or clean.startswith("data:image/webp;base64,"):
        return clean

    parsed = urlparse(clean)
    if parsed.scheme != "https":
        raise HTTPException(status_code=400, detail="Image URLs must use https://.")
    host = (parsed.hostname or "").lower()
    if not host or host in ("localhost", "0.0.0.0") or host.endswith(".local") or host.endswith(".internal"):
        raise HTTPException(status_code=400, detail="Private or local hostnames are not allowed in image URLs.")

    # Block raw private/loopback/link-local/metadata IP addresses (SSRF protection)
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise HTTPException(status_code=400, detail="Private or reserved IP addresses are not allowed.")
    except ValueError:
        pass  # Normal domain name

    return clean


def sanitize_postgrest_ilike(value: str) -> str:
    """Strip PostgREST wildcard/control characters to prevent filter injection."""
    return re.sub(r"[*,()%\\]", "", value.strip())


class SlidingWindowRateLimiter:
    """Lightweight in-memory sliding-window rate limiter per (key, client_ip)."""

    def __init__(self) -> None:
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        self._hits.clear()

    def check(self, key: str, client_ip: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        bucket = self._hits[(key, client_ip)]
        cutoff = now - window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            retry_after = max(1, int(window_seconds - (now - bucket[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many attempts. Please wait {retry_after}s and try again.",
                headers={"Retry-After": str(retry_after)},
            )
        bucket.append(now)


rate_limiter = SlidingWindowRateLimiter()


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(key: str, max_requests: int, window_seconds: int):
    def _dep(request: Request) -> None:
        ip = get_client_ip(request)
        rate_limiter.check(key, ip, max_requests, window_seconds)

    return _dep
