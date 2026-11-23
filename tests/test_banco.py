import pytest
from sqlalchemy import text

from etl.banco import recriar_banco, url_banco
from tests.apoio import gravar_territorio


def test_url_usa_variaveis_do_ambiente(monkeypatch):
    """Protege a leitura das credenciais, inclusive senha com caracteres especiais."""
    monkeypatch.setenv("POSTGRES_USER", "usuario")
    monkeypatch.setenv("POSTGRES_PASSWORD", "s@nha:com/simbolos")
    monkeypatch.setenv("POSTGRES_HOST", "servidor")
    monkeypatch.setenv("POSTGRES_PORT", "6000")
    monkeypatch.setenv("POSTGRES_DB", "base")

    url = url_banco()

    assert url.drivername == "postgresql+psycopg"
    assert (url.username, url.host, url.port, url.database) == ("usuario", "servidor", 6000, "base")
    assert url.password == "s@nha:com/simbolos"


@pytest.mark.banco
def test_conecta_e_executa_consulta(engine):
    """Protege a conexão de ponta a ponta: .env, porta do compose e driver."""
    with engine.connect() as conexao:
        assert conexao.execute(text("SELECT 1")).scalar() == 1


@pytest.mark.banco
def test_postgis_instalado(engine):
    """Protege o 00_extensoes.sql: sem ele o banco sobe sem PostGIS e as geometrias falham."""
    with engine.connect() as conexao:
        versao = conexao.execute(
            text("SELECT extversion FROM pg_extension WHERE extname = 'postgis'")
        ).scalar()
    assert versao is not None


@pytest.mark.banco
def test_recriar_banco_volta_ao_esquema_vazio(banco_carga):
    """Protege a reconstrução da etapa 29: o banco volta só com o esquema e os valores fixos."""
    with banco_carga.begin() as conexao:
        gravar_territorio(conexao)
        conexao.execute(text(
            "INSERT INTO nascimento (data_nascimento, contador, cod_municipio) VALUES ('2021-01-01', 1, '4314902')"
        ))
    recriar_banco(banco_carga)
    with banco_carga.connect() as conexao:
        assert conexao.execute(text("SELECT count(*) FROM nascimento")).scalar() == 0
        assert conexao.execute(text("SELECT count(*) FROM municipio")).scalar() == 0
        assert conexao.execute(text("SELECT count(*) FROM faixa_etaria")).scalar() == 4  # os valores fixos voltam
