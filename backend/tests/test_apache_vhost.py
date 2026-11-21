"""Static checks of the production Apache vhost (apache/thedreamerscave-prod.conf).

Apache merges <Location> sections in source order and a LATER matching section
overrides an earlier one. The BFF paths (/api/auth/, /api/revalidate) must
therefore be declared AFTER the generic /api/ section, or they reach Flask:
login would return its tokens in the JSON body and no HttpOnly cookie would be
set. A live probe against a private Apache copy proved the routing; this test
keeps the declaration order and the security headers from regressing.
"""
from pathlib import Path
import re

VHOST = Path(__file__).resolve().parents[2] / "apache" / "thedreamerscave-prod.conf"


def _tls_vhost() -> str:
    text = VHOST.read_text()
    start = text.index("<VirtualHost *:443>")
    return text[start:text.index("</VirtualHost>", start)]


def _location_line(body: str, path: str) -> int:
    lines = body.splitlines()
    hits = [i for i, line in enumerate(lines) if line.strip() == f"<Location {path}>"]
    assert len(hits) == 1, f"expected exactly one <Location {path}>, found {len(hits)}"
    return hits[0]


def _location_block(body: str, path: str) -> str:
    start = body.index(f"<Location {path}>")
    return body[start:body.index("</Location>", start)]


def test_bff_locations_follow_the_generic_api_location():
    body = _tls_vhost()
    generic = _location_line(body, "/api/")
    assert generic < _location_line(body, "/api/auth/")
    assert generic < _location_line(body, "/api/revalidate")


def test_bff_locations_proxy_to_nuxt_and_generic_api_to_flask():
    body = _tls_vhost()
    assert "ProxyPass        http://127.0.0.1:9501/api/auth/" in _location_block(body, "/api/auth/")
    assert "ProxyPass        http://127.0.0.1:9501/api/revalidate" in _location_block(body, "/api/revalidate")
    assert re.search(r"ProxyPass\s+http://127\.0\.0\.1:9500/api/ timeout=60", _location_block(body, "/api/"))
    assert not re.search(r"^\s*ProxyTimeout\b", _location_block(body, "/api/"), re.M)


def test_csp_and_hsts_are_set_for_the_site_and_csp_is_unset_for_trullo():
    body = _tls_vhost()
    head = body[:body.index("<Location")]
    assert re.search(r'^\s*Header always set Content-Security-Policy "default-src \'self\';', head, re.M)
    assert re.search(r'^\s*Header always set Strict-Transport-Security "max-age=31536000"$', head, re.M)
    assert "Header always unset Content-Security-Policy" in _location_block(body, "/trullo")
