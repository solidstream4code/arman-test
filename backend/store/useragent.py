"""Lightweight, dependency-free User-Agent parsing (device / browser / OS)."""
import re


def parse_ua(ua):
    ua = ua or ""
    # Device type
    if re.search(r"iPad|Tablet|PlayBook|Silk", ua) or (
        "Android" in ua and "Mobile" not in ua
    ):
        device = "tablet"
    elif re.search(r"Mobi|iPhone|iPod|Android.*Mobile|Windows Phone", ua):
        device = "mobile"
    else:
        device = "desktop"

    # Browser (order matters — Edge/Opera masquerade as Chrome)
    if "Edg/" in ua or "Edge/" in ua:
        browser = "Edge"
    elif "OPR/" in ua or "Opera" in ua:
        browser = "Opera"
    elif "SamsungBrowser" in ua:
        browser = "Samsung Internet"
    elif "Chrome/" in ua and "Chromium" not in ua:
        browser = "Chrome"
    elif "Firefox/" in ua:
        browser = "Firefox"
    elif "Safari/" in ua and "Version/" in ua:
        browser = "Safari"
    else:
        browser = "Other"

    # OS
    if "Windows NT" in ua:
        os_name = "Windows"
    elif re.search(r"iPhone|iPad|iPod", ua):
        os_name = "iOS"
    elif "Mac OS X" in ua:
        os_name = "macOS"
    elif "Android" in ua:
        os_name = "Android"
    elif "Linux" in ua:
        os_name = "Linux"
    else:
        os_name = "Other"

    return device, browser, os_name


def is_bot(ua):
    return bool(
        re.search(
            r"bot|crawler|spider|crawling|facebookexternalhit|slurp|bingpreview|"
            r"headless|monitor|pingdom|lighthouse|gtmetrix|curl|wget|python-requests",
            ua or "",
            re.I,
        )
    )
