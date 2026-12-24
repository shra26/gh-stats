import pytest

from common.colors import fallback_color, is_valid_gradient
from fetchers.wakatime_fetcher import fetch_wakatime
import handler


def test_gradient_angle_must_be_numeric():
    bad = 'x" onload="alert(1)'
    assert not is_valid_gradient([bad, "fff", "000"])
    assert fallback_color(f"{bad},fff,000", "#123456") == "#123456"
    assert fallback_color("45,fff,000", "#123456") == ["45", "fff", "000"]


@pytest.mark.parametrize("domain", ["169.254.169.254", "evil.example", "wakatime.com.evil.example"])
def test_wakatime_rejects_unlisted_domain(domain):
    with pytest.raises(ValueError):
        fetch_wakatime("bob", api_domain=domain)


@pytest.mark.parametrize("user", ["../x", "a/b", "a?b", ""])
def test_wakatime_rejects_bad_username(user):
    with pytest.raises(ValueError):
        fetch_wakatime(user)


def test_response_has_security_headers():
    r = handler._svg_response("<svg/>", 60)
    assert "default-src 'none'" in r["headers"]["content-security-policy"]
    assert r["headers"]["x-content-type-options"] == "nosniff"
