"""Carga do CNES (etapa 37): os estabelecimentos de saúde citados pelos nascimentos.

Cada estabelecimento vem da base completa mais recente em que aparece. O bairro, só para os de
POA, segue a regra de decisoes.md (2026-10-20). Os códigos citados que não existem no CNES ficam
de fora, e a carga do SINASC os anula. Precisa do território já carregado, e tem que vir antes
do SINASC, por causa da FK do nascimento.

    uv run python -m etl.cnes
"""

import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
from sqlalchemy import Engine, text

from etl import sinasc
from etl.banco import conectar
from etl.normalizacao import normalizar_nome

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw" / "cnes"
# competências (aaaamm) das bases completas usadas, da mais recente para a mais antiga; a de
# 2026-09 tem 157 dos 160 estabelecimentos citados, e os outros 3 não existem (decisoes.md)
COMPETENCIAS = ["202609"]

COLUNAS = ["CO_CNES", "NO_FANTASIA", "NO_BAIRRO", "CO_CEP", "NU_LATITUDE", "NU_LONGITUDE"]
# ponto no centro de POA que o CNES usa quando falta a localização (26 estabelecimentos)
COORDENADA_PADRAO = ("-30.033", "-51.23")


def ler_base(zip_base: Path) -> pd.DataFrame:
    """A tabela tbEstabelecimento de uma base completa, lida direto do zip."""
    with zipfile.ZipFile(zip_base) as z:
        membro = next(n for n in z.namelist() if n.lower().startswith("tbestabelecimento"))
        with z.open(membro) as arquivo:
            tabela = pd.read_csv(arquivo, sep=";", encoding="latin-1", dtype=str, usecols=COLUNAS, keep_default_na=False)
    return tabela.apply(lambda coluna: coluna.str.strip())


def mais_recente(bases: list[pd.DataFrame]) -> pd.DataFrame:
    """Junta as bases, da mais recente para a mais antiga: cada CNES fica com a primeira em que aparece."""
    return pd.concat(bases, ignore_index=True).drop_duplicates("CO_CNES", keep="first")


def em_poa(cep: pd.Series) -> pd.Series:
    """O CEP de Porto Alegre vai de 90000-000 a 91999-999."""
    return cep.str.fullmatch(r"9[01][0-9]{6}")


def bairro_pelo_texto(nomes: pd.Series, bairros: gpd.GeoDataFrame) -> pd.Series:
    """id_bairro do bairro oficial com o mesmo nome normalizado; NULL se não houver."""
    por_chave = dict(zip(bairros["nome"].map(normalizar_nome), bairros["id_bairro"]))
    return nomes.map(normalizar_nome).map(por_chave).astype("Int64")


def bairro_pelas_coordenadas(estab: pd.DataFrame, bairros: gpd.GeoDataFrame) -> pd.Series:
    """id_bairro onde cai o ponto (SIRGAS 2000 geográfico); NULL sem ponto ou com a coordenada padrão."""
    validas = (estab["NU_LATITUDE"] != "") & (estab["NU_LONGITUDE"] != "")
    validas &= ~((estab["NU_LATITUDE"] == COORDENADA_PADRAO[0]) & (estab["NU_LONGITUDE"] == COORDENADA_PADRAO[1]))
    com_ponto = estab[validas]
    longitude, latitude = (com_ponto[c].str.replace(",", ".").astype(float) for c in ("NU_LONGITUDE", "NU_LATITUDE"))
    pontos = gpd.GeoDataFrame(
        geometry=gpd.points_from_xy(longitude, latitude), index=com_ponto.index, crs="EPSG:4674"
    ).to_crs(bairros.crs)
    poligonos = bairros[["id_bairro", bairros.geometry.name]]
    dentro = gpd.sjoin(pontos, poligonos, how="left", predicate="within")["id_bairro"]
    return dentro.reindex(estab.index).astype("Int64")


def preparar(estab: pd.DataFrame, citados: set[str], bairros: gpd.GeoDataFrame) -> pd.DataFrame:
    """Linhas de estabelecimento para os CNES citados que existem na base."""
    escolhidos = estab[estab["CO_CNES"].isin(citados)].sort_values("CO_CNES").reset_index(drop=True)
    texto = bairro_pelo_texto(escolhidos["NO_BAIRRO"], bairros)
    bairro = texto.fillna(bairro_pelas_coordenadas(escolhidos, bairros))
    return pd.DataFrame({
        "cnes": escolhidos["CO_CNES"],
        "nome": escolhidos["NO_FANTASIA"],
        "id_bairro": bairro.where(em_poa(escolhidos["CO_CEP"])),
    })


def gravar(engine: Engine, estabelecimentos: pd.DataFrame) -> None:
    """Grava numa transação só. Quem já existe é atualizado, então rodar de novo dá o mesmo banco."""
    linhas = estabelecimentos.astype(object).where(estabelecimentos.notna(), None).to_dict("records")
    with engine.begin() as conexao:
        conexao.execute(text("""
            INSERT INTO estabelecimento (cnes, nome, id_bairro) VALUES (:cnes, :nome, :id_bairro)
            ON CONFLICT (cnes) DO UPDATE SET nome = EXCLUDED.nome, id_bairro = EXCLUDED.id_bairro
        """), linhas)


def carregar(engine: Engine, citados: set[str] | None = None) -> None:
    """Carrega os citados; sem a lista, lê o SINASC para descobrir quais são (cerca de 40 s)."""
    if citados is None:
        citados = set(sinasc.ler_poa()["cnes_estabelecimento"].dropna())
    bases = [ler_base(RAW / f"BASE_DE_DADOS_CNES_{c}.ZIP") for c in COMPETENCIAS]
    bairros = gpd.read_postgis("SELECT id_bairro, nome, geom FROM bairro WHERE id_bairro <> 0", engine)
    estabelecimentos = preparar(mais_recente(bases), citados, bairros)
    gravar(engine, estabelecimentos)
    inexistentes = sorted(citados - set(estabelecimentos["cnes"]))
    print(f"CNES: {len(estabelecimentos)} estabelecimentos gravados, "
          f"{estabelecimentos['id_bairro'].notna().sum()} com bairro em POA; "
          f"citados que não existem no CNES: {inexistentes}")


if __name__ == "__main__":
    carregar(conectar())
