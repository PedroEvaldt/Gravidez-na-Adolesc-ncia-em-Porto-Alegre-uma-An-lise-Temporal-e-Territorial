"""Testes das views de sql/views, com casos calculados à mão num banco criado do zero."""

from decimal import Decimal

import pytest
from sqlalchemy import text

pytestmark = pytest.mark.banco


def consultar_view(banco, nascimentos, colunas):
    """Grava os nascimentos (dicts de colunas) e lê a vw_nascimento; tudo é desfeito no fim."""
    with banco.connect() as conexao:
        for contador, colunas_nasc in enumerate(nascimentos, start=1):
            valores = {"data_nascimento": "2021-03-15", "contador": contador, **colunas_nasc}
            conexao.execute(
                text(f"INSERT INTO nascimento ({', '.join(valores)}) VALUES ({', '.join(':' + c for c in valores)})"),
                valores,
            )
        return conexao.execute(text(
            f"SELECT {', '.join(colunas)} FROM vw_nascimento v JOIN nascimento USING (id_nascimento) ORDER BY contador"
        )).all()


@pytest.mark.parametrize(
    ("idade", "faixa"),
    [(12, "10–14"), (14, "10–14"), (15, "15–19"), (19, "15–19"), (20, "20–34"),
     (34, "20–34"), (35, "35+"), (56, "35+"), (9, None), (None, None)],
)
def test_faixa_etaria(banco_novo, idade, faixa):
    """Protege a faixa etária nos limites de cada faixa, inclusive a 35+, que não tem máximo."""
    assert consultar_view(banco_novo, [{"idade_mae": idade}], ["v.faixa_etaria"]) == [(faixa,)]


@pytest.mark.parametrize(
    ("consultas", "codigo"),
    [(0, 1), (1, 2), (3, 2), (4, 3), (6, 3), (7, 4), (41, 4), (None, None)],
)
def test_faixa_de_consultas(banco_novo, consultas, codigo):
    """Protege a faixa de consultas, que reproduz o CONSULTAS do SINASC (decisoes.md, 2026-10-19)."""
    linhas = consultar_view(banco_novo, [{"consultas_prenatal": consultas}], ["v.cod_faixa_consultas"])
    assert linhas == [(codigo,)]


# idade, nível (ESCMAE2010), série, séries concluídas, atraso (concluídas ≤ idade − 9)
CASOS_ATRASO = [
    (15, 2, 6, 6, True),       # 6 ≤ 6: duas séries abaixo das 8 esperadas
    (15, 2, 7, 7, False),      # 7 > 6: uma série abaixo, dentro da folga
    (19, 3, 2, 10, True),      # 2ª série do médio aos 19
    (19, 3, 3, 11, False),     # médio completo
    (12, 1, 3, 3, True),       # 3 ≤ 3
    (12, 1, 4, 4, False),
    (17, 0, None, 0, True),    # sem escolaridade
    (18, 4, None, 11, False),  # superior incompleto
    (16, 2, None, None, None),   # nível sem série: não dá para saber
    (16, None, None, None, None),  # nível ignorado
    (16, 2, 3, None, None),    # série fora do nível (Fundamental II vai da 5ª à 8ª)
    (25, 2, 8, 8, None),       # fora de 10–19: o atraso só vale para adolescentes
    (None, 3, 3, 11, None),    # idade ignorada
]


@pytest.mark.parametrize(("idade", "nivel", "serie", "concluidas", "atraso"), CASOS_ATRASO)
def test_atraso_escolar(banco_novo, idade, nivel, serie, concluidas, atraso):
    """Protege a regra do INEP decidida em 2026-10-19 (tratamento.md), caso a caso."""
    linhas = consultar_view(
        banco_novo,
        [{"idade_mae": idade, "cod_escolaridade": nivel, "serie_escolar_mae": serie}],
        ["v.series_concluidas", "v.atraso_escolar"],
    )
    assert linhas == [(concluidas, atraso)]


def test_view_tem_uma_linha_por_nascimento(banco_novo):
    """Protege contra as junções com as faixas duplicarem ou perderem nascimentos."""
    nascimentos = [{"idade_mae": i, "consultas_prenatal": i % 12} for i in range(10, 60)]
    nascimentos += [{"idade_mae": None, "consultas_prenatal": None}]
    assert len(consultar_view(banco_novo, nascimentos, ["v.id_nascimento"])) == len(nascimentos)


