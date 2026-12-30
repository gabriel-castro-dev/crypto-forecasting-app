"""Disposable Postgres and PostgREST, to prove what only the database can guarantee.

Off by default, because the suite runs offline and without Docker. To run:
``INVESTCLARO_DB_TESTS=1 uv run pytest tests/database``.
"""

import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import jwt
import pytest
from postgrest import SyncPostgrestClient

_SERVER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_SERVER))
sys.path.insert(0, str(_SERVER / "tests" / "portfolio"))

_MIGRATIONS = _SERVER.parent / "supabase" / "migrations"
_SECRET = "segredo-local-de-teste-com-mais-de-32-letras"
_NEEDED = (
    "b3_market_data",
    "asset_forecasts",
    "b3_corporate_events",
    "portfolios",
    "_news",
    "orders",
    "fixed_income",
    "_funds",
    "notifications",
)


def pytest_collection_modifyitems(items):
    if not os.environ.get("INVESTCLARO_DB_TESTS"):
        for item in items:
            if Path(__file__).parent in item.path.parents:
                item.add_marker(pytest.mark.skip(reason="INVESTCLARO_DB_TESTS não definida"))


def _docker(*args: str, stdin: str | None = None) -> str:
    done = subprocess.run(
        ["docker", *args], input=stdin, capture_output=True, text=True, encoding="utf-8"
    )
    if done.returncode:
        raise RuntimeError(done.stderr)
    return done.stdout.strip()


class Database:
    def __init__(self, container: str, url: str):
        self._container = container
        self._url = url

    def sql(self, script: str) -> str:
        """Run as the owner of the database, outside RLS."""
        return _docker(
            *("exec", "-i", self._container, "psql", "-U", "postgres", "-At"),
            *("-v", "ON_ERROR_STOP=1", "-f", "-"),
            stdin=script,
        )

    def client(self, role: str, sub: str | None = None) -> SyncPostgrestClient:
        claims = {"role": role, "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
        token = jwt.encode(claims | ({"sub": sub} if sub else {}), _SECRET, "HS256")
        return SyncPostgrestClient(self._url, headers={"Authorization": f"Bearer {token}"})

    def new_person(self) -> tuple[str, SyncPostgrestClient]:
        sub = str(uuid.uuid4())
        self.sql(f"insert into auth.users values ('{sub}', '{sub}@example.com')")
        return sub, self.client("authenticated", sub)


@pytest.fixture(autouse=True)
def no_market_source(monkeypatch):
    """Assets without stored prices would be read from the real source."""
    from app.market_data.providers.yahoo import YahooQuotes

    monkeypatch.setattr(YahooQuotes, "fetch_past_closes", lambda _self, _symbols: {})


@pytest.fixture(scope="session")
def database():
    suffix = uuid.uuid4().hex[:8]
    network, postgres, rest = (f"investclaro-{kind}-{suffix}" for kind in ("net", "pg", "rest"))
    try:
        _docker("network", "create", network)
        _docker(
            *("run", "-d", "--name", postgres, "--network", network, "--memory", "512m"),
            *("-e", "POSTGRES_PASSWORD=local", "postgres:17-alpine"),
        )
        database = Database(postgres, "")
        _wait(lambda: _docker("logs", postgres).count("PostgreSQL init process complete") == 1)
        _wait(lambda: database.sql("select 1") == "1")
        database.sql((Path(__file__).parent / "supabase_stub.sql").read_text("utf-8"))
        for migration in sorted(_MIGRATIONS.glob("*.sql")):
            if any(name in migration.name for name in _NEEDED):
                database.sql(migration.read_text("utf-8"))
        _docker(
            *("run", "-d", "--name", rest, "--network", network, "--memory", "256m"),
            *("-p", "127.0.0.1:0:3000"),
            *("-e", f"PGRST_DB_URI=postgres://authenticator:local@{postgres}:5432/postgres"),
            *("-e", "PGRST_DB_ANON_ROLE=anon", "-e", f"PGRST_JWT_SECRET={_SECRET}"),
            *("-e", "PGRST_DB_MAX_ROWS=1000", "postgrest/postgrest:v13.0.4"),
        )
        database._url = f"http://{_docker('port', rest, '3000').splitlines()[0]}"
        _wait(lambda: httpx.get(database._url).status_code == 200)
        yield database
    finally:
        for command in (("rm", "-f", "-v", rest, postgres), ("network", "rm", network)):
            subprocess.run(["docker", *command], capture_output=True)


def _wait(ready, attempts: int = 60) -> None:
    for _ in range(attempts):
        try:
            if ready():
                return
        except (RuntimeError, httpx.HTTPError):
            pass
        time.sleep(0.5)
    raise TimeoutError("O contêiner não ficou pronto")
