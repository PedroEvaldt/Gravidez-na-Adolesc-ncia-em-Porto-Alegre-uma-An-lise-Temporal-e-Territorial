"""Testes do esquema (sql/ddl), num banco criado do zero só para eles (fixture banco_novo)."""

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError, IntegrityError

pytestmark = pytest.mark.banco

TABELAS = {"regiao_op", "bairro"}

# um quadrado de 1 km em UTM 22S, dentro de Porto Alegre
QUADRADO = (
    "ST_GeomFromText('MULTIPOLYGON(((480000 6670000, 481000 6670000, 481000 6671000, "
    "480000 6671000, 480000 6670000)))', 31982)"
)
REGIAO_1 = f"INSERT INTO regiao_op VALUES (1, 'Humaitá/Navegantes', {QUADRADO})"


def aceita(banco, *comandos):
    """Roda os comandos numa transação que é desfeita no fim."""
    with banco.connect() as conexao:
        for comando in comandos:
            conexao.execute(text(comando))


def recusa(banco, restricao, *comandos):
    """Como aceita(), mas o último comando deve ser recusado pela restrição dada."""
    *preparo, ultimo = comandos
    with banco.connect() as conexao:
        for comando in preparo:
            conexao.execute(text(comando))
        with pytest.raises(IntegrityError) as erro:
            conexao.execute(text(ultimo))
    assert erro.value.orig.diag.constraint_name == restricao


def tabelas(banco):
    return set(inspect(banco).get_table_names()) - {"spatial_ref_sys"}  # a do PostGIS


def test_esquema_cria_as_tabelas_do_modelo(banco_novo):
    """Protege o sql/ddl inteiro: sobe do zero sem erro e cria exatamente as tabelas do modelo."""
    assert tabelas(banco_novo) == TABELAS


def test_banco_do_compose_tem_o_esquema_atual(engine, banco_novo):
    """Avisa quando o volume do docker é anterior a uma mudança do sql/ddl."""
    assert tabelas(engine) == tabelas(banco_novo), (
        "o banco do compose está com um esquema antigo: rode docker compose down -v e up -d"
    )


# ---------- território (01_territorio.sql) ----------


def test_nao_informado_vem_gravado(banco_novo):
    """Protege o registro para onde vão os nascimentos sem bairro."""
    with banco_novo.connect() as conexao:
        linha = conexao.execute(text("SELECT * FROM bairro WHERE id_bairro = 0")).one()
    assert linha.nome == "Não informado"
    assert (linha.codigo_ibge, linha.id_regiao_op, linha.geom) == (None, None, None)


def test_bairro_completo_e_aceito(banco_novo):
    """Protege contra restrições apertadas demais: um bairro real com tudo preenchido entra."""
    aceita(
        banco_novo,
        REGIAO_1,
        f"INSERT INTO bairro VALUES (101, '4314902001', 'Anchieta', 1, {QUADRADO})",
    )


def test_bairro_real_sem_geometria_e_recusado(banco_novo):
    """Protege a regra de que só o "Não informado" fica sem código do IBGE, região e mapa."""
    recusa(
        banco_novo,
        "bairro_completo_check",
        REGIAO_1,
        "INSERT INTO bairro VALUES (101, '4314902001', 'Anchieta', 1, NULL)",
    )


def test_codigo_ibge_de_outro_municipio_e_recusado(banco_novo):
    """Protege contra trocar o código do IBGE pelo oficial ou pelo de outra cidade."""
    recusa(
        banco_novo,
        "bairro_codigo_ibge_check",
        REGIAO_1,
        f"INSERT INTO bairro VALUES (101, '4304606001', 'Anchieta', 1, {QUADRADO})",
    )


def test_bairro_com_regiao_inexistente_e_recusado(banco_novo):
    """Protege a FK bairro → regiao_op."""
    recusa(
        banco_novo,
        "bairro_id_regiao_op_fkey",
        f"INSERT INTO bairro VALUES (101, '4314902001', 'Anchieta', 99, {QUADRADO})",
    )


def test_geometria_invalida_e_recusada(banco_novo):
    """Protege contra polígonos que se cruzam, que dariam áreas e junções espaciais erradas."""
    gravata = "ST_GeomFromText('MULTIPOLYGON(((0 0, 1 1, 1 0, 0 1, 0 0)))', 31982)"
    recusa(
        banco_novo,
        "regiao_op_geom_check",
        f"INSERT INTO regiao_op VALUES (1, 'Humaitá/Navegantes', {gravata})",
    )


def test_geometria_em_outro_srid_e_recusada(banco_novo):
    """Protege a conversão para EPSG:31982 na carga: o mapa no TM-POA não entra sem converter."""
    with banco_novo.connect() as conexao, pytest.raises(DBAPIError, match="SRID"):
        conexao.execute(text(
            "INSERT INTO regiao_op VALUES (1, 'Humaitá/Navegantes', "
            "ST_GeomFromText('MULTIPOLYGON(((0 0, 1 0, 1 1, 0 0)))', 10665))"
        ))
