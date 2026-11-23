"""Etapa 37: os estabelecimentos citados pelos nascimentos (CODESTAB) estão na base do CNES?

Precisa do banco carregado (etl.reconstruir), de onde vêm os códigos citados e os bairros.
Desde a opção F (2026-11-23), o banco tem o RS inteiro; o script olha só os nascimentos de POA,
como na etapa 37. Os números do RS inteiro estão em dados.md (etapa 43).

    uv run python -m etl.validacao.explorar_cnes
"""

import sys
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
from sqlalchemy import text

from etl.banco import conectar
from etl.normalizacao import normalizar_nome

BASE = Path(__file__).resolve().parents[2]
RAW = BASE / "data" / "raw" / "cnes"

COLUNAS = [
    "CO_CNES", "NO_FANTASIA", "NO_RAZAO_SOCIAL", "NO_BAIRRO", "CO_CEP", "CO_MUNICIPIO_GESTOR",
    "NU_LATITUDE", "NU_LONGITUDE", "CO_MOTIVO_DESAB", "TP_UNIDADE",
]


def ler_estabelecimentos(zip_base: Path) -> pd.DataFrame:
    """A tabela tbEstabelecimento de uma base completa, lida direto do zip."""
    with zipfile.ZipFile(zip_base) as z:
        membro = next(n for n in z.namelist() if n.lower().startswith("tbestabelecimento"))
        with z.open(membro) as arquivo:
            cabecalho = pd.read_csv(arquivo, sep=";", encoding="latin-1", nrows=0).columns
        print(f"{zip_base.name}/{membro}: colunas {list(cabecalho)}")
        with z.open(membro) as arquivo:
            usar = [c for c in COLUNAS if c in cabecalho]
            return pd.read_csv(arquivo, sep=";", encoding="latin-1", dtype=str, usecols=usar, keep_default_na=False)


def main(zip_base: Path) -> None:
    pd.set_option("display.width", 220)
    engine = conectar()
    with engine.connect() as conexao:
        citados = pd.read_sql(text("""
            SELECT cnes_estabelecimento AS cnes, count(*) AS nascimentos, min(ano) AS de, max(ano) AS ate
            FROM nascimento WHERE cnes_estabelecimento IS NOT NULL AND cod_municipio = '4314902' GROUP BY 1
        """), conexao)
    bairros = gpd.read_postgis("SELECT id_bairro, nome, geom FROM bairro", engine)

    estab = ler_estabelecimentos(zip_base)
    print(f"estabelecimentos na base: {len(estab)} | CO_CNES repetidos: {estab['CO_CNES'].duplicated().sum()}")
    juntos = citados.merge(estab, left_on="cnes", right_on="CO_CNES", how="left", indicator=True)
    faltam = juntos[juntos["_merge"] == "left_only"]
    print(f"\ncitados: {len(citados)} ({citados['nascimentos'].sum()} nascimentos) | "
          f"fora da base: {len(faltam)} ({faltam['nascimentos'].sum()} nascimentos)")
    if len(faltam):
        print(faltam[["cnes", "nascimentos", "de", "ate"]].sort_values("nascimentos", ascending=False).to_string(index=False))

    achados = juntos[juntos["_merge"] == "both"].copy()
    print(f"\nnome fantasia vazio: {(achados['NO_FANTASIA'] == '').sum()} | maior nome: "
          f"{achados['NO_FANTASIA'].str.len().max()} (fantasia), {achados['NO_RAZAO_SOCIAL'].str.len().max()} (razão)")
    print(f"desabilitados (CO_MOTIVO_DESAB preenchido): {(achados['CO_MOTIVO_DESAB'] != '').sum()}")
    print(f"município gestor: {achados['CO_MUNICIPIO_GESTOR'].value_counts().head(8).to_dict()}")

    com_coord = achados[(achados["NU_LATITUDE"] != "") & (achados["NU_LONGITUDE"] != "")].copy()
    print(f"com coordenadas: {len(com_coord)} de {len(achados)}")
    pontos = gpd.GeoDataFrame(
        com_coord,
        geometry=gpd.points_from_xy(
            com_coord["NU_LONGITUDE"].str.replace(",", ".").astype(float),
            com_coord["NU_LATITUDE"].str.replace(",", ".").astype(float),
        ),
        crs="EPSG:4674",  # SIRGAS 2000 geográfico, o do CNES
    ).to_crs(bairros.crs)
    no_bairro = gpd.sjoin(pontos, bairros, how="left", predicate="within")
    em_poa = no_bairro[no_bairro["id_bairro"].notna()]
    print(f"\npelas coordenadas: {len(em_poa)} em algum bairro de POA "
          f"({em_poa['nascimentos'].sum()} nascimentos), {no_bairro['id_bairro'].isna().sum()} fora")
    em_poa = em_poa.assign(bate=em_poa["NO_BAIRRO"].map(normalizar_nome) == em_poa["nome"].map(normalizar_nome))
    print(f"bairro escrito no CNES igual ao das coordenadas: {em_poa['bate'].sum()} de {len(em_poa)}")
    print(em_poa.loc[~em_poa["bate"], ["cnes", "NO_FANTASIA", "NO_BAIRRO", "nome", "nascimentos"]]
          .sort_values("nascimentos", ascending=False).to_string(index=False))
    gestor_poa_fora = no_bairro[no_bairro["id_bairro"].isna() & (no_bairro["CO_MUNICIPIO_GESTOR"] == "431490")]
    print(f"\ngestor POA mas fora dos bairros pelas coordenadas: {len(gestor_poa_fora)}")
    print(gestor_poa_fora[["cnes", "NO_FANTASIA", "NO_BAIRRO", "NU_LATITUDE", "NU_LONGITUDE", "nascimentos"]].to_string(index=False))
    print("\nos que mais recebem nascimentos:")
    print(no_bairro.sort_values("nascimentos", ascending=False)
          [["cnes", "NO_FANTASIA", "nome", "nascimentos", "de", "ate"]].head(15).to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else max(RAW.glob("BASE_DE_DADOS_CNES_*.ZIP")))
