"""Testes das views de sql/views, com casos calculados à mão num banco criado do zero."""

from decimal import Decimal

import pytest
from sqlalchemy import text

from tests.apoio import BAIRRO, CANOAS, PELOTAS, POA, REGIAO_OP, gravar_territorio

pytestmark = pytest.mark.banco


def inserir(conexao, nascimentos):
    """Grava nascimentos dados como (data, município, idade) ou dicts de colunas."""
    for contador, nasc in enumerate(nascimentos, start=1):
        if not isinstance(nasc, dict):
            data, municipio, idade = nasc
            nasc = {"data_nascimento": data, "cod_municipio": municipio, "idade_mae": idade}
        valores = {"data_nascimento": "2021-03-15", "cod_municipio": POA, "contador": contador, **nasc}
        conexao.execute(
            text(f"INSERT INTO nascimento ({', '.join(valores)}) VALUES ({', '.join(':' + c for c in valores)})"),
            valores,
        )


def consultar_view(banco, nascimentos, colunas):
    """Grava os nascimentos (dicts de colunas) e lê a vw_nascimento; tudo é desfeito no fim."""
    with banco.connect() as conexao:
        gravar_territorio(conexao)
        for contador, colunas_nasc in enumerate(nascimentos, start=1):
            valores = {"data_nascimento": "2021-03-15", "cod_municipio": POA, "contador": contador, **colunas_nasc}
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
    """Protege o indicador principal: só POA, o denominador inclui a idade ignorada, e ano sem adolescente dá 0."""
    with banco_novo.connect() as conexao:
        gravar_territorio(conexao)
        inserir(conexao, [
            ("2021-01-10", POA, 13), ("2021-02-10", POA, 17), ("2021-03-10", POA, 25), ("2021-04-10", POA, None),
            ("2022-05-10", POA, 30),
            ("2021-06-10", CANOAS, 16),  # outro município: fica de fora
        ])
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
    """Protege a média anual do triênio (decisoes.md, 2026-10-19): só POA, só 2021–2023 e só mães de 15–19."""
    with banco_novo.connect() as conexao:
        gravar_territorio(conexao)
        conexao.execute(text("INSERT INTO variavel_censo VALUES ('V01023', 'demografia', 'Mulheres de 15 a 19 anos')"))
        conexao.execute(text(f"INSERT INTO censo_municipio VALUES ('{POA}', 'V01023', 300), ('{CANOAS}', 'V01023', 50)"))
        inserir(conexao, [
            ("2021-06-01", POA, 16), ("2021-07-01", POA, 18), ("2022-06-01", POA, 15), ("2023-06-01", POA, 19),
            ("2023-07-01", POA, 25),     # fora da faixa
            ("2020-06-01", POA, 17),     # fora do triênio
            ("2023-08-01", POA, 14),     # fora da faixa
            ("2022-08-01", CANOAS, 17),  # outro município
        ])
        linha = conexao.execute(text("SELECT * FROM vw_taxa_fecundidade_cidade")).mappings().one()
    # 4 nascimentos em 3 anos = 1,33 por ano, sobre 300 mulheres: 1000 × 4 / 3 / 300 = 4,44
    assert dict(linha) == {
        "trienio": "2021–2023", "nascidos_maes_15_19": 4, "media_anual_nascidos": Decimal("1.33"),
        "mulheres_15_19": 300, "taxa_por_mil": Decimal("4.44"),
    }


# ---------- vw_indicadores_bairro ----------


# um território com 1.000 pessoas; o mesmo caso vale para o bairro e para o município
EIXOS = {
        "V0001": 1000, "V01023": 40, "V06004": 2500.5, "V06006": 1500,
        "V00644": 100, "V00645": 200, "V00748": 90, "V00749": 196,  # 286 de 300 alfabetizadas
    "FCU_V0001": 250, "V05200": 900, "V05207": 90, "V05210": 0, "V05213": 9, "V05222": 450,
}
PERCENTUAIS = {
    "pct_alfabetizados_15_mais": 95.33,  # 286 / 300
    "pct_favela": 25.0,                  # 250 / 1000
    "pct_sem_pavimentacao": 10.0,        # 90 / 900
    "pct_sem_bueiro": 0.0,
    "pct_sem_iluminacao": 1.0,           # 9 / 900
    "pct_sem_calcada": 50.0,             # 450 / 900
}


