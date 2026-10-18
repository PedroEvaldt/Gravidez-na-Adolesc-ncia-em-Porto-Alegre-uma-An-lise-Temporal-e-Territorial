from pathlib import Path

import geopandas as gpd
import pandas as pd

BASE = Path(__file__).resolve().parents[2]
RAW = BASE / "data" / "raw" / "observapoa"

# o geopandas lê o shapefile direto de dentro do zip, sem extrair
BAIRROS = RAW / "bairros_vigentes.zip!bairros_vigentes/bairros_vigentes.shp"
REGIOES = RAW / "rop.zip!rop/rop.shp"

# abaixo disso, a sobreposição é diferença de traçado entre os dois mapas
PCT_MINIMO = 0.01


def resumo(nome: str, camada: gpd.GeoDataFrame, chave: str) -> None:
    """Etapas 5 e 6: quantos polígonos e quantas unidades, colunas e sistema de coordenadas."""
    print(f"\n=== {nome} ===")
    print(f"polígonos: {len(camada)} | unidades ({chave} distintos): {camada[chave].nunique()}")
    print(f"sistema de coordenadas: EPSG:{camada.crs.to_epsg()} ({camada.crs.name})")
    print(f"geometrias: {camada.geom_type.value_counts().to_dict()} | inválidas: {(~camada.is_valid).sum()}")
    print(f"colunas: {list(camada.columns.drop('geometry'))}")
    partes = camada[chave].value_counts()
    print(f"unidades com mais de um polígono: {partes[partes > 1].to_dict()}")


def bairro_regiao(bairros: gpd.GeoDataFrame, regioes: gpd.GeoDataFrame) -> pd.DataFrame:
    """Etapa 7: % da área de cada bairro que cai em cada região do OP."""
    bairros = bairros.dissolve("CODIGO", aggfunc={"NOME": "first"}).reset_index()
    regioes = regioes.dissolve("NUM", aggfunc={"NOME": "first"}).reset_index()
    bairros["area_bairro"] = bairros.area
    cruzamento = gpd.overlay(
        bairros[["CODIGO", "NOME", "area_bairro", "geometry"]],
        regioes[["NUM", "NOME", "geometry"]].rename(columns={"NOME": "REGIAO"}),
        how="intersection",
        keep_geom_type=True,
    )
    cruzamento["pct"] = 100 * cruzamento.area / cruzamento["area_bairro"]
    return pd.DataFrame(cruzamento[cruzamento["pct"] > PCT_MINIMO].drop(columns="geometry"))


def main() -> None:
    pd.set_option("display.width", 200)
    pd.set_option("display.max_rows", 200)

    bairros = gpd.read_file(BAIRROS)
    regioes = gpd.read_file(REGIOES)
    resumo("Bairros oficiais", bairros, "CODIGO")
    resumo("Regiões do OP", regioes, "NUM")

    print("\n=== Etapa 7: bairro × região do OP ===")
    partes = bairro_regiao(bairros, regioes)
    n_regioes = partes.groupby("CODIGO")["NUM"].nunique()
    print(f"bairros por nº de regiões que tocam: {n_regioes.value_counts().sort_index().to_dict()}")

    majoritaria = partes.loc[partes.groupby("CODIGO")["pct"].idxmax()]
    print(f"menor % na região majoritária: {majoritaria['pct'].min():.2f}")
    print("\nbairros com mais de 1% da área fora da região majoritária:")
    print(majoritaria[majoritaria["pct"] < 99][["CODIGO", "NOME", "REGIAO", "pct"]].round(2))
    print("\nbairros por região (majoritária):")
    print(majoritaria.groupby(["NUM", "REGIAO"]).size().to_string())


if __name__ == "__main__":
    main()