# ---------- vw_proporcao_cidade ----------


def test_proporcao_cidade_caso_feito_a_mao(banco_novo):
    """Protege o indicador principal: o denominador inclui a idade ignorada, e ano sem adolescente dá 0."""
    with banco_novo.connect() as conexao:
        for contador, (data, idade) in enumerate([
            ("2021-01-10", 13), ("2021-02-10", 17), ("2021-03-10", 25), ("2021-04-10", None),
            ("2022-05-10", 30),
        ], start=1):
            conexao.execute(
                text("INSERT INTO nascimento (data_nascimento, contador, idade_mae) VALUES (:d, :c, :i)"),
                {"d": data, "c": contador, "i": idade},
            )
        linhas = conexao.execute(text("SELECT * FROM vw_proporcao_cidade ORDER BY ano")).mappings().all()
    # 2021: 2 de 4 nascimentos (a mãe de 13 e a de 17) = 50%; 2022: nenhum
    assert [dict(linha) for linha in linhas] == [
        {"ano": 2021, "nascidos_vivos": 4, "nascidos_maes_10_19": 2, "nascidos_maes_10_14": 1,
         "nascidos_maes_15_19": 1, "proporcao_10_19": 50, "proporcao_10_14": 25, "proporcao_15_19": 25},
        {"ano": 2022, "nascidos_vivos": 1, "nascidos_maes_10_19": 0, "nascidos_maes_10_14": 0,
         "nascidos_maes_15_19": 0, "proporcao_10_19": 0, "proporcao_10_14": 0, "proporcao_15_19": 0},
    ]


# ---------- vw_taxa_fecundidade_cidade ----------


def test_taxa_fecundidade_caso_feito_a_mao(banco_novo):
    """Protege a média anual do triênio (decisoes.md, 2026-10-19): só 2021–2023 e só mães de 15–19."""
    quadrado = "ST_Multi(ST_MakeEnvelope(0, 0, 1, 1, 31982))"
    with banco_novo.connect() as conexao:
        conexao.execute(text(f"INSERT INTO regiao_op VALUES (1, 'CENTRO', {quadrado})"))
        conexao.execute(text(f"INSERT INTO bairro VALUES (101, '4314902001', 'A', 1, {quadrado}), (102, '4314902002', 'B', 1, {quadrado})"))
        conexao.execute(text("INSERT INTO variavel_censo VALUES ('V01023', 'demografia', 'Mulheres de 15 a 19 anos')"))
        conexao.execute(text("INSERT INTO censo_bairro VALUES (101, 'V01023', 100), (102, 'V01023', 200)"))
        for contador, (data, idade) in enumerate([
            ("2021-06-01", 16), ("2021-07-01", 18), ("2022-06-01", 15), ("2023-06-01", 19),
            ("2023-07-01", 25),  # fora da faixa
            ("2020-06-01", 17),  # fora do triênio
            ("2023-08-01", 14),  # fora da faixa
        ], start=1):
            conexao.execute(
                text("INSERT INTO nascimento (data_nascimento, contador, idade_mae) VALUES (:d, :c, :i)"),
                {"d": data, "c": contador, "i": idade},
            )
        linha = conexao.execute(text("SELECT * FROM vw_taxa_fecundidade_cidade")).mappings().one()
    # 4 nascimentos em 3 anos = 1,33 por ano, sobre 300 mulheres: 1000 × 4 / 3 / 300 = 4,44
    assert dict(linha) == {
        "trienio": "2021–2023", "nascidos_maes_15_19": 4, "media_anual_nascidos": Decimal("1.33"),
        "mulheres_15_19": 300, "taxa_por_mil": Decimal("4.44"),
    }


# ---------- vw_indicadores_bairro ----------


