from decimal import Decimal

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box
from sqlalchemy import text

from etl.territorio import (
    BAIRROS, BASICO, REGIOES, carregar, codigos_ibge, gravar, limpar_nome, preparar,
    regiao_majoritaria, unir_por_codigo,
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


# ---------- gravação no banco ----------


def conteudo(banco):
    """Tudo o que a carga grava, para comparar duas rodadas."""
    with banco.connect() as conexao:
        return [
            conexao.execute(text(f"SELECT *, ST_AsBinary(geom) AS wkb FROM {tabela} ORDER BY 1")).all()
            for tabela in ("regiao_op", "bairro")
        ]


@pytest.mark.banco
def test_gravar_duas_vezes_da_o_mesmo_banco(banco_carga):
    """Protege a idempotência da carga: rodar de novo não duplica nem muda nada."""
    regioes = camada([(1, "OESTE", quadrado(0, 0, 10_000))])
    bairros = camada([(101, "ANCHIETA", quadrado(1000, 1000))])
    censo = pd.DataFrame({"CD_BAIRRO": ["4314902001"], "NM_BAIRRO": ["Anchieta"]})
    preparadas = preparar(bairros, regioes, censo)

    gravar(banco_carga, *preparadas)
    primeira = conteudo(banco_carga)
    gravar(banco_carga, *preparadas)

    assert conteudo(banco_carga) == primeira
    assert [len(linhas) for linhas in primeira] == [1, 2]  # o bairro e o "Não informado"


@pytest.mark.banco
@pytest.mark.skipif(not BASICO.exists(), reason="sem os dados brutos em data/raw")
def test_carga_real_do_territorio(banco_carga):
    """Protege a carga com os mapas reais: 17 regiões, 94 bairros e as contas da validação."""
    carregar(banco_carga)
    with banco_carga.connect() as conexao:
        resultado = conexao.execute(text("""
            SELECT (SELECT count(*) FROM regiao_op) AS regioes,
                   (SELECT count(*) FROM bairro WHERE id_bairro <> 0) AS bairros,
                   (SELECT round((sum(ST_Area(geom)) / 1e6)::numeric, 2) FROM bairro) AS km2,
                   (SELECT id_regiao_op FROM bairro WHERE nome = 'SARANDI') AS regiao_sarandi,
                   (SELECT count(*) FROM bairro b JOIN regiao_op r USING (id_regiao_op)
                     WHERE NOT ST_Intersects(b.geom, r.geom)) AS fora_da_regiao
        """)).one()
    assert resultado._asdict() == {
        "regioes": 17, "bairros": 94, "km2": Decimal("471.91"),  # validação, 2026-10-19
        "regiao_sarandi": 5,  # 97,8% na Norte (tratamento.md)
        "fora_da_regiao": 0,
    }
