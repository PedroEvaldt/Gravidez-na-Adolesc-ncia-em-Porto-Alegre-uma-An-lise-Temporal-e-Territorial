"""Carga do território (etapa 23): regiões do OP e bairros oficiais, com os mapas do ObservaPOA.

O código do IBGE de cada bairro vem dos agregados do Censo 2022, ligado pelo nome normalizado.
O "Não informado" (id_bairro = 0) já vem do sql/ddl.

    uv run python -m etl.territorio
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely
from shapely.geometry import MultiPolygon
from sqlalchemy import Engine, text

from etl.banco import conectar
from etl.normalizacao import normalizar_nome

BASE = Path(__file__).resolve().parents[1]
OBSERVAPOA = BASE / "data" / "raw" / "observapoa"
CENSO = BASE / "data" / "raw" / "ibge_censo2022"

# o geopandas lê o shapefile direto de dentro do zip, sem extrair
BAIRROS = OBSERVAPOA / "bairros_vigentes.zip!bairros_vigentes/bairros_vigentes.shp"
REGIOES = OBSERVAPOA / "rop.zip!rop/rop.shp"
BASICO = CENSO / "Agregados_por_bairros_basico_BR_20260520.zip"

SRID = 31982  # SIRGAS 2000 / UTM 22S (decisoes.md, 2026-10-19)
POA = "4314902"  # o CD_BAIRRO do IBGE começa pelo código do município


def limpar_nome(nome: str) -> str:
    """Nome para exibir: o oficial, só sem espaços repetidos ("VILA  ASSUNÇÃO")."""
    return " ".join(nome.split())


def unir_por_codigo(camada: gpd.GeoDataFrame, codigo: str) -> gpd.GeoDataFrame:
    """Une as partes de cada código num MultiPolygon, no SRID do banco (tratamento.md)."""
    if camada.groupby(codigo)["NOME"].nunique().max() > 1:
        raise ValueError(f"um mesmo {codigo} com nomes diferentes")
    unidas = camada.dissolve(codigo, aggfunc={"NOME": "first"}).reset_index().to_crs(epsg=SRID)
    unidas["geometry"] = unidas.geometry.apply(
        lambda g: MultiPolygon([g]) if g.geom_type == "Polygon" else g
    )
    if set(unidas.geom_type) != {"MultiPolygon"}:
        raise ValueError(f"geometrias inesperadas: {set(unidas.geom_type)}")
    unidas["NOME"] = unidas["NOME"].map(limpar_nome)
    return unidas


def regiao_majoritaria(bairros: gpd.GeoDataFrame, regioes: gpd.GeoDataFrame) -> pd.Series:
    """Região do OP com a maior parte da área de cada bairro (tratamento.md), por CODIGO."""
    cruzamento = gpd.overlay(
        bairros[["CODIGO", "geometry"]], regioes[["NUM", "geometry"]],
        how="intersection", keep_geom_type=True,
    )
    cruzamento["area"] = cruzamento.area
    maior = cruzamento.loc[cruzamento.groupby("CODIGO")["area"].idxmax()]
    return maior.set_index("CODIGO")["NUM"]


def codigos_ibge(nomes: pd.Series, censo: pd.DataFrame) -> pd.Series:
    """CD_BAIRRO de cada nome oficial, casado pelo nome normalizado; os dois lados têm que fechar."""
    por_chave = censo.set_index(censo["NM_BAIRRO"].map(normalizar_nome))["CD_BAIRRO"]
    if por_chave.index.duplicated().any():
        raise ValueError("dois bairros do IBGE com o mesmo nome normalizado")
    codigos = nomes.map(normalizar_nome).map(por_chave)
    if codigos.isna().any():
        raise ValueError(f"bairros sem código do IBGE: {list(nomes[codigos.isna()])}")
    if set(codigos) != set(por_chave):
        raise ValueError(f"bairros do IBGE sem bairro oficial: {sorted(set(por_chave) - set(codigos))}")
    return codigos


def preparar(
    bairros: gpd.GeoDataFrame, regioes: gpd.GeoDataFrame, censo: pd.DataFrame
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Monta as linhas de regiao_op e bairro a partir dos shapefiles e do Censo."""
    regioes = unir_por_codigo(regioes, "NUM")
    bairros = unir_por_codigo(bairros, "CODIGO")
    bairros["id_regiao_op"] = bairros["CODIGO"].map(regiao_majoritaria(bairros, regioes))
    if bairros["id_regiao_op"].isna().any():
        raise ValueError(f"bairros fora das regiões: {list(bairros.loc[bairros['id_regiao_op'].isna(), 'NOME'])}")
    bairros["codigo_ibge"] = codigos_ibge(bairros["NOME"], censo)
    regioes = regioes.rename(columns={"NUM": "id_regiao_op", "NOME": "nome"})
    bairros = bairros.rename(columns={"CODIGO": "id_bairro", "NOME": "nome"})
    return (
        regioes[["id_regiao_op", "nome", "geometry"]],
        bairros[["id_bairro", "codigo_ibge", "nome", "id_regiao_op", "geometry"]],
    )


def linhas(camada: gpd.GeoDataFrame) -> list[dict]:
    """Parâmetros do INSERT, com a geometria em WKB (binário, sem perder precisão)."""
    registros = pd.DataFrame(camada.drop(columns="geometry")).to_dict("records")
    for registro, geom in zip(registros, camada.geometry):
        registro["geom"] = shapely.to_wkb(geom)
    return registros


def gravar(engine: Engine, regioes: gpd.GeoDataFrame, bairros: gpd.GeoDataFrame) -> None:
    """Grava numa transação só. Quem já existe é atualizado, então rodar de novo dá o mesmo banco."""
    with engine.begin() as conexao:
        conexao.execute(text(f"""
            INSERT INTO regiao_op (id_regiao_op, nome, geom)
            VALUES (:id_regiao_op, :nome, ST_GeomFromWKB(:geom, {SRID}))
            ON CONFLICT (id_regiao_op) DO UPDATE SET nome = EXCLUDED.nome, geom = EXCLUDED.geom
        """), linhas(regioes))
        conexao.execute(text(f"""
            INSERT INTO bairro (id_bairro, codigo_ibge, nome, id_regiao_op, geom)
            VALUES (:id_bairro, :codigo_ibge, :nome, :id_regiao_op, ST_GeomFromWKB(:geom, {SRID}))
            ON CONFLICT (id_bairro) DO UPDATE SET
                codigo_ibge = EXCLUDED.codigo_ibge, nome = EXCLUDED.nome,
                id_regiao_op = EXCLUDED.id_regiao_op, geom = EXCLUDED.geom
        """), linhas(bairros))


def ler_censo() -> pd.DataFrame:
    """Código e nome dos bairros de Porto Alegre no Censo 2022 (tema básico)."""
    censo = pd.read_csv(BASICO, sep=";", encoding="latin-1", dtype=str, usecols=["CD_BAIRRO", "NM_BAIRRO"])
    return censo[censo["CD_BAIRRO"].str.startswith(POA)]


def carregar(engine: Engine) -> None:
    regioes, bairros = preparar(gpd.read_file(BAIRROS), gpd.read_file(REGIOES), ler_censo())
    gravar(engine, regioes, bairros)
    print(f"território: {len(regioes)} regiões e {len(bairros)} bairros gravados")


if __name__ == "__main__":
    carregar(conectar())
