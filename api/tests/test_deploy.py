"""Settings that only matter on the hosting platform. No database needed."""

import tomllib

import pytest
from fastapi.testclient import TestClient

from api.settings import Settings
from etl import settings as etl_settings

LOCAL = "postgresql+psycopg://u:p%40ss@host/db?sslmode=require"


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_hosting_database_urls_use_the_installed_driver(monkeypatch, scheme):
    url = f"{scheme}://u:p%40ss@host/db?sslmode=require"
    monkeypatch.setenv("DATABASE_URL", url)
    assert Settings().database_url == LOCAL
    assert etl_settings.database_url() == LOCAL


def test_api_works_under_a_path_prefix(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", LOCAL)
    from api.db import get_conn
    from api.main import app

    monkeypatch.setitem(app.dependency_overrides, get_conn, lambda: None)
    # What api/vercel.py does, undone after the test because the app object is shared.
    monkeypatch.setattr(app, "root_path", "/api")
    client = TestClient(app)
    assert client.get("/api/openapi.json").json()["servers"] == [{"url": "/api"}]
    assert "/api/openapi.json" in client.get("/api/docs").text
    # 422 comes from the /flights route itself, so the prefix was removed.
    assert client.get("/api/flights", params={"window_days": 3}).status_code == 422


def test_vercel_installs_the_api_requirements():
    root = etl_settings.REPO_ROOT
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    lines = (root / "api/requirements.txt").read_text(encoding="utf-8").splitlines()
    assert project["dependencies"] == [x for x in lines if x and not x.startswith("#")]
