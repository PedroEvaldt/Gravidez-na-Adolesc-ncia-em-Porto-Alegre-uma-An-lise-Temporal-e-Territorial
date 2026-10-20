from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import text

from etl import censo


def serie(*valores):
    return pd.Series(valores, dtype=object)


def test_nome_do_tema_sai_do_arquivo_sem_acento():
    """Protege a convenção de nomes sem acento: "entorno_domicílios" vira "entorno_domicilios"."""
    assert censo.nome_do_tema(Path("Agregados_por_bairros_entorno_domicílios_BR.zip")) == "entorno_domicilios"
    assert censo.nome_do_tema(Path("Agregados_por_bairros_renda_responsavel_BR_20260508_csv.zip")) == "renda_responsavel"


def test_valor_marcado_vira_ausente_e_decimal_vira_ponto():
    """Protege as regras do CLAUDE.md: marcado vira NULL (nunca zero), e vírgula ou ponto decimal."""
    assert list(censo.valor(serie("X", ".", "2,5", "3000.5", "12", "0"))) == [None, None, "2.5", "3000.5", "12", "0"]


@pytest.mark.parametrize("estranho", ["", "abc", "1.234,5"])
def test_valor_estranho_faz_a_carga_falhar(estranho):
    """Protege contra um formato novo virar NULL ou um número errado sem ninguém ver."""
    with pytest.raises(ValueError, match="não são número"):
        censo.valor(serie("12", estranho))


def test_para_longo_uma_linha_por_bairro_e_variavel():
    """Protege o formato longo e os códigos em maiúsculas (o tema básico usa "v0001")."""
    tabela = pd.DataFrame({"CD_BAIRRO": ["4314902001", "4314902002"], "NM_BAIRRO": ["A", "B"],
                           "v0001": ["10", "20"], "V0005": ["2,5", "X"]})
    longo = censo.para_longo(tabela)
    assert sorted(longo.itertuples(index=False, name=None), key=str) == sorted([
        ("4314902001", "V0001", "10"), ("4314902002", "V0001", "20"),
        ("4314902001", "V0005", "2.5"), ("4314902002", "V0005", None),
    ], key=str)


def test_favelas_soma_so_os_setores_de_favela():
    """Protege a soma do tratamento.md, e o zero dos bairros sem favela."""
    setores = pd.DataFrame({
        "CD_BAIRRO": ["4314902001", "4314902001", "4314902001", "4314902002"],
        "CD_FCU": ["43149020001", "43149020002", ".", "."],
        "v0001": ["100", "40", "50", "30"],
    })
    resultado = censo.favelas(setores).set_index("CD_BAIRRO")["valor"].to_dict()
    assert resultado == {"4314902001": "140", "4314902002": "0"}


# ---------- preparar ----------

TEMAS = {"basico": pd.DataFrame({"CD_BAIRRO": ["4314902001"], "NM_BAIRRO": ["A"], "v0001": ["190"]})}
DICIONARIO = pd.Series({"V0001": "Total de pessoas"})
SETORES = pd.DataFrame({"CD_BAIRRO": ["4314902001"] * 2, "CD_FCU": ["43149020001", "."], "v0001": ["140", "50"]})
IDS = {"4314902001": 101}


def test_preparar_monta_variaveis_e_valores_com_as_favelas():
    """Protege a ligação pelo código do IBGE e a variável calculada das favelas."""
    variaveis, valores = censo.preparar(TEMAS, DICIONARIO, SETORES, IDS)
    assert variaveis.to_dict("records") == [
        {"cod_variavel": "V0001", "tema": "basico", "descricao": "Total de pessoas"},
        censo.FAVELAS,
    ]
    assert valores.to_dict("records") == [
        {"id_bairro": 101, "cod_variavel": "V0001", "valor": "190"},
        {"id_bairro": 101, "cod_variavel": "FCU_V0001", "valor": "140"},
    ]


@pytest.mark.parametrize(
    ("argumentos", "mensagem"),
    [
        ({"dicionario": pd.Series(dtype=object)}, "sem descrição"),
        ({"ids_bairro": {}}, "sem bairro no banco"),
        ({"por_tema": {**TEMAS, "outro": TEMAS["basico"]}}, "dois temas"),
    ],
)
def test_preparar_falha_quando_algo_nao_fecha(argumentos, mensagem):
    """Protege contra variável sem descrição, bairro sem território ou código repetido entre temas."""
    padrao = {"por_tema": TEMAS, "dicionario": DICIONARIO, "setores": SETORES, "ids_bairro": IDS}
    with pytest.raises(ValueError, match=mensagem):
        censo.preparar(**{**padrao, **argumentos})


# ---------- gravação no banco ----------


@pytest.mark.banco
def test_gravar_duas_vezes_da_o_mesmo_banco(banco_carga):
    """Protege a idempotência, o NULL do valor marcado e o decimal exato (sem passar por float)."""
    quadrado = "ST_Multi(ST_MakeEnvelope(0, 0, 1, 1, 31982))"
    with banco_carga.begin() as conexao:
        conexao.execute(text(f"INSERT INTO regiao_op VALUES (1, 'CENTRO', {quadrado})"))
        conexao.execute(text(f"INSERT INTO bairro VALUES (101, '4314902001', 'ANCHIETA', 1, {quadrado})"))
    temas = {"renda_responsavel": pd.DataFrame({
        "CD_BAIRRO": ["4314902001"], "NM_BAIRRO": ["A"], "V06004": ["3000.5"], "V06006": ["X"],
    })}
    dicionario = pd.Series({"V06004": "Rendimento médio", "V06006": "Rendimento mediano"})
    preparado = censo.preparar(temas, dicionario, SETORES, IDS)

    censo.gravar(banco_carga, *preparado)
    censo.gravar(banco_carga, *preparado)

    with banco_carga.connect() as conexao:
        linhas = conexao.execute(text("SELECT * FROM censo_bairro ORDER BY cod_variavel")).all()
        n_variaveis = conexao.execute(text("SELECT count(*) FROM variavel_censo")).scalar()
    assert linhas == [(101, "FCU_V0001", Decimal("140")), (101, "V06004", Decimal("3000.5")), (101, "V06006", None)]
    assert n_variaveis == 3