def test_indicadores_bairro_caso_feito_a_mao(banco_novo):
    """Protege a virada do formato longo em colunas e cada percentual dos eixos sociais."""
    valores = EIXOS
    with banco_novo.connect() as conexao:
        gravar_territorio(conexao, REGIAO_OP, BAIRRO)
        for codigo, valor in valores.items():
            conexao.execute(text("INSERT INTO variavel_censo VALUES (:c, 'teste', 'teste')"), {"c": codigo})
            conexao.execute(text("INSERT INTO censo_bairro VALUES (101, :c, :v)"), {"c": codigo, "v": valor})
        linhas = conexao.execute(text("SELECT * FROM vw_indicadores_bairro")).mappings().all()
    assert len(linhas) == 1
    linha = linhas[0]
    assert (linha["bairro"], linha["regiao_op"], linha["populacao"], linha["mulheres_15_19"]) == ("ANCHIETA", "CENTRO", 1000, 40)
    assert (linha["renda_media_responsavel"], linha["renda_mediana_responsavel"]) == (Decimal("2500.5"), 1500)
    assert (linha["pessoas_15_mais"], linha["alfabetizadas_15_mais"]) == (300, 286)
    assert {k: float(v) for k, v in linha.items() if k.startswith("pct_")} == PERCENTUAIS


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
        gravar_territorio(conexao)
        inserir(conexao, [
            {"data_nascimento": d, "idade_mae": i, "cod_escolaridade": n, "serie_escolar_mae": s} for d, i, n, s in casos
        ] + [{"data_nascimento": "2021-06-10", "cod_municipio": CANOAS, "idade_mae": 14,  # outro município
              "cod_escolaridade": 1, "serie_escolar_mae": 1}])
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


# ---------- vw_indicadores_municipio ----------


def test_indicadores_municipio_caso_feito_a_mao(banco_novo):
    """Protege a mesma virada em colunas por município, com a região imediata e a concentração urbana."""
    with banco_novo.connect() as conexao:
        gravar_territorio(conexao)
        for codigo, valor in EIXOS.items():
            conexao.execute(text("INSERT INTO variavel_censo VALUES (:c, 'teste', 'teste')"), {"c": codigo})
            conexao.execute(text(f"INSERT INTO censo_municipio VALUES ('{POA}', :c, :v)"), {"c": codigo, "v": valor})
        linhas = conexao.execute(text("SELECT * FROM vw_indicadores_municipio")).mappings().all()
    assert len(linhas) == 1  # Canoas e Pelotas não têm Censo neste caso
    linha = linhas[0]
    assert (linha["municipio"], linha["regiao_imediata"], linha["concentracao_urbana"]) == ("Porto Alegre", "Porto Alegre", "Porto Alegre/RS")
    assert (linha["populacao"], linha["renda_mediana_responsavel"]) == (1000, 1500)
    assert {k: float(v) for k, v in linha.items() if k.startswith("pct_")} == PERCENTUAIS


# ---------- vw_proporcao_grupo ----------


def test_proporcao_grupo_separa_poa_da_concentracao_e_do_resto(banco_novo):
    """Protege os três grupos da comparação: cada município cai num só, e a soma dá o RS."""
    with banco_novo.connect() as conexao:
        gravar_territorio(conexao)
        inserir(conexao, [
            ("2021-01-10", POA, 16), ("2021-02-10", POA, 30),
            ("2021-03-10", CANOAS, 15), ("2021-04-10", CANOAS, 18), ("2021-05-10", CANOAS, 40), ("2021-06-10", CANOAS, None),
            ("2021-07-10", PELOTAS, 25),
        ])
        linhas = conexao.execute(text(
            "SELECT grupo, nascidos_vivos, nascidos_maes_10_19, proporcao_10_19 FROM vw_proporcao_grupo ORDER BY ordem_grupo"
        )).all()
    assert [(g, n, a, float(p)) for g, n, a, p in linhas] == [
        ("Porto Alegre", 2, 1, 50.0),
        ("Concentração urbana (sem POA)", 4, 2, 50.0),  # Canoas: 2 de 4, a idade ignorada no denominador
        ("Resto do RS", 1, 0, 0.0),
    ]


# ---------- vw_municipio_trienio e vw_correlacao_municipio ----------


def nascimentos_em_massa(conexao, municipio, total, adolescentes, inicio):
    """total nascimentos em 2022 no município, os primeiros adolescentes com 17 anos e o resto com 25."""
    conexao.execute(text("""
        INSERT INTO nascimento (data_nascimento, contador, cod_municipio, idade_mae)
        SELECT '2022-06-01', :inicio + g, :m, CASE WHEN g <= :a THEN 17 ELSE 25 END
        FROM generate_series(1, :total) AS g
    """), {"inicio": inicio, "m": municipio, "a": adolescentes, "total": total})


