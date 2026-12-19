import httpx
import pytest
import pytest_asyncio

from signaldesk.app import app
from signaldesk.data import initialize


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    for key, value in dict(
        SIGNAL_DB=str(tmp_path / "isolated.db"),
        SIGNAL_MODE="offline",
        SLACK_ENABLED="false",
        USAGE_SECRET="test-only",
    ).items():
        monkeypatch.setenv(key, value)
    initialize()


@pytest_asyncio.fixture
async def client():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as c:
        yield c
