"""Testes do esquema (sql/ddl), num banco criado do zero só para eles (fixture banco_novo)."""

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError, IntegrityError

pytestmark = pytest.mark.banco

TABELAS = {
    "regiao_op", "bairro",
    "escolaridade_mae", "raca_cor", "tipo_parto", "faixa_etaria", "faixa_consultas",
    "nascimento", "variavel_censo", "censo_bairro", "estabelecimento",
}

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
    """Avisa quando o volume do docker é anterior a uma mudança do sql/ddl ou de sql/views."""
    assert tabelas(engine) == tabelas(banco_novo), (
        "o banco do compose está com um esquema antigo: rode docker compose down -v e up -d"
    )
    assert set(inspect(engine).get_view_names()) == set(inspect(banco_novo).get_view_names()), (
        "faltam views no banco do compose: rode uv run python -m etl.banco"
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
    """INSERT de um nascimento de 2021 com contador 10, mais as colunas dadas."""
    colunas = {"data_nascimento": "'2021-03-15'", "contador": "10", **colunas}
    return f"INSERT INTO nascimento ({', '.join(colunas)}) VALUES ({', '.join(colunas.values())})"


def test_nascimento_sem_bairro_vai_para_o_nao_informado(banco_novo):
    """Protege o padrão 0 do bairro e o ano calculado pelo próprio banco."""
    with banco_novo.connect() as conexao:
        linha = conexao.execute(text(nascimento() + " RETURNING ano, id_bairro")).one()
    assert tuple(linha) == (2021, 0)


def test_ano_nao_pode_ser_gravado_a_mao(banco_novo):
    """Protege a coluna gerada: ninguém grava um ano diferente da data."""
    with banco_novo.connect() as conexao, pytest.raises(DBAPIError, match='column "ano"'):
        conexao.execute(text(nascimento(ano="2020")))


def test_mesmo_contador_no_mesmo_ano_e_recusado(banco_novo):
    """Protege a chave natural (ano, contador): recarregar um ano não duplica nascimentos."""
    recusa(
        banco_novo,
        "nascimento_ano_contador_key",
        nascimento(data_nascimento="'2022-01-01'"),  # o mesmo contador em outro ano é aceito
        nascimento(),
        nascimento(data_nascimento="'2021-12-31'"),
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
        ("id_bairro", "999", "nascimento_id_bairro_fkey"),
    ],
)
def test_codigo_de_ignorado_e_recusado(banco_novo, coluna, valor, restricao):
    """Protege contra a carga gravar o código de ignorado (ou um código inexistente) como valor."""
    recusa(banco_novo, restricao, nascimento(**{coluna: valor}))


def test_extremos_de_poa_sao_aceitos(banco_novo):
    """Protege contra limites apertados demais: os extremos reais de 2017–2024 entram (dados.md)."""
    comum = {"cod_escolaridade": "2", "cod_raca_cor": "4", "cod_tipo_parto": "1"}
    aceita(
        banco_novo,
        "INSERT INTO estabelecimento VALUES ('2237571', 'HOSPITAL NOSSA SENHORA DA CONCEICAO', NULL)",
        nascimento(idade_mae="12", serie_escolar_mae="1", consultas_prenatal="0",
                   semanas_gestacao="19", peso_g="100", cnes_estabelecimento="'2237571'", **comum),
        nascimento(contador="11", idade_mae="56", serie_escolar_mae="8", consultas_prenatal="41",
                   semanas_gestacao="45", peso_g="6035", **comum),
    )


def test_bairro_com_nascimentos_nao_pode_ser_apagado(banco_novo):
    """Protege a FK sem cascata: apagar o "Não informado" não leva os nascimentos junto."""
    recusa(
        banco_novo,
        "nascimento_id_bairro_fkey",
        nascimento(),
        "DELETE FROM bairro WHERE id_bairro = 0",
    )


def test_indice_bairro_ano_existe(banco_novo):
    """Protege o índice das análises territoriais, que as views por bairro e região usam."""
    indices = inspect(banco_novo).get_indexes("nascimento")
    assert ["id_bairro", "ano"] in [indice["column_names"] for indice in indices]


# ---------- Censo 2022 (04_indicadores.sql) ----------

BAIRRO_101 = f"INSERT INTO bairro VALUES (101, '4314902001', 'Anchieta', 1, {QUADRADO})"
VARIAVEL = "INSERT INTO variavel_censo VALUES ('V0001', 'basico', 'Total de pessoas')"


def test_valor_suprimido_fica_nulo(banco_novo):
    """Protege a regra de que o valor marcado pelo IBGE é gravado como NULL, e não recusado."""
    aceita(
        banco_novo, REGIAO_1, BAIRRO_101, VARIAVEL,
        "INSERT INTO censo_bairro VALUES (101, 'V0001', NULL)",
    )


@pytest.mark.parametrize(
    ("comando", "restricao"),
    [
        ("INSERT INTO censo_bairro VALUES (101, 'V0001', 1)", "censo_bairro_pkey"),
        ("INSERT INTO censo_bairro VALUES (0, 'V0001', 1)", "censo_bairro_id_bairro_check"),
        ("INSERT INTO censo_bairro VALUES (101, 'V9999', 1)", "censo_bairro_cod_variavel_fkey"),
        ("INSERT INTO variavel_censo VALUES ('v0002', 'basico', 'x')", "variavel_censo_cod_variavel_check"),
    ],
)
def test_censo_recusa_valor_repetido_e_codigos_errados(banco_novo, comando, restricao):
    """Protege o formato longo: um valor por bairro e variável, só bairros reais e códigos em maiúsculas."""
    recusa(
        banco_novo, restricao,
        REGIAO_1, BAIRRO_101, VARIAVEL,
        "INSERT INTO censo_bairro VALUES (101, 'V0001', 1)",
        comando,
    )


def test_indice_da_variavel_existe(banco_novo):
    """Protege o índice que as views usam para buscar uma variável em todos os bairros."""
    indices = inspect(banco_novo).get_indexes("censo_bairro")
    assert ["cod_variavel"] in [indice["column_names"] for indice in indices]


# ---------- CNES (05_estabelecimento.sql) ----------


@pytest.mark.parametrize(
    ("comando", "restricao"),
    [
        ("INSERT INTO estabelecimento VALUES ('123', 'HOSPITAL', NULL)", "estabelecimento_cnes_check"),
        ("INSERT INTO estabelecimento VALUES ('2237571', 'HOSPITAL', 0)", "estabelecimento_id_bairro_check"),
        ("INSERT INTO estabelecimento VALUES ('2237571', 'HOSPITAL', 999)", "estabelecimento_id_bairro_fkey"),
        (nascimento(cnes_estabelecimento="'2237571'"), "nascimento_cnes_estabelecimento_fkey"),
    ],
)
def test_estabelecimento_recusa_codigo_errado_e_cnes_desconhecido(banco_novo, comando, restricao):
    """Protege o CNES de 7 dígitos, o bairro real (nunca o "Não informado") e a FK do nascimento."""
    recusa(banco_novo, restricao, comando)
