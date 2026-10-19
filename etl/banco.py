"""Conexão com o banco. As credenciais vêm do .env da raiz do projeto."""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL

BASE = Path(__file__).resolve().parents[1]
DDL = BASE / "sql" / "ddl"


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


def criar_esquema(engine: Engine) -> None:
    """Roda os arquivos de sql/ddl em ordem, como o Postgres faz ao subir com o volume vazio.

    Usa o psycopg direto porque cada arquivo tem vários comandos e o próprio BEGIN/COMMIT.
    """
    url = engine.url
    with psycopg.connect(
        host=url.host, port=url.port, user=url.username, password=url.password,
        dbname=url.database, autocommit=True,
    ) as conexao:
        for arquivo in sorted(DDL.glob("*.sql")):
            conexao.execute(arquivo.read_text(encoding="utf-8"))
