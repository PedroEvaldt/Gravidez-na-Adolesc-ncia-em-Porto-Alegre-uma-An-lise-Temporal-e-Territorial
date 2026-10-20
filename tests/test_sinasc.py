from datetime import date

import pandas as pd
import pytest

from etl import sinasc


def serie(*valores):
    """Coluna como vem do DBF: tudo texto, vazio como string vazia."""
    return pd.Series(valores, dtype=object)


def lista(coluna):
    """Valores como lista do Python, com None no lugar de NULL."""
    return [None if pd.isna(v) else v for v in coluna]


def test_inteiro_aceita_espacos_e_vazio():
    """Protege a leitura do DBF, que traz espaços e campos vazios."""
    assert lista(sinasc.inteiro(serie("12", " 7 ", ""))) == [12, 7, None]


def test_inteiro_falha_com_texto_que_nao_e_numero():
    """Protege contra um valor estranho virar NULL sem ninguém ver."""
    with pytest.raises(ValueError):
        sinasc.inteiro(serie("12", "X"))


def test_codigo_9_vira_ausente():
    """Protege a regra do tratamento.md para ESCMAE2010, RACACORMAE e PARTO."""
    assert lista(sinasc.codigo(serie("0", "5", "9", ""))) == [0, 5, None, None]


def test_idade_00_e_acima_de_65_viram_ausente():
    """Protege os limites da idade da mãe, que o CHECK do banco também cobra."""
    assert lista(sinasc.idade_mae(serie("00", "12", "65", "66", "99", ""))) == [None, 12, 65, None, None, None]


def test_consultas_vazio_vira_zero_e_99_vira_ausente():
    """Protege a decisão de 2026-10-19: vazio é nenhuma consulta, 99 é ignorado."""
    assert lista(sinasc.consultas_prenatal(serie("", "00", "41", "99"))) == [0, 0, 41, None]


def test_semanas_99_vira_ausente():
    """Protege o código de ignorado da idade gestacional."""
    assert lista(sinasc.semanas_gestacao(serie("19", "45", "99", ""))) == [19, 45, None, None]


def test_peso_0000_e_9000_ou_mais_viram_ausente():
    """Protege os códigos de ignorado do peso, tirados dos .cnv do TabNet."""
    assert lista(sinasc.peso(serie("0000", "0100", "6035", "8999", "9000", "9999", ""))) == [
        None, 100, 6035, 8999, None, None, None,
    ]


def test_data_vem_como_ddmmaaaa():
    """Protege a leitura do DTNASC; uma data trocada (mês 13) faz a carga falhar."""
    assert lista(sinasc.data_nascimento(serie("15032021", "31122024"))) == [date(2021, 3, 15), date(2024, 12, 31)]
    with pytest.raises(ValueError):
        sinasc.data_nascimento(serie("15132021"))


def test_cnes_vazio_vira_ausente():
    """Protege o CODESTAB, que vem vazio em 820 registros."""
    assert lista(sinasc.cnes(serie("2237571", ""))) == ["2237571", None]


def test_transformar_monta_as_colunas_da_tabela():
    """Protege a ligação entre o DBF e a tabela nascimento: nomes, ordem e regras."""
    bruto = pd.DataFrame({
        "DTNASC": ["15032021"], "CONTADOR": ["123"], "IDADEMAE": ["16"], "ESCMAE2010": ["2"],
        "SERIESCMAE": ["7"], "RACACORMAE": [""], "CONSPRENAT": [""], "SEMAGESTAC": ["38"],
        "PESO": ["3200"], "PARTO": ["9"], "CODESTAB": ["2237571"], "CONSULTAS": ["1"],
    })
    linha = sinasc.transformar(bruto).iloc[0]
    assert {k: (None if pd.isna(v) else v) for k, v in linha.items()} == {
        "data_nascimento": date(2021, 3, 15), "contador": 123, "idade_mae": 16,
        "cod_escolaridade": 2, "serie_escolar_mae": 7, "cod_raca_cor": None,
        "consultas_prenatal": 0, "semanas_gestacao": 38, "peso_g": 3200,
        "cod_tipo_parto": None, "cnes_estabelecimento": "2237571",
    }
