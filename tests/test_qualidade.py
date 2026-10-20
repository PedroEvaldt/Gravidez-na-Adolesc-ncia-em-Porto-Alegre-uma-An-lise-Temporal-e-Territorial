"""Checagens de qualidade da etapa 30, no banco do compose já carregado (etl.reconstruir).

Comparam o banco com referências externas e com os arquivos brutos. Os testes que leem
data/raw são pulados quando os arquivos não existem.
"""

import pandas as pd
import pytest
from sqlalchemy import text

from etl.censo import SETORES_BASICO, ler_setores
from etl.normalizacao import normalizar_nome
from etl.territorio import OBSERVAPOA

pytestmark = pytest.mark.banco

POP_OBSERVAPOA = OBSERVAPOA / "Pop_Bairro_Censo_2022.csv"

# nascimentos de mães residentes em POA em cada arquivo do SINASC (dados.md, etapa 0)
TOTAL_POR_ANO = {
    2017: 18_490, 2018: 17_579, 2019: 16_520, 2020: 15_687,
    2021: 14_153, 2022: 13_679, 2023: 13_663, 2024: 12_850,
}


def consultar(banco, sql):
    with banco.connect() as conexao:
        return conexao.execute(text(sql)).all()


def test_total_por_ano_igual_ao_dos_arquivos(banco_carregado):
    """Protege a carga do SINASC: nenhum nascimento perdido ou duplicado em nenhum ano."""
    assert dict(consultar(banco_carregado, "SELECT ano, count(*) FROM nascimento GROUP BY ano")) == TOTAL_POR_ANO


def test_referencias_da_sms(banco_carregado):
    """Protege contra um desvio do que a SMS publica (CLAUDE.md, "Checagens de referência")."""
    (total_2021,), = consultar(banco_carregado, "SELECT count(*) FROM nascimento WHERE ano = 2021")
    assert abs(total_2021 - 14_149) / 14_149 < 0.001  # o arquivo tem 4 a mais que a SMS (dados.md)
    (total_2023, pct_10_19), = consultar(banco_carregado, """
        SELECT count(*), round(100.0 * count(*) FILTER (WHERE idade_mae BETWEEN 10 AND 19) / count(*), 2)
        FROM nascimento WHERE ano = 2023
    """)
    assert (total_2023, float(pct_10_19)) == (13_663, 6.41)


# (tabela, coluna) → (tabela referenciada, coluna referenciada); as 9 FKs do modelo lógico
FKS = [
    ("bairro", "id_regiao_op", "regiao_op", "id_regiao_op"),
    ("nascimento", "id_bairro", "bairro", "id_bairro"),
    ("nascimento", "cod_escolaridade", "escolaridade_mae", "cod_escolaridade"),
    ("nascimento", "cod_raca_cor", "raca_cor", "cod_raca_cor"),
    ("nascimento", "cod_tipo_parto", "tipo_parto", "cod_tipo_parto"),
    ("nascimento", "cnes_estabelecimento", "estabelecimento", "cnes"),
    ("censo_bairro", "id_bairro", "bairro", "id_bairro"),
    ("censo_bairro", "cod_variavel", "variavel_censo", "cod_variavel"),
    ("estabelecimento", "id_bairro", "bairro", "id_bairro"),
]


@pytest.mark.parametrize(("tabela", "coluna", "referencia", "coluna_ref"), FKS)
def test_nenhuma_fk_orfa(banco_carregado, tabela, coluna, referencia, coluna_ref):
    """Protege a integridade, inclusive se alguém desligar uma FK para carregar mais rápido."""
    (orfas,), = consultar(banco_carregado, f"""
        SELECT count(*) FROM {tabela} t
        WHERE t.{coluna} IS NOT NULL AND NOT EXISTS (SELECT 1 FROM {referencia} r WHERE r.{coluna_ref} = t.{coluna})
    """)
    assert orfas == 0


def test_todas_as_fks_existem_e_estao_validadas(banco_carregado):
    """Protege contra uma FK apagada ou criada como NOT VALID, que não confere as linhas antigas."""
    fks = consultar(banco_carregado, """
        SELECT conrelid::regclass::text, a.attname, confrelid::regclass::text, convalidated
        FROM pg_constraint c JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
        WHERE contype = 'f'
    """)
    assert sorted(fks) == sorted((t, c, r, True) for t, c, r, _ in FKS)


def test_censo_completo_em_todos_os_bairros(banco_carregado):
    """Protege o formato longo: cada um dos 94 bairros tem um valor para cada variável."""
    (bairros, variaveis, valores), = consultar(banco_carregado, """
        SELECT count(DISTINCT id_bairro), (SELECT count(*) FROM variavel_censo), count(*) FROM censo_bairro
    """)
    assert (bairros, valores) == (94, 94 * variaveis)


@pytest.mark.skipif(not POP_OBSERVAPOA.exists(), reason="sem os dados brutos em data/raw")
def test_populacao_igual_a_do_observapoa(banco_carregado):
    """Protege a ligação bairro do IBGE → bairro oficial: a população bate com a do ObservaPOA."""
    # o CSV tem título na 1ª linha e, depois dos 94 bairros, o total e um rodapé
    pop = pd.read_csv(POP_OBSERVAPOA, sep=";", encoding="latin-1", skiprows=1, dtype=str).iloc[:94]
    observapoa = dict(zip(pop["Bairro"].map(normalizar_nome), pop["Número"].str.replace(".", "", regex=False).astype(int)))
    banco = {
        normalizar_nome(nome): int(valor)
        for nome, valor in consultar(banco_carregado, """
            SELECT b.nome, c.valor FROM censo_bairro c JOIN bairro b USING (id_bairro) WHERE c.cod_variavel = 'V0001'
        """)
    }
    assert banco == observapoa


