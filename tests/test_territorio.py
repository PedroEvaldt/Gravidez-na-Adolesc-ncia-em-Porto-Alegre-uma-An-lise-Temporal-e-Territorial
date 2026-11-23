from decimal import Decimal

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box
from sqlalchemy import text

from etl.territorio import (
    BASICO, BASICO_MUNICIPIOS, carregar, codigos_ibge, gravar, gravar_municipios, limpar_nome, preparar,
    preparar_municipios, regiao_majoritaria, unir_por_codigo,
)

# perto de Porto Alegre no TM-POA (EPSG:10665), o sistema dos mapas do ObservaPOA
X, Y = 280_000, 1_660_000


def camada(linhas, crs="EPSG:10665"):
    """GeoDataFrame pequeno a partir de (código, nome, geometria)."""
    codigos, nomes, geometrias = zip(*linhas)
    return gpd.GeoDataFrame({"CODIGO": codigos, "NUM": codigos, "NOME": nomes}, geometry=list(geometrias), crs=crs)


def quadrado(x, y, lado=1000):
    return box(X + x, Y + y, X + x + lado, Y + y + lado)


def test_limpar_nome_tira_espacos_repetidos():
    """Protege o nome exibido: "VILA  ASSUNÇÃO" do shapefile vira "VILA ASSUNÇÃO"."""
    assert limpar_nome(" VILA  ASSUNÇÃO ") == "VILA ASSUNÇÃO"
    assert limpar_nome("CEL. APARICIO BORGES") == "CEL. APARICIO BORGES"


def test_unir_por_codigo_gera_multipolygon_em_31982():
    """Protege a conversão da carga: partes unidas, sempre MultiPolygon, no SRID do banco."""
    entrada = camada([
        (101, "ILHA", quadrado(0, 0)),
        (101, "ILHA", quadrado(5000, 0)),  # outra parte, separada
        (102, "CENTRO", quadrado(0, 5000)),  # uma parte só
    ])
    saida = unir_por_codigo(entrada, "CODIGO").set_index("CODIGO")
    assert saida.crs.to_epsg() == 31982
    assert set(saida.geom_type) == {"MultiPolygon"}
    assert [len(g.geoms) for g in saida.geometry] == [2, 1]
    # a UTM deforma a área em menos de 0,1% em Porto Alegre (decisoes.md, 2026-10-19)
    assert saida.area.loc[101] == pytest.approx(2e6, rel=1e-3)


def test_unir_por_codigo_recusa_nomes_diferentes_no_mesmo_codigo():
    """Protege contra unir dois bairros diferentes por um código repetido no shapefile."""
    entrada = camada([(101, "ILHA", quadrado(0, 0)), (101, "CENTRO", quadrado(5000, 0))])
    with pytest.raises(ValueError, match="nomes diferentes"):
        unir_por_codigo(entrada, "CODIGO")


def test_regiao_majoritaria_escolhe_a_maior_area():
    """Protege a regra do tratamento.md: o bairro vai para a região com a maior parte da área."""
    regioes = camada([(1, "OESTE", quadrado(0, 0, 10_000)), (2, "LESTE", quadrado(10_000, 0, 10_000))])
    bairros = camada([
        (101, "A", box(X + 3000, Y, X + 13_000, Y + 1000)),  # 70% na região 1
        (102, "B", box(X + 8000, Y, X + 18_000, Y + 1000)),  # 80% na região 2
    ])
    assert regiao_majoritaria(bairros, regioes).to_dict() == {101: 1, 102: 2}


def test_codigos_ibge_casa_pelo_nome_normalizado():
    """Protege a ligação com o Censo, que escreve os nomes de outro jeito (tratamento.md)."""
    nomes = pd.Series(["CEL. APARICIO BORGES", "MONTSERRAT"])
    censo = pd.DataFrame({
        "CD_BAIRRO": ["4314902050", "4314902013"],
        "NM_BAIRRO": ["MontSerrat", "Coronel Aparício Borges"],
    })
    assert list(codigos_ibge(nomes, censo)) == ["4314902013", "4314902050"]


@pytest.mark.parametrize(
    ("nomes", "mensagem"),
    [(["ANCHIETA", "CENTRO"], "sem código do IBGE"), (["ANCHIETA"], "sem bairro oficial")],
)
def test_codigos_ibge_falha_se_um_lado_sobra(nomes, mensagem):
    """Protege contra um bairro ficar sem Censo, ou um bairro do Censo ficar sem bairro oficial."""
    censo = pd.DataFrame({"CD_BAIRRO": ["4314902001", "4314902002"], "NM_BAIRRO": ["Anchieta", "Bom Fim"]})
    with pytest.raises(ValueError, match=mensagem):
        codigos_ibge(pd.Series(nomes), censo)


# ---------- municípios e regiões do IBGE ----------

# perto de Porto Alegre em SIRGAS 2000 geográfico (EPSG:4674), o sistema das malhas do IBGE
LON, LAT = -51.2, -30.0


def grau(x, y, lado=0.01):
    return box(LON + x, LAT + y, LON + x + lado, LAT + y + lado)