def test_municipio_trienio_caso_feito_a_mao(banco_novo):
    """Protege a proporção e a taxa por município e o corte de 300 nascimentos (decisoes.md, 2026-11-23)."""
    with banco_novo.connect() as conexao:
        gravar_territorio(conexao)
        conexao.execute(text("INSERT INTO variavel_censo VALUES ('V01023', 'demografia', 'Mulheres de 15 a 19 anos')"))
        conexao.execute(text(f"INSERT INTO censo_municipio VALUES ('{POA}', 'V01023', 1000), ('{CANOAS}', 'V01023', 100)"))
        nascimentos_em_massa(conexao, POA, 300, 30, 0)
        nascimentos_em_massa(conexao, CANOAS, 299, 60, 1000)
        inserir(conexao, [("2020-01-10", POA, 17)])  # fora do triênio
        linhas = conexao.execute(text(
            "SELECT municipio, nascidos_vivos, proporcao_10_19, taxa_por_mil, analisavel FROM vw_municipio_trienio ORDER BY 1"
        )).all()
    # POA: 30 de 300 = 10%; taxa = 1000 × (30 / 3) / 1000 = 10 por mil. Canoas: 60 de 299, abaixo do corte
    assert [(m, n, float(p), float(t), a) for m, n, p, t, a in linhas] == [
        ("Canoas", 299, 20.07, 200.0, False),
        ("Porto Alegre", 300, 10.0, 10.0, True),
    ]


def test_correlacao_caso_feito_a_mao(banco_novo):
    """Protege a correlação: só municípios analisáveis, Pearson nos valores e Spearman nos postos médios."""
    municipios = [  # código, renda mediana, adolescentes em 300 nascimentos
        (POA, 3000, 30), (CANOAS, 2000, 60), (PELOTAS, 1000, 75), ("4300406", 1000, 90),
    ]
    with banco_novo.connect() as conexao:
        gravar_territorio(conexao, "INSERT INTO municipio VALUES ('4300406', 'Alegrete', '430003', NULL, "
                                   "ST_Multi(ST_MakeEnvelope(0, 0, 1, 1, 31982)))")
        conexao.execute(text("INSERT INTO variavel_censo VALUES ('V01023', 'demografia', 'x'), ('V06006', 'renda_responsavel', 'x')"))
        for i, (codigo, renda, adolescentes) in enumerate(municipios):
            conexao.execute(text("INSERT INTO censo_municipio VALUES (:m, 'V01023', 100), (:m, 'V06006', :r)"),
                            {"m": codigo, "r": renda})
            nascimentos_em_massa(conexao, codigo, 300, adolescentes, 1000 * i)
        linha = conexao.execute(text(
            "SELECT * FROM vw_correlacao_municipio WHERE eixo = 'Renda mediana do responsável'"
        )).mappings().one()
    # proporções 10, 20, 25 e 30%; postos da renda com empate: 4, 3, 1,5 e 1,5 (feito à mão: −0,97 e −0,95)
    assert (linha["municipios"], linha["pearson_proporcao"], linha["spearman_proporcao"]) == (4, Decimal("-0.97"), Decimal("-0.95"))


# ---------- vw_perfil_maes_poa ----------


def test_perfil_maes_poa_caso_feito_a_mao(banco_novo):
    """Protege o perfil: só POA, dois grupos de idade e o percentual sobre quem tem a informação."""
    with banco_novo.connect() as conexao:
        gravar_territorio(conexao)
        inserir(conexao, [
            {"idade_mae": 16, "cod_raca_cor": 2, "cod_tipo_parto": 1, "semanas_gestacao": 36, "peso_g": 2400},
            {"idade_mae": 18, "cod_raca_cor": 1, "cod_tipo_parto": 1, "semanas_gestacao": 39, "peso_g": 3100},
            {"idade_mae": 17, "cod_raca_cor": None, "cod_tipo_parto": 2, "semanas_gestacao": None, "peso_g": 3300},
            {"idade_mae": 30, "cod_raca_cor": 1, "cod_tipo_parto": 2, "semanas_gestacao": 38, "peso_g": 3500},
            {"idade_mae": None, "cod_raca_cor": 1},                              # idade ignorada: fora
            {"cod_municipio": CANOAS, "idade_mae": 15, "cod_raca_cor": 2},        # outro município: fora
        ])
        linhas = conexao.execute(text(
            "SELECT grupo_idade, dimensao, categoria, nascidos, pct FROM vw_perfil_maes_poa"
            " WHERE dimensao IN ('Raça/cor da mãe', 'Tipo de parto', 'Duração da gestação')"
            " ORDER BY ordem_grupo, ordem_dimensao, ordem_categoria"
        )).all()
    assert [(g, d, c, n, float(p)) for g, d, c, n, p in linhas] == [
        ("10–19", "Raça/cor da mãe", "Branca", 1, 50.0),  # a raça ignorada fica fora do denominador
        ("10–19", "Raça/cor da mãe", "Preta", 1, 50.0),
        ("10–19", "Tipo de parto", "Vaginal", 2, 66.67),
        ("10–19", "Tipo de parto", "Cesário", 1, 33.33),
        ("10–19", "Duração da gestação", "Pré-termo (menos de 37 semanas)", 1, 50.0),
        ("10–19", "Duração da gestação", "A termo (37 semanas ou mais)", 1, 50.0),
        ("20 ou mais", "Raça/cor da mãe", "Branca", 1, 100.0),
        ("20 ou mais", "Tipo de parto", "Cesário", 1, 100.0),
        ("20 ou mais", "Duração da gestação", "A termo (37 semanas ou mais)", 1, 100.0),
    ]

