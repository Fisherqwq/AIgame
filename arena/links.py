from __future__ import annotations

import ipaddress
import logging
import re
import unicodedata
from urllib.parse import quote, unquote, urlencode, urlsplit, urlunsplit

from .config import get_site, settings

logger = logging.getLogger("arena.links")
_seen_base: tuple[str, str] | None = None


def normalize_base(value: str) -> str:
    if not isinstance(value, str) or not value or len(value) > 2048:
        raise ValueError("Invalid public base")
    decoded = value
    for _ in range(3):
        if any(c.isspace() or unicodedata.category(c).startswith("C") for c in decoded) or "\\" in decoded:
            raise ValueError("Invalid public base")
        decoded = unquote(decoded)
    try:
        parts = urlsplit(value)
        port = parts.port
        host = parts.hostname
    except (ValueError, UnicodeError):
        raise ValueError("Invalid public base") from None
    if parts.scheme.lower() not in ("http", "https") or not host or parts.username is not None or parts.password is not None or parts.query or parts.fragment:
        raise ValueError("Invalid public base")
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("Invalid public base")
    try:
        address = ipaddress.ip_address(host)
        authority = "[" + str(address) + "]" if address.version == 6 else str(address)
    except ValueError:
        try:
            authority = host.encode("idna").decode("ascii").lower().rstrip(".")
        except UnicodeError:
            raise ValueError("Invalid public base") from None
        if len(authority) > 253 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in authority.split(".")):
            raise ValueError("Invalid public base")
    if port is not None:
        authority += ":" + str(port)
    if re.search(r"%(?![0-9a-fA-F]{2})", parts.path):
        raise ValueError("Invalid public base")
    path = unquote(parts.path)
    segments = [s for s in path.split("/") if s]
    if any(s in (".", "..") for s in segments):
        raise ValueError("Invalid public base")
    path = "/" + "/".join(quote(s, safe="-._~") for s in segments) if segments else ""
    return urlunsplit((parts.scheme.lower(), authority, path, "", ""))


def request_prefix(request) -> str:
    return request.scope.get("root_path", "").rstrip("/")


def effective_base(request) -> tuple[str, str]:
    global _seen_base
    site = get_site()
    if site["public_base_url"]:
        result = normalize_base(site["public_base_url"]), "Admin 保存值"
    elif settings.public_base_url:
        result = normalize_base(settings.public_base_url), "环境变量"
    else:
        scheme = getattr(request.state, "public_scheme", request.scope.get("scheme", "https"))
        # The transport authority is authoritative unless a verified proxy supplied it.
        host = getattr(request.state, "verified_host", "")
        if not host:
            server = request.scope.get("server") or ("localhost", settings.port)
            name, port = server[0], server[1]
            host = f"[{name}]" if ":" in name else name
            if port and port != (443 if scheme == "https" else 80):
                host += ":" + str(port)
        result = normalize_base(f"{scheme}://{host}{request_prefix(request)}"), "请求 Host"
    if result != _seen_base:
        logger.info("Public base: %s (source: %s)", *result)
        _seen_base = result
    return result


def room_urls(room_id: str, ai_token: str, base: str, watch_token: str | None = None) -> dict:
    base = normalize_base(base)
    watch_url = base + "/watch?" + urlencode({"room": room_id})
    if watch_token:
        watch_url += "#" + urlencode({"watch": watch_token})
    return {"invite_url": base + "/join?" + urlencode({"room": room_id, "token": ai_token}),
            "watch_url": watch_url}
