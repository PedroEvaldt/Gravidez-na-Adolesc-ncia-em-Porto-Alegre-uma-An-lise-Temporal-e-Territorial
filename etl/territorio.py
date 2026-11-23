"""Carga do território: municípios do RS e regiões do IBGE, e regiões do OP e bairros de POA.

Desde a opção F (decisoes.md, 2026-11-23), o município é o nível de integração entre as fontes.
Os municípios vêm da malha municipal do IBGE, e a região imediata e a concentração urbana de
cada um vêm do tema básico do Censo por município. Os bairros e as regiões do OP (etapa 23)
ficam como contexto de POA: mapas do ObservaPOA, com o código do IBGE ligado pelo nome normalizado.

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
BASICO_MUNICIPIOS = CENSO / "Agregados_por_municipios_basico_BR_20260520.zip"
MUNICIPIOS = CENSO / "RS_Municipios_2022.zip!RS_Municipios_2022.shp"
REGIOES_IMEDIATAS = CENSO / "RS_RG_Imediatas_2022.zip!RS_RG_Imediatas_2022.shp"

SRID = 31982  # SIRGAS 2000 / UTM 22S (decisoes.md, 2026-10-19)
POA = "4314902"  # o CD_BAIRRO do IBGE começa pelo código do município
RS = "43"
# a malha traz as lagoas como se fossem municípios e regiões (dados.md, etapa 40)
LAGOAS = {"4300001", "4300002"}
SEM_CONCENTRACAO = "."  # CD_CONCURB do município que não está em nenhuma concentração urbana


def limpar_nome(nome: str) -> str:
    """Nome para exibir: o oficial, só sem espaços repetidos ("VILA  ASSUNÇÃO")."""
    return " ".join(nome.split())


def multipoligono(camada: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Converte para o SRID do banco, sempre como MultiPolygon, que é o tipo das colunas geom."""
    camada = camada.to_crs(epsg=SRID)
    camada["geometry"] = camada.geometry.apply(lambda g: MultiPolygon([g]) if g.geom_type == "Polygon" else g)
    if set(camada.geom_type) != {"MultiPolygon"}:
        raise ValueError(f"geometrias inesperadas: {set(camada.geom_type)}")
    return camada


def unir_por_codigo(camada: gpd.GeoDataFrame, codigo: str) -> gpd.GeoDataFrame:
    """Une as partes de cada código num MultiPolygon, no SRID do banco (tratamento.md)."""
    if camada.groupby(codigo)["NOME"].nunique().max() > 1:
        raise ValueError(f"um mesmo {codigo} com nomes diferentes")
    unidas = multipoligono(camada.dissolve(codigo, aggfunc={"NOME": "first"}).reset_index())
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


def preparar_municipios(
    malha: gpd.GeoDataFrame, malha_regioes: gpd.GeoDataFrame, censo: pd.DataFrame
) -> tuple[gpd.GeoDataFrame, pd.DataFrame, gpd.GeoDataFrame]:
    """Monta as linhas de regiao_imediata, concentracao_urbana e municipio.

    O desenho vem das malhas do IBGE, sem as lagoas. A região imediata e a concentração urbana de
    cada município vêm do tema básico do Censo, e os dois lados têm que ter os mesmos códigos.
    """
    malha = malha[~malha["CD_MUN"].isin(LAGOAS)]
    if set(malha["CD_MUN"]) != set(censo["CD_MUN"]):
        raise ValueError(
            f"municípios diferentes na malha e no Censo: {sorted(set(malha['CD_MUN']) ^ set(censo['CD_MUN']))[:5]}"
        )
    regioes = censo.drop_duplicates("CD_RGI")[["CD_RGI", "NM_RGI"]]
    if regioes["NM_RGI"].duplicated().any() or censo.groupby("CD_RGI")["NM_RGI"].nunique().max() > 1:
        raise ValueError("região imediata com dois nomes, ou nome repetido")
    malha_regioes = malha_regioes[malha_regioes["CD_RGI"].isin(regioes["CD_RGI"])]
    if set(malha_regioes["CD_RGI"]) != set(regioes["CD_RGI"]):
        raise ValueError(f"regiões imediatas sem desenho: {sorted(set(regioes['CD_RGI']) - set(malha_regioes['CD_RGI']))}")

    regioes_imediatas = multipoligono(
        malha_regioes[["CD_RGI", "geometry"]].merge(regioes, on="CD_RGI").sort_values("CD_RGI")
    ).rename(columns={"CD_RGI": "cod_regiao_imediata", "NM_RGI": "nome"})
    concentracoes = (
        censo[censo["CD_CONCURB"] != SEM_CONCENTRACAO]
        .drop_duplicates("CD_CONCURB")[["CD_CONCURB", "NM_CONCURB"]]
        .sort_values("CD_CONCURB")
        .rename(columns={"CD_CONCURB": "cod_concentracao_urbana", "NM_CONCURB": "nome"})
        .reset_index(drop=True)
    )
    municipios = multipoligono(
        malha[["CD_MUN", "geometry"]].merge(censo, on="CD_MUN").sort_values("CD_MUN")
    )
    municipios["CD_CONCURB"] = municipios["CD_CONCURB"].where(municipios["CD_CONCURB"] != SEM_CONCENTRACAO)
    municipios = municipios.rename(columns={
        "CD_MUN": "cod_municipio", "NM_MUN": "nome", "CD_RGI": "cod_regiao_imediata",
        "CD_CONCURB": "cod_concentracao_urbana",
    })
    return (
        regioes_imediatas[["cod_regiao_imediata", "nome", "geometry"]],
        concentracoes,
        municipios[["cod_municipio", "nome", "cod_regiao_imediata", "cod_concentracao_urbana", "geometry"]],
    )


