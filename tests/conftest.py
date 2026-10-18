import pytest
from sqlalchemy.exc import OperationalError

from etl.banco import conectar


@pytest.fixture(scope="session")
def engine():
    """Conexão com o banco do docker compose; pula o teste se o banco não estiver no ar."""
    try:
        engine = conectar()
        with engine.connect():
            pass
    except (KeyError, OperationalError):  # sem .env, ou banco desligado
        pytest.skip("banco fora do ar: crie o .env e rode docker compose up -d")
    yield engine
    engine.dispose()