def test_indicadores_bairro_caso_feito_a_mao(banco_novo):
    """Protege a virada do formato longo em colunas e cada percentual dos eixos sociais."""
    quadrado = "ST_Multi(ST_MakeEnvelope(0, 0, 1, 1, 31982))"
    valores = {
        "V0001": 1000, "V01023": 40, "V06004": 2500.5, "V06006": 1500,
        "V00644": 100, "V00645": 200, "V00748": 90, "V00749": 196,  # 286 de 300 alfabetizadas
        "FCU_V0001": 250, "V05200": 900, "V05207": 90, "V05210": 0, "V05213": 9, "V05222": 450,
    }
    with banco_novo.connect() as conexao:
        conexao.execute(text(f"INSERT INTO regiao_op VALUES (1, 'CENTRO', {quadrado})"))
        conexao.execute(text(f"INSERT INTO bairro VALUES (101, '4314902001', 'ANCHIETA', 1, {quadrado})"))
        for codigo, valor in valores.items():
            conexao.execute(text("INSERT INTO variavel_censo VALUES (:c, 'teste', 'teste')"), {"c": codigo})
            conexao.execute(text("INSERT INTO censo_bairro VALUES (101, :c, :v)"), {"c": codigo, "v": valor})
        linhas = conexao.execute(text("SELECT * FROM vw_indicadores_bairro")).mappings().all()
    assert len(linhas) == 1  # o "Não informado" não aparece
    linha = linhas[0]
    assert (linha["bairro"], linha["regiao_op"], linha["populacao"], linha["mulheres_15_19"]) == ("ANCHIETA", "CENTRO", 1000, 40)
    assert (linha["renda_media_responsavel"], linha["renda_mediana_responsavel"]) == (Decimal("2500.5"), 1500)
    assert (linha["pessoas_15_mais"], linha["alfabetizadas_15_mais"]) == (300, 286)
    assert {k: float(v) for k, v in linha.items() if k.startswith("pct_")} == {
        "pct_alfabetizados_15_mais": 95.33,  # 286 / 300
        "pct_favela": 25.0,                  # 250 / 1000
        "pct_sem_pavimentacao": 10.0,        # 90 / 900
        "pct_sem_bueiro": 0.0,
        "pct_sem_iluminacao": 1.0,           # 9 / 900
        "pct_sem_calcada": 50.0,             # 450 / 900
    }


# ---------- vw_atraso_escolar_cidade ----------


def test_atraso_escolar_cidade_caso_feito_a_mao(banco_novo):
    """Protege a proporção do atraso: sem informação fica fora do denominador, e faixa vazia dá NULL."""
    # data, idade, nível, série; o atraso de cada um está calculado ao lado (concluídas ≤ idade − 9)
    casos = [
        ("2021-01-10", 13, 1, 3),       # 3 ≤ 4: atraso
        ("2021-02-10", 16, 2, 8),       # 8 > 7: sem atraso
        ("2021-03-10", 17, 2, 6),       # 6 ≤ 8: atraso
        ("2021-04-10", 18, None, None),  # nível ignorado: sem informação
        ("2021-05-10", 25, 2, 8),       # fora de 10–19
        ("2022-01-10", 15, 2, 5),       # 5 ≤ 6: atraso
    ]
    with banco_novo.connect() as conexao:
        for contador, (data, idade, nivel, serie) in enumerate(casos, start=1):
            conexao.execute(text(
                "INSERT INTO nascimento (data_nascimento, contador, idade_mae, cod_escolaridade, serie_escolar_mae)"
                " VALUES (:d, :c, :i, :n, :s)"
            ), {"d": data, "c": contador, "i": idade, "n": nivel, "s": serie})
        linhas = conexao.execute(text("SELECT * FROM vw_atraso_escolar_cidade ORDER BY ano")).mappings().all()
    assert [dict(linha) for linha in linhas] == [
        {"ano": 2021, "maes_10_19": 4, "maes_10_19_sem_informacao": 1, "maes_10_19_com_informacao": 3,
         "maes_10_19_em_atraso": 2, "pct_atraso_10_19": Decimal("66.67"),
         "maes_10_14_com_informacao": 1, "maes_10_14_em_atraso": 1, "pct_atraso_10_14": 100,
         "maes_15_19_com_informacao": 2, "maes_15_19_em_atraso": 1, "pct_atraso_15_19": 50},
        {"ano": 2022, "maes_10_19": 1, "maes_10_19_sem_informacao": 0, "maes_10_19_com_informacao": 1,
         "maes_10_19_em_atraso": 1, "pct_atraso_10_19": 100,
         "maes_10_14_com_informacao": 0, "maes_10_14_em_atraso": 0, "pct_atraso_10_14": None,
         "maes_15_19_com_informacao": 1, "maes_15_19_em_atraso": 1, "pct_atraso_15_19": 100},
    ]