def linhas(camada: gpd.GeoDataFrame) -> list[dict]:
    """Parâmetros do INSERT, com a geometria em WKB (binário, sem perder precisão)."""
    tabela = pd.DataFrame(camada.drop(columns="geometry")).astype(object)
    registros = tabela.where(tabela.notna(), None).to_dict("records")
    for registro, geom in zip(registros, camada.geometry):
        registro["geom"] = shapely.to_wkb(geom)
    return registros


def gravar_municipios(
    engine: Engine, regioes: gpd.GeoDataFrame, concentracoes: pd.DataFrame, municipios: gpd.GeoDataFrame
) -> None:
    """Grava numa transação só. Quem já existe é atualizado, então rodar de novo dá o mesmo banco."""
    with engine.begin() as conexao:
        conexao.execute(text(f"""
            INSERT INTO regiao_imediata (cod_regiao_imediata, nome, geom)
            VALUES (:cod_regiao_imediata, :nome, ST_GeomFromWKB(:geom, {SRID}))
            ON CONFLICT (cod_regiao_imediata) DO UPDATE SET nome = EXCLUDED.nome, geom = EXCLUDED.geom
        """), linhas(regioes))
        conexao.execute(text("""
            INSERT INTO concentracao_urbana (cod_concentracao_urbana, nome) VALUES (:cod_concentracao_urbana, :nome)
            ON CONFLICT (cod_concentracao_urbana) DO UPDATE SET nome = EXCLUDED.nome
        """), concentracoes.to_dict("records"))
        conexao.execute(text(f"""
            INSERT INTO municipio (cod_municipio, nome, cod_regiao_imediata, cod_concentracao_urbana, geom)
            VALUES (:cod_municipio, :nome, :cod_regiao_imediata, :cod_concentracao_urbana, ST_GeomFromWKB(:geom, {SRID}))
            ON CONFLICT (cod_municipio) DO UPDATE SET
                nome = EXCLUDED.nome, cod_regiao_imediata = EXCLUDED.cod_regiao_imediata,
                cod_concentracao_urbana = EXCLUDED.cod_concentracao_urbana, geom = EXCLUDED.geom
        """), linhas(municipios))


def gravar(engine: Engine, regioes: gpd.GeoDataFrame, bairros: gpd.GeoDataFrame) -> None:
    """Grava numa transação só. Quem já existe é atualizado, então rodar de novo dá o mesmo banco.

    O município do bairro (Porto Alegre) é coluna gerada e precisa já estar gravado.
    """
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


def ler_censo_municipios() -> pd.DataFrame:
    """Código, nome, região imediata e concentração urbana dos municípios do RS (tema básico)."""
    colunas = ["CD_MUN", "NM_MUN", "CD_RGI", "NM_RGI", "CD_CONCURB", "NM_CONCURB"]
    censo = pd.read_csv(BASICO_MUNICIPIOS, sep=";", encoding="latin-1", dtype=str, usecols=colunas, keep_default_na=False)
    return censo[censo["CD_MUN"].str.startswith(RS)].apply(lambda coluna: coluna.str.strip()).reset_index(drop=True)


def carregar(engine: Engine) -> None:
    regioes_imediatas, concentracoes, municipios = preparar_municipios(
        gpd.read_file(MUNICIPIOS), gpd.read_file(REGIOES_IMEDIATAS), ler_censo_municipios()
    )
    gravar_municipios(engine, regioes_imediatas, concentracoes, municipios)
    regioes, bairros = preparar(gpd.read_file(BAIRROS), gpd.read_file(REGIOES), ler_censo())
    gravar(engine, regioes, bairros)
    print(f"território: {len(municipios)} municípios em {len(regioes_imediatas)} regiões imediatas e "
          f"{len(concentracoes)} concentrações urbanas; {len(regioes)} regiões do OP e {len(bairros)} bairros de POA")


if __name__ == "__main__":
    carregar(conectar())
