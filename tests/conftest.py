import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from etl.banco import conectar, criar_esquema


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


@pytest.fixture(scope="session")
def banco_novo(engine):
    """Banco vazio, criado no mesmo servidor só para os testes, com o sql/ddl aplicado do zero."""
    nome = "teste_ddl"
    admin = engine.execution_options(isolation_level="AUTOCOMMIT")  # CREATE DATABASE não roda em transação
    with admin.connect() as conexao:
        conexao.execute(text(f"DROP DATABASE IF EXISTS {nome} WITH (FORCE)"))
        conexao.execute(text(f"CREATE DATABASE {nome}"))
    novo = create_engine(engine.url.set(database=nome))
    criar_esquema(novo)
    yield novo
    novo.dispose()
    with admin.connect() as conexao:
        conexao.execute(text(f"DROP DATABASE {nome} WITH (FORCE)"))
