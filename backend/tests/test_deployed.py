"""Smoke test of a deployed environment on Railway.

Runs only when DEPLOY_FRONTEND_URL and DEPLOY_BACKEND_URL point at a deployment, e.g.
`DEPLOY_FRONTEND_URL=https://... DEPLOY_BACKEND_URL=https://... uv run pytest tests/test_deployed.py`.
Kept out of test_e2e.py because that module is skipped without a local Supabase setup.
"""

import os

import httpx
import pytest

FRONTEND = os.environ.get("DEPLOY_FRONTEND_URL", "").rstrip("/")
BACKEND = os.environ.get("DEPLOY_BACKEND_URL", "").rstrip("/")

pytestmark = pytest.mark.skipif(not (FRONTEND and BACKEND), reason="DEPLOY_FRONTEND_URL / DEPLOY_BACKEND_URL not set")


def preflight(origin: str) -> httpx.Response:
    headers = {"Origin": origin, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"}
    return httpx.options(f"{BACKEND}/v1/catalog", headers=headers, timeout=20)


def test_backend_is_healthy():
    response = httpx.get(f"{BACKEND}/health", timeout=20)
    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"status": "ok"}, "error": None}


def test_frontend_config_points_at_this_backend_and_is_not_cached():
    response = httpx.get(f"{FRONTEND}/js/config.js", timeout=20)
    assert response.status_code == 200
    assert f'apiUrl: "{BACKEND}"' in response.text
    assert "no-store" in response.headers.get("cache-control", "")


def test_frontend_sends_security_headers_and_hides_private_files():
    response = httpx.get(f"{FRONTEND}/auth.html", timeout=20)
    assert response.status_code == 200
    assert "frame-ancestors 'none'" in response.headers.get("content-security-policy", "")
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert "strict-transport-security" in response.headers
    assert "server" not in response.headers or "caddy" not in response.headers["server"].lower()
    for path in ["/package.json", "/Dockerfile", "/docker-entrypoint.sh", "/tests/plan.test.js", "/js/"]:
        assert httpx.get(f"{FRONTEND}{path}", timeout=20).status_code == 404, path


def test_cors_allows_only_this_frontend():
    allowed = preflight(FRONTEND)
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == FRONTEND
    for origin in ["https://evil.example", "https://someone-else.up.railway.app", "null", FRONTEND + ".evil.example"]:
        denied = preflight(origin)
        assert denied.headers.get("access-control-allow-origin") is None, origin


def test_protected_route_refuses_anonymous_and_forged_tokens():
    assert httpx.get(f"{BACKEND}/v1/me", timeout=20).status_code == 401
    forged = httpx.get(f"{BACKEND}/v1/me", headers={"Authorization": "Bearer not.a.jwt"}, timeout=20)
    assert forged.status_code == 401


def test_sign_in_page_loads_in_a_browser_without_errors(page):
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    # The pages declare no icon, so the browser's own /favicon.ico request 404s; that is not an app error.
    page.on(
        "console",
        lambda message: message.type == "error"
        and "favicon" not in message.location.get("url", "")
        and errors.append(message.text),
    )
    page.goto(f"{FRONTEND}/auth.html")
    page.wait_for_load_state("networkidle")
    assert page.locator("form").first.is_visible()
    assert errors == []
