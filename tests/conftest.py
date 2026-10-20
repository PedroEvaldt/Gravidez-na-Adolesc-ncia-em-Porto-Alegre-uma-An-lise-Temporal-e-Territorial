from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from etl.banco import conectar, criar_esquema, criar_views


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


@contextmanager
def banco_temporario(engine, nome):
    """Banco vazio no mesmo servidor, com o sql/ddl e as views aplicados do zero; é apagado no fim."""
    admin = engine.execution_options(isolation_level="AUTOCOMMIT")  # CREATE DATABASE não roda em transação
    with admin.connect() as conexao:
        conexao.execute(text(f"DROP DATABASE IF EXISTS {nome} WITH (FORCE)"))
        conexao.execute(text(f"CREATE DATABASE {nome}"))
    novo = create_engine(engine.url.set(database=nome))
    try:
        criar_esquema(novo)
        criar_views(novo)
        yield novo
    finally:
        novo.dispose()
        with admin.connect() as conexao:
            conexao.execute(text(f"DROP DATABASE {nome} WITH (FORCE)"))


@pytest.fixture(scope="session")
def banco_novo(engine):
    """Um banco para todos os testes do esquema, que desfazem o que gravam."""
    with banco_temporario(engine, "teste_ddl") as novo:
        yield novo


@pytest.fixture
def banco_carga(engine):
    """Um banco novo a cada teste de carga, porque a carga grava de verdade."""
    with banco_temporario(engine, "teste_carga") as novo:
        yield novo
