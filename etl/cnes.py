"""Carga do CNES: os estabelecimentos de saúde citados pelos nascimentos.

Cada estabelecimento vem da base completa mais recente em que aparece. O município é o do
gestor (CO_MUNICIPIO_GESTOR, 6 dígitos), ligado à tabela municipio, e fica NULL fora do RS
(decisoes.md, 2026-11-23). Os códigos citados que não existem no CNES ficam de fora, e a carga
do SINASC os anula. Precisa do território já carregado, e tem que vir antes do SINASC, por causa
da FK do nascimento.

    uv run python -m etl.cnes
"""

import zipfile
from pathlib import Path

import pandas as pd
from sqlalchemy import Engine, text

from etl import sinasc
from etl.banco import conectar

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw" / "cnes"
# competências (aaaamm) das bases completas usadas, da mais recente para a mais antiga
COMPETENCIAS = ["202609"]

COLUNAS = ["CO_CNES", "NO_FANTASIA", "CO_MUNICIPIO_GESTOR"]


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


def preparar(estab: pd.DataFrame, citados: set[str], municipios: dict[str, str]) -> pd.DataFrame:
    """Linhas de estabelecimento para os CNES citados que existem na base.

    municipios é o mapa dos 6 primeiros dígitos para o código do IBGE (só o RS); o gestor de
    outro estado fica sem município.
    """
    escolhidos = estab[estab["CO_CNES"].isin(citados)].sort_values("CO_CNES").reset_index(drop=True)
    return pd.DataFrame({
        "cnes": escolhidos["CO_CNES"],
        "nome": escolhidos["NO_FANTASIA"],
        "cod_municipio": escolhidos["CO_MUNICIPIO_GESTOR"].map(municipios),
    })


def gravar(engine: Engine, estabelecimentos: pd.DataFrame) -> None:
    """Grava numa transação só. Quem já existe é atualizado, então rodar de novo dá o mesmo banco."""
    linhas = estabelecimentos.astype(object).where(estabelecimentos.notna(), None).to_dict("records")
    with engine.begin() as conexao:
        conexao.execute(text("""
            INSERT INTO estabelecimento (cnes, nome, cod_municipio) VALUES (:cnes, :nome, :cod_municipio)
            ON CONFLICT (cnes) DO UPDATE SET nome = EXCLUDED.nome, cod_municipio = EXCLUDED.cod_municipio
        """), linhas)


def carregar(engine: Engine, citados: set[str] | None = None) -> None:
    """Carrega os citados; sem a lista, lê o SINASC para descobrir quais são (cerca de 40 s)."""
    if citados is None:
        citados = set(sinasc.ler_rs()["cnes_estabelecimento"].dropna())
    bases = [ler_base(RAW / f"BASE_DE_DADOS_CNES_{c}.ZIP") for c in COMPETENCIAS]
    estabelecimentos = preparar(mais_recente(bases), citados, sinasc.ler_municipios(engine))
    gravar(engine, estabelecimentos)
    inexistentes = sorted(citados - set(estabelecimentos["cnes"]))
    print(f"CNES: {len(estabelecimentos)} estabelecimentos gravados, "
          f"{estabelecimentos['cod_municipio'].notna().sum()} no RS; "
          f"{len(inexistentes)} citados não existem no CNES")


if __name__ == "__main__":
    carregar(conectar())