@pytest.mark.skipif(not SETORES_BASICO.exists(), reason="sem os dados brutos em data/raw")
def test_soma_dos_setores_igual_a_populacao_do_bairro(banco_carregado):
    """Protege a soma das favelas: os setores de cada bairro somam a população publicada por bairro."""
    setores = ler_setores()
    soma = setores["v0001"].astype(int).groupby(setores["CD_BAIRRO"]).sum().to_dict()
    publicado = {
        codigo: int(valor)
        for codigo, valor in consultar(banco_carregado, """
            SELECT b.codigo_ibge, c.valor FROM censo_bairro c JOIN bairro b USING (id_bairro) WHERE c.cod_variavel = 'V0001'
        """)
    }
    assert soma == publicado


def test_view_da_proporcao_bate_com_a_sms(banco_carregado):
    """Protege a view do indicador principal com os números reais: totais por ano e os 6,41% de 2023."""
    linhas = consultar(banco_carregado, "SELECT ano, nascidos_vivos, proporcao_10_19 FROM vw_proporcao_cidade")
    assert {ano: total for ano, total, _ in linhas} == TOTAL_POR_ANO
    assert {ano: float(pct) for ano, _, pct in linhas}[2023] == 6.41


def test_taxa_de_fecundidade_da_cidade(banco_carregado):
    """Protege a view da taxa com os números reais: 2.848 nascimentos e 37.105 mulheres (validacao.md)."""
    (nascidos, mulheres, taxa), = consultar(
        banco_carregado, "SELECT nascidos_maes_15_19, mulheres_15_19, taxa_por_mil FROM vw_taxa_fecundidade_cidade"
    )
    assert (nascidos, int(mulheres), float(taxa)) == (2_848, 37_105, 25.59)


def test_estabelecimentos_do_cnes(banco_carregado):
    """Protege a carga do CNES e as duas decisões de 2026-10-20 com os números reais."""
    (total, com_bairro, sem_estabelecimento), = consultar(banco_carregado, """
        SELECT (SELECT count(*) FROM estabelecimento), (SELECT count(id_bairro) FROM estabelecimento),
               (SELECT count(*) FROM nascimento WHERE cnes_estabelecimento IS NULL)
    """)
    assert (total, com_bairro, sem_estabelecimento) == (157, 25, 820 + 98)  # vazios + inexistentes no CNES
    bairros = dict(consultar(banco_carregado, """
        SELECT e.cnes, b.nome FROM estabelecimento e JOIN bairro b USING (id_bairro) WHERE e.cnes IN ('3006522', '2237253')
    """))
    # o texto vence as coordenadas erradas do Moinhos; o nome antigo "CENTRO" da Santa Casa cai nas coordenadas
    assert bairros == {"3006522": "MOINHOS DE VENTO", "2237253": "CENTRO HISTÓRICO"}


def test_indicadores_bairro_batem_com_a_exploracao(banco_carregado):
    """Protege a view dos eixos sociais com os números reais do dados.md (etapa 10 e entorno)."""
    (bairros, populacao, alf_min, alf_max, renda_min, renda_max, favela_max, pav, bueiro, ilum, calcada), = consultar(
        banco_carregado, """
        SELECT count(*), sum(populacao), min(pct_alfabetizados_15_mais), max(pct_alfabetizados_15_mais),
               min(renda_mediana_responsavel), max(renda_mediana_responsavel), round(max(pct_favela), 1),
               max(pct_sem_pavimentacao), max(pct_sem_bueiro), max(pct_sem_iluminacao), max(pct_sem_calcada)
        FROM vw_indicadores_bairro
    """)
    assert (bairros, populacao) == (94, 1_332_845)
    assert [float(v) for v in (alf_min, alf_max, renda_min, renda_max, favela_max)] == [93.26, 99.83, 1212, 15000, 70.3]
    assert [float(v) for v in (pav, bueiro, ilum, calcada)] == [92.86, 96.39, 25.73, 89.14]
    # as contagens recompõem os percentuais da cidade: alfabetização, sem pavimentação e favelas
    (alf, sem_pav, favela), = consultar(banco_carregado, """
        SELECT round(100 * sum(alfabetizadas_15_mais) / sum(pessoas_15_mais), 2),
               round(100 * sum(moradores_sem_pavimentacao) / sum(moradores_entorno), 2),
               round(100 * sum(populacao_favela) / sum(populacao), 2)
        FROM vw_indicadores_bairro
    """)
    assert [float(v) for v in (alf, sem_pav, favela)] == [98.26, 10.93, 13.17]


def test_atraso_escolar_bate_com_a_conta_da_etapa_25(banco_carregado):
    """Protege a view do atraso com os números reais: 6.915 de 10.733 mães de 10–19 (tratamento.md)."""
    (total, sem_info, com_info, atraso, atraso_10_14, info_10_14, atraso_15_19, info_15_19), = consultar(
        banco_carregado, """
        SELECT sum(maes_10_19), sum(maes_10_19_sem_informacao), sum(maes_10_19_com_informacao), sum(maes_10_19_em_atraso),
               sum(maes_10_14_em_atraso), sum(maes_10_14_com_informacao), sum(maes_15_19_em_atraso), sum(maes_15_19_com_informacao)
        FROM vw_atraso_escolar_cidade
    """)
    assert (total, sem_info, com_info, atraso) == (10_760, 27, 10_733, 6_915)
    assert (round(100 * float(atraso_10_14 / info_10_14), 1), round(100 * float(atraso_15_19 / info_15_19), 1)) == (19.9, 66.0)
