"""Unit tests: small pure functions (no database, no network)."""
import pytest

from store.geo import is_public_ip
from store.useragent import is_bot, parse_ua

IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
ANDROID_TABLET = ("Mozilla/5.0 (Linux; Android 14; SM-X710) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
WINDOWS_EDGE = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/130.0 Safari/537.36 Edg/130.0")
MAC_FIREFOX = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.5; rv:132.0) Gecko/20100101 Firefox/132.0"


@pytest.mark.parametrize(
    "ua, expected",
    [
        (IPHONE, ("mobile", "Safari", "iOS")),
        (ANDROID_TABLET, ("tablet", "Chrome", "Android")),
        (WINDOWS_EDGE, ("desktop", "Edge", "Windows")),  # Edge must not be reported as Chrome
        (MAC_FIREFOX, ("desktop", "Firefox", "macOS")),
        ("", ("desktop", "Other", "Other")),
        (None, ("desktop", "Other", "Other")),
    ],
)
def test_parse_ua(ua, expected):
    assert parse_ua(ua) == expected


@pytest.mark.parametrize(
    "ua, bot",
    [
        ("Googlebot/2.1 (+http://www.google.com/bot.html)", True),
        ("curl/8.7.1", True),
        ("python-requests/2.32", True),
        (IPHONE, False),
        (None, False),
    ],
)
def test_is_bot(ua, bot):
    assert is_bot(ua) is bot


@pytest.mark.parametrize(
    "ip, public",
    [
        ("102.89.32.10", True),      # a public address
        ("8.8.8.8", True),
        ("10.244.1.7", False),       # Pod IP in our kind cluster
        ("192.168.1.20", False),
        ("127.0.0.1", False),
        ("::1", False),
        ("not-an-ip", False),
        ("", False),
    ],
)
def test_is_public_ip(ip, public):
    assert is_public_ip(ip) is public
