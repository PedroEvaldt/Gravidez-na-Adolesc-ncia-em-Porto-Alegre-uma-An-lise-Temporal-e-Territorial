"""Checagens de qualidade, no banco do compose já carregado (etl.reconstruir).

Comparam o banco com referências externas e com os arquivos brutos (etapa 30), e travam os
números de Porto Alegre, que não podem mudar com a opção F (etapa 44). Os testes que leem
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

# nascimentos de mães residentes no RS em cada arquivo do SINASC (dados.md)
TOTAL_RS_POR_ANO = {
    2017: 141_568, 2018: 140_047, 2019: 134_596, 2020: 130_742,
    2021: 124_446, 2022: 120_942, 2023: 120_974, 2024: 111_988,
}

# nascimentos de mães residentes em POA em cada arquivo do SINASC (dados.md, etapa 0)
TOTAL_POR_ANO = {
    2017: 18_490, 2018: 17_579, 2019: 16_520, 2020: 15_687,
    2021: 14_153, 2022: 13_679, 2023: 13_663, 2024: 12_850,
}


def consultar(banco, sql):
    with banco.connect() as conexao:
        return conexao.execute(text(sql)).all()


def test_total_por_ano_igual_ao_dos_arquivos(banco_carregado):
    """Protege a carga do SINASC: nenhum nascimento perdido ou duplicado, no RS e em POA."""
    assert dict(consultar(banco_carregado, "SELECT ano, count(*) FROM nascimento GROUP BY ano")) == TOTAL_RS_POR_ANO
    assert dict(consultar(banco_carregado, """
        SELECT ano, count(*) FROM nascimento WHERE cod_municipio = '4314902' GROUP BY ano
    """)) == TOTAL_POR_ANO


def test_todo_municipio_tem_nascimento_e_censo(banco_carregado):
    """Protege a ligação pelos 6 dígitos: os 497 municípios têm nascimentos e um valor para cada variável."""
    (com_nascimento, municipios, valores, variaveis), = consultar(banco_carregado, """
        SELECT (SELECT count(DISTINCT cod_municipio) FROM nascimento), (SELECT count(*) FROM municipio),
               (SELECT count(*) FROM censo_municipio), (SELECT count(*) FROM variavel_censo)
    """)
    assert (com_nascimento, municipios, valores) == (497, 497, 497 * variaveis)


def test_referencias_da_sms(banco_carregado):
    """Protege contra um desvio do que a SMS publica (CLAUDE.md, "Checagens de referência")."""
    (total_2021,), = consultar(banco_carregado, "SELECT count(*) FROM nascimento WHERE ano = 2021 AND cod_municipio = '4314902'")
    assert abs(total_2021 - 14_149) / 14_149 < 0.001  # o arquivo tem 4 a mais que a SMS (dados.md)
    (total_2023, pct_10_19), = consultar(banco_carregado, """
        SELECT count(*), round(100.0 * count(*) FILTER (WHERE idade_mae BETWEEN 10 AND 19) / count(*), 2)
        FROM nascimento WHERE ano = 2023 AND cod_municipio = '4314902'
    """)
    assert (total_2023, float(pct_10_19)) == (13_663, 6.41)


# (tabela, coluna) → (tabela referenciada, coluna referenciada); as 14 FKs do modelo lógico
FKS = [
    ("municipio", "cod_regiao_imediata", "regiao_imediata", "cod_regiao_imediata"),
    ("municipio", "cod_concentracao_urbana", "concentracao_urbana", "cod_concentracao_urbana"),
    ("bairro", "cod_municipio", "municipio", "cod_municipio"),
    ("bairro", "id_regiao_op", "regiao_op", "id_regiao_op"),
    ("nascimento", "cod_municipio", "municipio", "cod_municipio"),
    ("nascimento", "cod_escolaridade", "escolaridade_mae", "cod_escolaridade"),
    ("nascimento", "cod_raca_cor", "raca_cor", "cod_raca_cor"),
    ("nascimento", "cod_tipo_parto", "tipo_parto", "cod_tipo_parto"),
    ("nascimento", "cnes_estabelecimento", "estabelecimento", "cnes"),
    ("censo_municipio", "cod_municipio", "municipio", "cod_municipio"),
    ("censo_municipio", "cod_variavel", "variavel_censo", "cod_variavel"),
    ("censo_bairro", "id_bairro", "bairro", "id_bairro"),
    ("censo_bairro", "cod_variavel", "variavel_censo", "cod_variavel"),
    ("estabelecimento", "cod_municipio", "municipio", "cod_municipio"),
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
def test_soma_dos_setores_igual_a_populacao_do_bairro_e_do_municipio(banco_carregado):
    """Protege a soma das favelas: os setores somam a população publicada por bairro e por município."""
    setores = ler_setores()
    por_municipio = setores["v0001"].astype(int).groupby(setores["CD_MUN"]).sum().to_dict()
    assert por_municipio == {
        codigo: int(valor) for codigo, valor in consultar(banco_carregado, """
            SELECT cod_municipio, valor FROM censo_municipio WHERE cod_variavel = 'V0001'
        """)
    }
    setores = setores[setores["CD_MUN"] == "4314902"]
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
    """Protege a carga do CNES com os números reais (decisoes.md, 2026-10-20 e 2026-11-23)."""
    (total, no_rs, sem_estabelecimento, sem_poa), = consultar(banco_carregado, """
        SELECT (SELECT count(*) FROM estabelecimento), (SELECT count(cod_municipio) FROM estabelecimento),
               (SELECT count(*) FROM nascimento WHERE cnes_estabelecimento IS NULL),
               (SELECT count(*) FROM nascimento WHERE cnes_estabelecimento IS NULL AND cod_municipio = '4314902')
    """)
    assert (total, no_rs) == (711, 460)  # 251 em outros estados
    assert sem_estabelecimento == 4_195 + 10_567  # vazios + inexistentes no CNES
    assert sem_poa == 820 + 98  # em POA, os mesmos de antes da opção F
    municipios = dict(consultar(banco_carregado, """
        SELECT cnes, cod_municipio FROM estabelecimento WHERE cnes IN ('3006522', '2237253')
    """))
    assert municipios == {"3006522": "4314902", "2237253": "4314902"}  # Moinhos de Vento e Santa Casa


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


# ---------- opção F (etapa 44): municípios do RS ----------


def test_porto_alegre_por_municipio_igual_a_soma_dos_bairros(banco_carregado):
    """Protege a troca de fonte do Censo: POA por município bate com a soma dos 94 bairros (validacao.md)."""
    municipio = consultar(banco_carregado, """
        SELECT populacao, mulheres_15_19, populacao_favela, pct_alfabetizados_15_mais, pct_sem_pavimentacao
        FROM vw_indicadores_municipio WHERE cod_municipio = '4314902'
    """)[0]
    bairros = consultar(banco_carregado, """
        SELECT sum(populacao), sum(mulheres_15_19), sum(populacao_favela),
               round(100 * sum(alfabetizadas_15_mais) / sum(pessoas_15_mais), 2),
               round(100 * sum(moradores_sem_pavimentacao) / sum(moradores_entorno), 2)
        FROM vw_indicadores_bairro
    """)[0]
    assert [float(v) for v in municipio] == [float(v) for v in bairros] == [1_332_845, 37_105, 175_519, 98.26, 10.93]


def test_serie_por_grupo_bate_com_a_validacao(banco_carregado):
    """Protege a comparação de POA com a concentração urbana e o resto do RS (validacao.md, etapa 40)."""
    linhas = consultar(banco_carregado, "SELECT ano, ordem_grupo, nascidos_vivos, proporcao_10_19 FROM vw_proporcao_grupo")
    proporcao = {(ano, grupo): float(p) for ano, grupo, _, p in linhas}
    assert [proporcao[(ano, g)] for ano in (2017, 2024) for g in (1, 2, 3)] == [11.83, 13.0, 12.97, 5.96, 7.58, 8.17]
    total = {}
    for ano, _, nascidos, _ in linhas:
        total[ano] = total.get(ano, 0) + nascidos
    assert total == TOTAL_RS_POR_ANO  # os três grupos somam o RS


def test_municipios_no_trienio_batem_com_a_validacao(banco_carregado):
    """Protege a view por município: 166 analisáveis, a faixa da proporção e POA (validacao.md, etapa 40)."""
    (analisaveis, minimo, maximo), = consultar(banco_carregado, """
        SELECT count(*), min(proporcao_10_19), max(proporcao_10_19) FROM vw_municipio_trienio WHERE analisavel
    """)
    assert (analisaveis, float(minimo), float(maximo)) == (166, 4.07, 23.48)
    (proporcao, taxa), = consultar(banco_carregado, """
        SELECT proporcao_10_19, taxa_por_mil FROM vw_municipio_trienio WHERE cod_municipio = '4314902'
    """)
    assert (float(proporcao), float(taxa)) == (7.09, 25.59)  # a taxa é a mesma da vw_taxa_fecundidade_cidade


def test_correlacao_bate_com_a_validacao(banco_carregado):
    """Protege a correlação calculada no banco contra a calculada em Python na etapa 40."""
    correlacoes = {
        eixo: (float(pearson), float(spearman))
        for eixo, pearson, spearman in consultar(banco_carregado, """
            SELECT eixo, pearson_proporcao, spearman_proporcao FROM vw_correlacao_municipio
        """)
    }
    assert correlacoes["Renda mediana do responsável"] == (-0.66, -0.68)
    assert correlacoes["Renda média do responsável"] == (-0.57, -0.58)
    assert correlacoes["Alfabetizados de 15 anos ou mais (%)"] == (-0.67, -0.71)
    assert correlacoes["Moradores em face sem pavimentação (%)"] == (0.40, 0.47)


def test_perfil_cobre_os_nascimentos_de_poa(banco_carregado):
    """Protege o perfil: em cada dimensão, os percentuais somam 100 e ninguém é contado duas vezes."""
    linhas = consultar(banco_carregado, """
        SELECT ordem_grupo, ordem_dimensao, sum(nascidos), round(sum(pct), 0) FROM vw_perfil_maes_poa
        GROUP BY ordem_grupo, ordem_dimensao
    """)
    assert {float(total) for *_, total in linhas} == {100.0}
    (adolescentes,), = consultar(banco_carregado, """
        SELECT count(*) FROM nascimento WHERE cod_municipio = '4314902' AND idade_mae BETWEEN 10 AND 19
    """)
    assert max(n for g, _, n, _ in linhas if g == 1) <= adolescentes == 10_760

