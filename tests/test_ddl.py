"""Testes do esquema (sql/ddl), num banco criado do zero só para eles (fixture banco_novo)."""

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from tests.apoio import BAIRRO, CANOAS, POA, QUADRADO, REGIAO_OP, TERRITORIO

pytestmark = pytest.mark.banco

TABELAS = {
    "regiao_imediata", "concentracao_urbana", "municipio", "regiao_op", "bairro",
    "escolaridade_mae", "raca_cor", "tipo_parto", "faixa_etaria", "faixa_consultas",
    "nascimento", "variavel_censo", "censo_municipio", "censo_bairro", "estabelecimento",
}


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
    """Avisa quando o volume do docker é anterior a uma mudança do sql/ddl ou de sql/views."""
    assert tabelas(engine) == tabelas(banco_novo), (
        "o banco do compose está com um esquema antigo: rode uv run python -m etl.reconstruir"
    )
    assert set(inspect(engine).get_view_names()) == set(inspect(banco_novo).get_view_names()), (
        "faltam views no banco do compose: rode uv run python -m etl.banco"
    )


# ---------- território (01_territorio.sql) ----------


def test_territorio_completo_e_aceito(banco_novo):
    """Protege contra restrições apertadas demais: municípios, regiões e um bairro de POA entram."""
    aceita(banco_novo, *TERRITORIO, REGIAO_OP, BAIRRO)


@pytest.mark.parametrize(
    ("comando", "restricao"),
    [
        (f"INSERT INTO municipio VALUES ('4106902', 'Curitiba', '430001', NULL, {QUADRADO})", "municipio_cod_municipio_check"),
        (f"INSERT INTO municipio VALUES ('4300001', 'Guaíba', '439999', NULL, {QUADRADO})", "municipio_cod_regiao_imediata_fkey"),
        (f"INSERT INTO municipio VALUES ('4300001', 'Guaíba', '430001', '4399999', {QUADRADO})", "municipio_cod_concentracao_urbana_fkey"),
        (f"INSERT INTO municipio VALUES ('4314909', 'Outro', '430001', NULL, {QUADRADO})", "municipio_codigo_6_digitos_idx"),
        (f"INSERT INTO regiao_imediata VALUES ('420001', 'Florianópolis', {QUADRADO})", "regiao_imediata_cod_regiao_imediata_check"),
    ],
)
def test_municipio_recusa_codigo_errado_e_regiao_inexistente(banco_novo, comando, restricao):
    """Protege o código do IBGE do RS, as FKs para as regiões e a ligação única pelos 6 dígitos."""
    recusa(banco_novo, restricao, *TERRITORIO, comando)


def test_municipio_do_bairro_sai_do_codigo_ibge(banco_novo):
    """Protege a coluna gerada: o bairro fica em POA sem que a carga precise gravar o município."""
    with banco_novo.connect() as conexao:
        for comando in [*TERRITORIO, REGIAO_OP]:
            conexao.execute(text(comando))
        municipio = conexao.execute(text(BAIRRO + " RETURNING cod_municipio")).scalar()
    assert municipio == POA


def test_bairro_sem_porto_alegre_no_banco_e_recusado(banco_novo):
    """Protege a FK bairro → municipio: o bairro precisa do município carregado antes."""
    recusa(banco_novo, "bairro_cod_municipio_fkey", REGIAO_OP, BAIRRO)


def test_codigo_ibge_de_outro_municipio_e_recusado(banco_novo):
    """Protege contra trocar o código do IBGE pelo oficial ou pelo de outra cidade."""
    recusa(
        banco_novo,
        "bairro_codigo_ibge_check",
        *TERRITORIO, REGIAO_OP,
        f"INSERT INTO bairro (id_bairro, codigo_ibge, nome, id_regiao_op, geom) VALUES (101, '4304606001', 'Anchieta', 1, {QUADRADO})",
    )


