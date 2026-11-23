from datetime import date

import pandas as pd
import pytest
from sqlalchemy import text

from etl import sinasc
from tests.apoio import CANOAS, POA, gravar_territorio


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


@pytest.mark.parametrize("codigo", ["4314902", "43149", "43149X", ""])
def test_municipio_fora_do_formato_faz_a_carga_falhar(codigo):
    """Protege a ligação pelos 6 dígitos: um código de outro formato não pode se perder no mapa."""
    with pytest.raises(ValueError, match="CODMUNRES"):
        sinasc.municipio_6_digitos(serie("431490", codigo))


def test_com_municipio_troca_6_por_7_digitos():
    """Protege a ligação com a tabela municipio, e a falha quando um código não está nela."""
    nascimentos = pd.DataFrame({"contador": [1, 2], "codmunres": ["431490", "430460"]})
    mapa = {"431490": POA, "430460": CANOAS}
    assert list(sinasc.com_municipio(nascimentos, mapa)["cod_municipio"]) == [POA, CANOAS]
    with pytest.raises(ValueError, match="fora da tabela municipio"):
        sinasc.com_municipio(nascimentos, {"431490": POA})


def test_transformar_monta_as_colunas_da_tabela():
    """Protege a ligação entre o DBF e a tabela nascimento: nomes, ordem e regras."""
    bruto = pd.DataFrame({
        "DTNASC": ["15032021"], "CONTADOR": ["123"], "CODMUNRES": ["431490"], "IDADEMAE": ["16"], "ESCMAE2010": ["2"],
        "SERIESCMAE": ["7"], "RACACORMAE": [""], "CONSPRENAT": [""], "SEMAGESTAC": ["38"],
        "PESO": ["3200"], "PARTO": ["9"], "CODESTAB": ["2237571"], "CONSULTAS": ["1"],
    })
    linha = sinasc.transformar(bruto).iloc[0]
    assert {k: (None if pd.isna(v) else v) for k, v in linha.items()} == {
        "data_nascimento": date(2021, 3, 15), "contador": 123, "codmunres": "431490", "idade_mae": 16,
        "cod_escolaridade": 2, "serie_escolar_mae": 7, "cod_raca_cor": None,
        "consultas_prenatal": 0, "semanas_gestacao": 38, "peso_g": 3200,
        "cod_tipo_parto": None, "cnes_estabelecimento": "2237571",
    }


# ---------- gravação no banco ----------


def nascimentos(*linhas, municipio="431490"):
    """Nascimentos prontos para gravar a partir de (DTNASC, CONTADOR, IDADEMAE); o resto vazio."""
    vazio = {c: "" for c in ["ESCMAE2010", "SERIESCMAE", "RACACORMAE", "CONSPRENAT",
                             "SEMAGESTAC", "PESO", "PARTO", "CODESTAB"]}
    bruto = pd.DataFrame([{"DTNASC": d, "CONTADOR": c, "IDADEMAE": i, "CODMUNRES": municipio, **vazio}
                          for d, c, i in linhas])
    return sinasc.com_municipio(sinasc.transformar(bruto), {"431490": POA, "430460": CANOAS})


@pytest.fixture
def banco_com_territorio(banco_carga):
    with banco_carga.begin() as conexao:
        gravar_territorio(conexao)
    return banco_carga


def gravados(banco):
    with banco.connect() as conexao:
        return conexao.execute(text(
            "SELECT id_nascimento, ano, contador, idade_mae, cod_municipio, consultas_prenatal, peso_g"
            " FROM nascimento ORDER BY id_nascimento"
        )).all()


@pytest.mark.banco
def test_gravar_numera_na_ordem_de_ano_e_contador(banco_com_territorio):
    """Protege a reconstrução: o id_nascimento não depende da ordem dos arquivos."""
    banco_carga = banco_com_territorio
    sinasc.gravar(banco_carga, nascimentos(("01012022", "5", "20"), ("01012021", "9", ""), ("31122021", "2", "17")))
    assert [(id_, ano, contador) for id_, ano, contador, *_ in gravados(banco_carga)] == [
        (1, 2021, 2), (2, 2021, 9), (3, 2022, 5),
    ]


@pytest.mark.banco
def test_gravar_grava_null_e_o_vazio_das_consultas_como_zero(banco_com_territorio):
    """Protege a passagem pelo COPY: ausente vira NULL de verdade, e não o texto "nan"."""
    sinasc.gravar(banco_com_territorio, nascimentos(("01012021", "9", "")))
    assert gravados(banco_com_territorio) == [(1, 2021, 9, None, POA, 0, None)]


@pytest.mark.banco
def test_gravar_de_novo_atualiza_sem_duplicar(banco_com_territorio):
    """Protege a idempotência, e a correção que o DATASUS fizer num registro, inclusive no município."""
    banco_carga = banco_com_territorio
    sinasc.gravar(banco_carga, nascimentos(("01012021", "9", "16"), ("02012021", "10", "30")))
    antes = gravados(banco_carga)

    sinasc.gravar(banco_carga, nascimentos(("01012021", "9", "16"), ("02012021", "10", "30")))
    assert gravados(banco_carga) == antes

    sinasc.gravar(banco_carga, nascimentos(("01012021", "9", "17"), municipio="430460"))  # o DATASUS corrigiu
    assert gravados(banco_carga)[0] == (1, 2021, 9, 17, CANOAS, 0, None)


def test_cnes_desconhecido_vira_ausente():
    """Protege a decisão de 2026-10-20: código fora do CNES vira NULL; o conhecido e o vazio ficam."""
    nascimentos = pd.DataFrame({"cnes_estabelecimento": ["2237571", "0000296", None]})
    assert lista(sinasc.anular_cnes_desconhecidos(nascimentos, {"2237571"})["cnes_estabelecimento"]) == [
        "2237571", None, None,
    ]


@pytest.mark.banco
def test_carga_para_se_o_cnes_nao_foi_carregado(banco_carga):
    """Protege a ordem de carga: com a tabela estabelecimento vazia, todos os códigos seriam anulados."""
    with pytest.raises(ValueError, match="carregue o CNES antes"):
        sinasc.ler_cnes_conhecidos(banco_carga)


@pytest.mark.banco
def test_carga_para_se_o_territorio_nao_foi_carregado(banco_carga):
    """Protege a ordem de carga: sem municípios, nenhum nascimento teria onde se ligar."""
    with pytest.raises(ValueError, match="carregue o território antes"):
        sinasc.ler_municipios(banco_carga)