MALHA = gpd.GeoDataFrame(
    {"CD_MUN": ["4314902", "4304606", "4300002"], "NM_MUN": ["Porto Alegre", "Canoas", "Lagoa dos Patos"]},
    geometry=[grau(0, 0), grau(0, 0.02), grau(0.05, -0.1, 0.1)], crs="EPSG:4674",
)
MALHA_REGIOES = gpd.GeoDataFrame(
    {"CD_RGI": ["430001", "438888"], "NM_RGI": ["Porto Alegre", "Lagoa dos Patos"]},
    geometry=[grau(0, 0, 0.05), grau(0.05, -0.1, 0.1)], crs="EPSG:4674",
)
CENSO_MUNICIPIOS = pd.DataFrame({
    "CD_MUN": ["4314902", "4304606"], "NM_MUN": ["Porto Alegre", "Canoas"],
    "CD_RGI": ["430001", "430001"], "NM_RGI": ["Porto Alegre", "Porto Alegre"],
    "CD_CONCURB": ["4314902", "."], "NM_CONCURB": ["Porto Alegre/RS", "."],
})


def test_preparar_municipios_tira_as_lagoas_e_liga_as_regioes():
    """Protege a carga dos municípios: sem as lagoas da malha, com região, e o "." vira sem concentração."""
    regioes, concentracoes, municipios = preparar_municipios(MALHA, MALHA_REGIOES, CENSO_MUNICIPIOS)
    assert list(regioes["cod_regiao_imediata"]) == ["430001"]
    assert concentracoes.to_dict("records") == [{"cod_concentracao_urbana": "4314902", "nome": "Porto Alegre/RS"}]
    assert [
        (m.cod_municipio, m.nome, m.cod_regiao_imediata, None if pd.isna(m.cod_concentracao_urbana) else m.cod_concentracao_urbana)
        for m in municipios.itertuples()
    ] == [("4304606", "Canoas", "430001", None), ("4314902", "Porto Alegre", "430001", "4314902")]
    assert municipios.crs.to_epsg() == 31982 and set(municipios.geom_type) == {"MultiPolygon"}


def test_preparar_municipios_falha_se_a_malha_e_o_censo_nao_fecham():
    """Protege contra um município sem desenho, ou desenhado sem dados do Censo."""
    with pytest.raises(ValueError, match="municípios diferentes"):
        preparar_municipios(MALHA, MALHA_REGIOES, CENSO_MUNICIPIOS.iloc[:1])


# ---------- gravação no banco ----------

TABELAS = ("regiao_imediata", "concentracao_urbana", "municipio", "regiao_op", "bairro")


def conteudo(banco):
    """Tudo o que a carga grava, para comparar duas rodadas."""
    with banco.connect() as conexao:
        return [
            conexao.execute(text(
                f"SELECT * FROM {tabela} ORDER BY 1" if tabela == "concentracao_urbana"
                else f"SELECT *, ST_AsBinary(geom) AS wkb FROM {tabela} ORDER BY 1"
            )).all()
            for tabela in TABELAS
        ]


@pytest.mark.banco
def test_gravar_duas_vezes_da_o_mesmo_banco(banco_carga):
    """Protege a idempotência da carga: rodar de novo não duplica nem muda nada."""
    municipais = preparar_municipios(MALHA, MALHA_REGIOES, CENSO_MUNICIPIOS)
    regioes = camada([(1, "OESTE", quadrado(0, 0, 10_000))])
    bairros = camada([(101, "ANCHIETA", quadrado(1000, 1000))])
    censo = pd.DataFrame({"CD_BAIRRO": ["4314902001"], "NM_BAIRRO": ["Anchieta"]})
    preparadas = preparar(bairros, regioes, censo)

    gravar_municipios(banco_carga, *municipais)
    gravar(banco_carga, *preparadas)
    primeira = conteudo(banco_carga)
    gravar_municipios(banco_carga, *municipais)
    gravar(banco_carga, *preparadas)

    assert conteudo(banco_carga) == primeira
    assert [len(linhas) for linhas in primeira] == [1, 1, 2, 1, 1]


@pytest.mark.banco
@pytest.mark.skipif(not (BASICO.exists() and BASICO_MUNICIPIOS.exists()), reason="sem os dados brutos em data/raw")
def test_carga_real_do_territorio(banco_carga):
    """Protege a carga com os mapas reais: os números da validação (etapas 7, 23 e 40)."""
    carregar(banco_carga)
    with banco_carga.connect() as conexao:
        resultado = conexao.execute(text("""
            SELECT (SELECT count(*) FROM municipio) AS municipios,
                   (SELECT count(*) FROM regiao_imediata) AS regioes_imediatas,
                   (SELECT count(*) FROM concentracao_urbana) AS concentracoes,
                   (SELECT count(*) FROM municipio WHERE cod_concentracao_urbana = '4314902') AS grande_poa,
                   (SELECT count(*) FROM municipio m JOIN regiao_imediata r USING (cod_regiao_imediata)
                     WHERE NOT ST_Intersects(m.geom, r.geom)) AS municipio_fora_da_regiao,
                   (SELECT count(*) FROM regiao_op) AS regioes,
                   (SELECT count(*) FROM bairro) AS bairros,
                   (SELECT round((sum(ST_Area(geom)) / 1e6)::numeric, 2) FROM bairro) AS km2,
                   (SELECT id_regiao_op FROM bairro WHERE nome = 'SARANDI') AS regiao_sarandi,
                   (SELECT count(*) FROM bairro b JOIN regiao_op r USING (id_regiao_op)
                     WHERE NOT ST_Intersects(b.geom, r.geom)) AS fora_da_regiao
        """)).one()
    assert resultado._asdict() == {
        "municipios": 497, "regioes_imediatas": 43, "concentracoes": 14, "grande_poa": 29,  # etapa 40
        "municipio_fora_da_regiao": 0,
        "regioes": 17, "bairros": 94, "km2": Decimal("471.91"),  # validação, 2026-10-19
        "regiao_sarandi": 5,  # 97,8% na Norte (tratamento.md)
        "fora_da_regiao": 0,
    }
