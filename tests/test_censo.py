from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import text

from etl import censo
from tests.apoio import BAIRRO, REGIAO_OP, gravar_territorio


def serie(*valores):
    return pd.Series(valores, dtype=object)


def test_nome_do_tema_sai_do_arquivo_sem_acento():
    """Protege a convenção de nomes sem acento: "entorno_domicílios" vira "entorno_domicilios"."""
    assert censo.nome_do_tema(Path("Agregados_por_bairros_entorno_domicílios_BR.zip")) == "entorno_domicilios"
    assert censo.nome_do_tema(Path("Agregados_por_bairros_renda_responsavel_BR_20260508_csv.zip")) == "renda_responsavel"
    assert censo.nome_do_tema(Path("Agregados_por_municipios_caracteristicas_domicilio1_BR_20261021.zip")) == "caracteristicas_domicilio1"


def test_arquivos_por_municipio_espelham_os_por_bairro():
    """Protege a lista explícita: os mesmos 17 temas nos dois níveis, um arquivo por tema."""
    temas = [censo.nome_do_tema(Path(a)) for a in censo.TEMAS_BAIRRO]
    assert len(temas) == len(set(temas)) == 17
    assert [censo.nome_do_tema(Path(a)) for a in censo.TEMAS_MUNICIPIO] == temas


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


@pytest.mark.parametrize("chave", ["CD_BAIRRO", "CD_MUN"])
def test_favelas_soma_so_os_setores_de_favela(chave):
    """Protege a soma do tratamento.md nos dois níveis, e o zero dos territórios sem favela."""
    setores = pd.DataFrame({
        chave: ["A", "A", "A", "B"],
        "CD_FCU": ["43149020001", "43149020002", ".", "."],
        "v0001": ["100", "40", "50", "30"],
    })
    resultado = censo.favelas(setores, chave).set_index(chave)["valor"].to_dict()
    assert resultado == {"A": "140", "B": "0"}


# ---------- preparar ----------

TEMAS_BAIRRO = {"basico": pd.DataFrame({"CD_BAIRRO": ["4314902001"], "NM_BAIRRO": ["A"], "v0001": ["190"]})}
TEMAS_MUNICIPIO = {"basico": pd.DataFrame({
    "CD_MUN": ["4314902", "4304606"], "NM_MUN": ["Porto Alegre", "Canoas"], "v0001": ["190", "80"],
})}
DICIONARIO = pd.Series({"V0001": "Total de pessoas"})
SETORES = pd.DataFrame({  # setores do RS; só os de POA contam para o bairro
    "CD_MUN": ["4314902", "4314902", "4304606"],
    "CD_BAIRRO": ["4314902001", "4314902001", "4304606001"],
    "CD_FCU": ["43149020001", ".", "43046060001"],
    "v0001": ["140", "50", "30"],
})
IDS = {"4314902001": 101}


def test_preparar_monta_variaveis_e_valores_nos_dois_niveis():
    """Protege a ligação pelo código do IBGE, as favelas por nível e a lista única de variáveis."""
    variaveis, bairros, municipios = censo.preparar(TEMAS_BAIRRO, TEMAS_MUNICIPIO, DICIONARIO, SETORES, IDS)
    assert variaveis.to_dict("records") == [
        {"cod_variavel": "V0001", "tema": "basico", "descricao": "Total de pessoas"},
        censo.FAVELAS,
    ]
    assert bairros.to_dict("records") == [
        {"id_bairro": 101, "cod_variavel": "V0001", "valor": "190"},
        {"id_bairro": 101, "cod_variavel": "FCU_V0001", "valor": "140"},
    ]
    assert sorted(municipios.itertuples(index=False, name=None)) == [
        ("4304606", "FCU_V0001", "30"), ("4304606", "V0001", "80"),
        ("4314902", "FCU_V0001", "140"), ("4314902", "V0001", "190"),
    ]


@pytest.mark.parametrize(
    ("argumentos", "mensagem"),
    [
        ({"dicionario": pd.Series(dtype=object)}, "sem descrição"),
        ({"ids_bairro": {}}, "sem bairro no banco"),
        ({"por_tema_bairro": {**TEMAS_BAIRRO, "outro": TEMAS_BAIRRO["basico"]}}, "dois temas"),
        ({"por_tema_municipio": {"basico": TEMAS_MUNICIPIO["basico"].assign(V0002="1")}}, "diferentes por bairro e por município"),
    ],
)
def test_preparar_falha_quando_algo_nao_fecha(argumentos, mensagem):
    """Protege contra variável sem descrição, bairro sem território, código repetido ou níveis diferentes."""
    padrao = {"por_tema_bairro": TEMAS_BAIRRO, "por_tema_municipio": TEMAS_MUNICIPIO,
              "dicionario": pd.Series({"V0001": "Total de pessoas", "V0002": "x"}), "setores": SETORES, "ids_bairro": IDS}
    with pytest.raises(ValueError, match=mensagem):
        censo.preparar(**{**padrao, **argumentos})


# ---------- gravação no banco ----------


@pytest.mark.banco
def test_gravar_duas_vezes_da_o_mesmo_banco(banco_carga):
    """Protege a idempotência, o NULL do valor marcado e o decimal exato (sem passar por float)."""
    with banco_carga.begin() as conexao:
        gravar_territorio(conexao, REGIAO_OP, BAIRRO)
    renda = {"V06004": ["3000.5"], "V06006": ["X"]}
    temas_bairro = {"renda_responsavel": pd.DataFrame({"CD_BAIRRO": ["4314902001"], "NM_BAIRRO": ["A"], **renda})}
    temas_municipio = {"renda_responsavel": pd.DataFrame({"CD_MUN": ["4314902"], "NM_MUN": ["Porto Alegre"], **renda})}
    dicionario = pd.Series({"V06004": "Rendimento médio", "V06006": "Rendimento mediano"})
    preparado = censo.preparar(temas_bairro, temas_municipio, dicionario, SETORES, IDS)

    censo.gravar(banco_carga, *preparado)
    censo.gravar(banco_carga, *preparado)

    with banco_carga.connect() as conexao:
        bairros = conexao.execute(text("SELECT * FROM censo_bairro ORDER BY cod_variavel")).all()
        municipios = conexao.execute(text(
            "SELECT * FROM censo_municipio WHERE cod_municipio = '4314902' ORDER BY cod_variavel"
        )).all()
        n_variaveis = conexao.execute(text("SELECT count(*) FROM variavel_censo")).scalar()
    assert bairros == [(101, "FCU_V0001", Decimal("140")), (101, "V06004", Decimal("3000.5")), (101, "V06006", None)]
    assert municipios == [("4314902", "FCU_V0001", Decimal("140")), ("4314902", "V06004", Decimal("3000.5")),
                          ("4314902", "V06006", None)]
    assert n_variaveis == 3
