import pandas as pd
import pytest
from sqlalchemy import text

from etl import cnes
from tests.apoio import gravar_territorio

MUNICIPIOS = {"431490": "4314902", "430460": "4304606"}  # 6 dígitos → código do IBGE, só o RS


def estabelecimentos(*linhas):
    """Linhas de tbEstabelecimento a partir de (CNES, nome, município gestor de 6 dígitos)."""
    return pd.DataFrame(linhas, columns=["CO_CNES", "NO_FANTASIA", "CO_MUNICIPIO_GESTOR"])


def lista(coluna):
    return [None if pd.isna(v) else v for v in coluna]


def test_mais_recente_fica_com_a_primeira_base():
    """Protege a escolha da base: o nome e o município vêm da mais recente em que o CNES aparece."""
    nova = estabelecimentos(("1", "NOME NOVO", "431490"))
    antiga = estabelecimentos(("1", "NOME ANTIGO", "431490"), ("2", "SÓ NA ANTIGA", "431490"))
    juntas = cnes.mais_recente([nova, antiga])
    assert dict(zip(juntas["CO_CNES"], juntas["NO_FANTASIA"])) == {"1": "NOME NOVO", "2": "SÓ NA ANTIGA"}


def test_preparar_liga_o_municipio_e_deixa_fora_do_rs_sem_municipio():
    """Protege a regra de 2026-11-23: município do gestor pelos 6 dígitos, NULL fora do RS."""
    estab = estabelecimentos(
        ("0000001", "EM POA", "431490"),
        ("0000002", "EM CANOAS", "430460"),
        ("0000003", "EM MINAS", "310510"),
        ("0000004", "NÃO CITADO", "431490"),
    )
    linhas = cnes.preparar(estab, {"0000001", "0000002", "0000003"}, MUNICIPIOS)
    assert list(zip(linhas["cnes"], linhas["nome"], lista(linhas["cod_municipio"]))) == [
        ("0000001", "EM POA", "4314902"), ("0000002", "EM CANOAS", "4304606"), ("0000003", "EM MINAS", None),
    ]


def test_preparar_deixa_de_fora_o_citado_que_nao_existe():
    """Protege a decisão de 2026-10-20: o código inexistente não vira um estabelecimento inventado."""
    linhas = cnes.preparar(estabelecimentos(("0000001", "A", "431490")), {"0000001", "0000009"}, MUNICIPIOS)
    assert list(linhas["cnes"]) == ["0000001"]


@pytest.mark.banco
def test_gravar_duas_vezes_da_o_mesmo_banco(banco_carga):
    """Protege a idempotência e o NULL do município, que não pode virar NaN no INSERT."""
    with banco_carga.begin() as conexao:
        gravar_territorio(conexao)
    linhas = pd.DataFrame({"cnes": ["2237571", "2143852"], "nome": ["HOSPITAL A", "HOSPITAL EM MINAS"],
                           "cod_municipio": ["4314902", None]})
    cnes.gravar(banco_carga, linhas)
    cnes.gravar(banco_carga, linhas)
    with banco_carga.connect() as conexao:
        assert conexao.execute(text("SELECT * FROM estabelecimento ORDER BY cnes")).all() == [
            ("2143852", "HOSPITAL EM MINAS", None), ("2237571", "HOSPITAL A", "4314902"),
        ]
