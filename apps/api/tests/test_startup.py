import pytest
from httpx import ASGITransport, AsyncClient

import app.main as main_module
from app.main import app, lifespan


@pytest.mark.asyncio
async def test_lifespan_does_not_raise_when_db_down(monkeypatch) -> None:
    """Sem Postgres por perto, o startup não pode derrubar o processo
    (antes: RuntimeError -> uvicorn saía com status 3 -> loop no Render)."""
    monkeypatch.setattr(main_module, "_DB_INIT_ATTEMPTS", 1)
    monkeypatch.setattr(main_module, "_DB_INIT_TIMEOUT_S", 5.0)
    async with lifespan(app):
        pass
    assert main_module.DB_READY is False


@pytest.mark.asyncio
async def test_ready_returns_503_when_db_down(monkeypatch) -> None:
    monkeypatch.setattr(main_module, "_DB_INIT_ATTEMPTS", 1)
    monkeypatch.setattr(main_module, "_DB_INIT_TIMEOUT_S", 5.0)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "db": "down"}
