"""Conexão com o banco. As credenciais vêm do .env da raiz do projeto.

    uv run python -m etl.banco   # cria ou atualiza as views de sql/views
"""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL

BASE = Path(__file__).resolve().parents[1]
DDL = BASE / "sql" / "ddl"
VIEWS = BASE / "sql" / "views"


def url_banco() -> URL:
    """Monta a URL do banco a partir das variáveis POSTGRES_* do ambiente ou do .env."""
    load_dotenv(BASE / ".env")  # não sobrescreve variáveis que já existem no ambiente
    return URL.create(  # URL.create escapa caracteres especiais da senha
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ["POSTGRES_PORT"]),
        database=os.environ["POSTGRES_DB"],
    )


def conectar() -> Engine:
    """Engine do SQLAlchemy, aceita por pandas.to_sql, geopandas.to_postgis e read_sql."""
    return create_engine(url_banco())


def executar_pasta(engine: Engine, pasta: Path) -> None:
    """Roda os arquivos .sql da pasta em ordem alfabética.

    Usa o psycopg direto porque cada arquivo tem vários comandos e o próprio BEGIN/COMMIT.
    """
    url = engine.url
    with psycopg.connect(
        host=url.host, port=url.port, user=url.username, password=url.password,
        dbname=url.database, autocommit=True,
    ) as conexao:
        for arquivo in sorted(pasta.glob("*.sql")):
            conexao.execute(arquivo.read_text(encoding="utf-8"))


def criar_esquema(engine: Engine) -> None:
    """Roda o sql/ddl, como o Postgres faz ao subir com o volume vazio."""
    executar_pasta(engine, DDL)


def recriar_banco(engine: Engine) -> None:
    """Apaga o banco do engine e o cria de novo, vazio, com o sql/ddl: igual a um volume novo do Docker.

    O WITH (FORCE) derruba quem estiver conectado (o Power BI, um cliente SQL).
    """
    nome = engine.url.database
    admin = create_engine(engine.url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conexao:  # DROP e CREATE DATABASE não rodam dentro de transação
        conexao.execute(text(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)'))
        conexao.execute(text(f'CREATE DATABASE "{nome}"'))
    admin.dispose()
    engine.dispose()  # as conexões guardadas eram do banco apagado
    criar_esquema(engine)


def criar_views(engine: Engine) -> None:
    """Cria ou atualiza as views. Cada uma usa CREATE OR REPLACE, então rodar de novo não faz mal."""
    executar_pasta(engine, VIEWS)


if __name__ == "__main__":
    criar_views(conectar())