def test_bairro_com_regiao_inexistente_e_recusado(banco_novo):
    """Protege a FK bairro → regiao_op."""
    recusa(
        banco_novo,
        "bairro_id_regiao_op_fkey",
        *TERRITORIO,
        f"INSERT INTO bairro (id_bairro, codigo_ibge, nome, id_regiao_op, geom) VALUES (101, '4314902001', 'Anchieta', 99, {QUADRADO})",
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
    """Protege a conversão para EPSG:31982 na carga: o mapa em outro sistema não entra sem converter."""
    with banco_novo.connect() as conexao, pytest.raises(DBAPIError, match="SRID"):
        conexao.execute(text(
            "INSERT INTO regiao_imediata VALUES ('430001', 'Porto Alegre', "
            "ST_GeomFromText('MULTIPOLYGON(((0 0, 1 0, 1 1, 0 0)))', 4674))"
        ))


# ---------- domínios e faixas (02_dominios.sql) ----------

DOMINIOS = {
    "escolaridade_mae": {
        0: "Sem escolaridade", 1: "Fundamental I", 2: "Fundamental II", 3: "Médio",
        4: "Superior incompleto", 5: "Superior completo",
    },
    "raca_cor": {1: "Branca", 2: "Preta", 3: "Amarela", 4: "Parda", 5: "Indígena"},
    "tipo_parto": {1: "Vaginal", 2: "Cesário"},
    "faixa_etaria": {
        1: ("10–14", 10, 14), 2: ("15–19", 15, 19), 3: ("20–34", 20, 34), 4: ("35+", 35, None),
    },
    "faixa_consultas": {
        1: ("Nenhuma", 0, 0), 2: ("De 1 a 3", 1, 3), 3: ("De 4 a 6", 4, 6),
        4: ("Sete ou mais", 7, None),
    },
}

# tabela de faixa → colunas (mínimo, máximo) e os valores que precisam de faixa. As idades
# abaixo de 10 ficam sem faixa de propósito: não existem em POA (dados.md).
FAIXAS = {
    "faixa_etaria": ("idade_min", "idade_max", range(10, 66)),
    "faixa_consultas": ("consultas_min", "consultas_max", range(0, 99)),
}


@pytest.mark.parametrize("tabela", DOMINIOS)
def test_dominios_vem_gravados(banco_novo, tabela):
    """Protege os códigos do dicionário do SINASC e as faixas decididas pelo grupo."""
    with banco_novo.connect() as conexao:
        linhas = conexao.execute(text(f"SELECT * FROM {tabela} ORDER BY 1")).all()
    gravado = {
        linha[0]: linha[1] if len(linha) == 2 else tuple(linha[1:]) for linha in linhas
    }
    assert gravado == DOMINIOS[tabela]


@pytest.mark.parametrize("tabela", FAIXAS)
def test_cada_valor_cai_em_uma_faixa_so(banco_novo, tabela):
    """Protege as views: nenhum nascimento fica sem faixa ou é contado em duas."""
    minimo, maximo, valores = FAIXAS[tabela]
    with banco_novo.connect() as conexao:
        contagem = dict(conexao.execute(text(f"""
            SELECT v, count(f.*)
            FROM generate_series(0, 120) AS v
            LEFT JOIN {tabela} f ON v <@ int4range(f.{minimo}, f.{maximo}, '[]')
            GROUP BY v
        """)).all())
    assert [v for v in valores if contagem[v] != 1] == []


@pytest.mark.parametrize("tabela", FAIXAS)
def test_faixa_sobreposta_e_recusada(banco_novo, tabela):
    """Protege o EXCLUDE: uma faixa nova que invade outra não entra."""
    recusa(
        banco_novo,
        f"{tabela}_sem_sobreposicao",
        f"INSERT INTO {tabela} VALUES (9, 'Invade', 5, 12)",
    )


@pytest.mark.parametrize("tabela", FAIXAS)
def test_faixa_com_maximo_menor_que_minimo_e_recusada(banco_novo, tabela):
    """Protege contra faixas digitadas ao contrário, que ficariam vazias."""
    recusa(
        banco_novo,
        f"{tabela}_limites_check",
        f"INSERT INTO {tabela} VALUES (9, 'Invertida', 90, 80)",
    )


# ---------- nascimentos (03_nascimento.sql) ----------


def nascimento(**colunas):
    """INSERT de um nascimento de 2021 em POA com contador 10, mais as colunas dadas."""
    colunas = {"data_nascimento": "'2021-03-15'", "contador": "10", "cod_municipio": f"'{POA}'", **colunas}
    return f"INSERT INTO nascimento ({', '.join(colunas)}) VALUES ({', '.join(colunas.values())})"


def test_ano_sai_da_data(banco_novo):
    """Protege o ano calculado pelo próprio banco."""
    with banco_novo.connect() as conexao:
        for comando in TERRITORIO:
            conexao.execute(text(comando))
        linha = conexao.execute(text(nascimento() + " RETURNING ano, cod_municipio")).one()
    assert tuple(linha) == (2021, POA)


def test_ano_nao_pode_ser_gravado_a_mao(banco_novo):
    """Protege a coluna gerada: ninguém grava um ano diferente da data."""
    with banco_novo.connect() as conexao, pytest.raises(DBAPIError, match='column "ano"'):
        conexao.execute(text(nascimento(ano="2020")))


def test_nascimento_sem_municipio_e_recusado(banco_novo):
    """Protege o NOT NULL: desde a opção F, todo nascimento tem município, e não há "Não informado"."""
    with banco_novo.connect() as conexao, pytest.raises(IntegrityError) as erro:
        conexao.execute(text(nascimento(cod_municipio="NULL")))
    assert erro.value.orig.sqlstate == "23502"  # not_null_violation


def test_mesmo_contador_no_mesmo_ano_e_recusado(banco_novo):
    """Protege a chave natural (ano, contador): recarregar um ano não duplica nascimentos."""
    recusa(
        banco_novo,
        "nascimento_ano_contador_key",
        *TERRITORIO,
        nascimento(data_nascimento="'2022-01-01'"),  # o mesmo contador em outro ano é aceito
        nascimento(),
        nascimento(data_nascimento="'2021-12-31'", cod_municipio=f"'{CANOAS}'"),  # vale para o RS todo
    )


@pytest.mark.parametrize(
    ("coluna", "valor", "restricao"),
    [
        ("idade_mae", "99", "nascimento_idade_mae_check"),
        ("idade_mae", "0", "nascimento_idade_mae_check"),
        ("serie_escolar_mae", "9", "nascimento_serie_escolar_mae_check"),
        ("consultas_prenatal", "99", "nascimento_consultas_prenatal_check"),
        ("semanas_gestacao", "99", "nascimento_semanas_gestacao_check"),
        ("peso_g", "0", "nascimento_peso_g_check"),
        ("peso_g", "9999", "nascimento_peso_g_check"),
        ("cnes_estabelecimento", "'123'", "nascimento_cnes_estabelecimento_check"),
        ("contador", "0", "nascimento_contador_check"),
        ("cod_escolaridade", "9", "nascimento_cod_escolaridade_fkey"),
        ("cod_raca_cor", "9", "nascimento_cod_raca_cor_fkey"),
        ("cod_tipo_parto", "9", "nascimento_cod_tipo_parto_fkey"),
        ("cod_municipio", "'4300001'", "nascimento_cod_municipio_fkey"),  # a Lagoa Mirim da malha
    ],
)
def test_codigo_de_ignorado_e_recusado(banco_novo, coluna, valor, restricao):
    """Protege contra a carga gravar o código de ignorado (ou um código inexistente) como valor."""
    recusa(banco_novo, restricao, *TERRITORIO, nascimento(**{coluna: valor}))


def test_extremos_do_rs_sao_aceitos(banco_novo):
    """Protege contra limites apertados demais: os extremos reais do RS em 2017–2024 entram (etapa 43)."""
    comum = {"cod_escolaridade": "2", "cod_raca_cor": "4", "cod_tipo_parto": "1"}
    aceita(
        banco_novo,
        *TERRITORIO,
        "INSERT INTO estabelecimento VALUES ('2237571', 'HOSPITAL NOSSA SENHORA DA CONCEICAO', '4314902')",
        nascimento(idade_mae="11", serie_escolar_mae="1", consultas_prenatal="0",
                   semanas_gestacao="19", peso_g="100", cnes_estabelecimento="'2237571'", **comum),
        nascimento(contador="11", idade_mae="59", serie_escolar_mae="8", consultas_prenatal="72",
                   semanas_gestacao="45", peso_g="6672", **comum),
    )


def test_municipio_com_nascimentos_nao_pode_ser_apagado(banco_novo):
    """Protege a FK sem cascata: apagar um município não leva os nascimentos junto."""
    recusa(
        banco_novo,
        "nascimento_cod_municipio_fkey",
        *TERRITORIO,
        nascimento(),
        f"DELETE FROM municipio WHERE cod_municipio = '{POA}'",
    )


def test_indice_municipio_ano_existe(banco_novo):
    """Protege o índice de todas as análises: POA, os grupos e cada município, por ano."""
    indices = inspect(banco_novo).get_indexes("nascimento")
    assert ["cod_municipio", "ano"] in [indice["column_names"] for indice in indices]


# ---------- Censo 2022 (04_indicadores.sql) ----------

VARIAVEL = "INSERT INTO variavel_censo VALUES ('V0001', 'basico', 'Total de pessoas')"


def test_valor_suprimido_fica_nulo(banco_novo):
    """Protege a regra de que o valor marcado pelo IBGE é gravado como NULL, e não recusado."""
    aceita(
        banco_novo, *TERRITORIO, REGIAO_OP, BAIRRO, VARIAVEL,
        "INSERT INTO censo_bairro VALUES (101, 'V0001', NULL)",
        f"INSERT INTO censo_municipio VALUES ('{POA}', 'V0001', NULL)",
    )


@pytest.mark.parametrize(
    ("comando", "restricao"),
    [
        ("INSERT INTO censo_bairro VALUES (101, 'V0001', 1)", "censo_bairro_pkey"),
        ("INSERT INTO censo_bairro VALUES (999, 'V0001', 1)", "censo_bairro_id_bairro_fkey"),
        ("INSERT INTO censo_bairro VALUES (101, 'V9999', 1)", "censo_bairro_cod_variavel_fkey"),
        (f"INSERT INTO censo_municipio VALUES ('{POA}', 'V0001', 1)", "censo_municipio_pkey"),
        ("INSERT INTO censo_municipio VALUES ('4300001', 'V0001', 1)", "censo_municipio_cod_municipio_fkey"),
        (f"INSERT INTO censo_municipio VALUES ('{POA}', 'V9999', 1)", "censo_municipio_cod_variavel_fkey"),
        ("INSERT INTO variavel_censo VALUES ('v0002', 'basico', 'x')", "variavel_censo_cod_variavel_check"),
    ],
)
def test_censo_recusa_valor_repetido_e_codigos_errados(banco_novo, comando, restricao):
    """Protege o formato longo: um valor por território e variável, só territórios reais e códigos em maiúsculas."""
    recusa(
        banco_novo, restricao,
        *TERRITORIO, REGIAO_OP, BAIRRO, VARIAVEL,
        "INSERT INTO censo_bairro VALUES (101, 'V0001', 1)",
        f"INSERT INTO censo_municipio VALUES ('{POA}', 'V0001', 1)",
        comando,
    )


@pytest.mark.parametrize("tabela", ["censo_bairro", "censo_municipio"])
def test_indice_da_variavel_existe(banco_novo, tabela):
    """Protege o índice que as views usam para buscar uma variável em todos os territórios."""
    indices = inspect(banco_novo).get_indexes(tabela)
    assert ["cod_variavel"] in [indice["column_names"] for indice in indices]


# ---------- CNES (05_estabelecimento.sql) ----------


def test_estabelecimento_fora_do_rs_fica_sem_municipio(banco_novo):
    """Protege a regra de 2026-11-23: o estabelecimento de outro estado entra, com o município NULL."""
    aceita(banco_novo, "INSERT INTO estabelecimento VALUES ('2143852', 'HOSPITAL EM MG', NULL)")


@pytest.mark.parametrize(
    ("comando", "restricao"),
    [
        ("INSERT INTO estabelecimento VALUES ('123', 'HOSPITAL', NULL)", "estabelecimento_cnes_check"),
        ("INSERT INTO estabelecimento VALUES ('2237571', 'HOSPITAL', '4300001')", "estabelecimento_cod_municipio_fkey"),
        (nascimento(cnes_estabelecimento="'2237571'"), "nascimento_cnes_estabelecimento_fkey"),
    ],
)
def test_estabelecimento_recusa_codigo_errado_e_cnes_desconhecido(banco_novo, comando, restricao):
    """Protege o CNES de 7 dígitos, o município real e a FK do nascimento."""
    recusa(banco_novo, restricao, *TERRITORIO, comando)
