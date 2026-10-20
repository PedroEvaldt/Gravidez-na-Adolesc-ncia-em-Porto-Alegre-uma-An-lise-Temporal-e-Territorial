"""Carga do Censo 2022 por bairro (etapa 27): variavel_censo e censo_bairro, no formato longo.

Lê os 17 temas por bairro, os dicionários do IBGE e o tema básico por setor, de onde sai a
população em favelas. Precisa do território já carregado: o bairro é ligado pelo código do IBGE.

    uv run python -m etl.censo
"""

import io
import re
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd
from sqlalchemy import Engine, text

from etl.banco import conectar

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw" / "ibge_censo2022"

DICIONARIO = RAW / "dicionario_de_dados_agregados_por_setores_censitarios_20260520.xlsx"
ABAS = ["Dicionário Básico", "Dicionário não PCT", "Dicionário PCT - Indígenas", "Dicionário PCT - Quilombolas"]
DICIONARIO_RENDA = RAW / "dicionario_de_dados_renda_responsavel_20260508.xlsx"
DICIONARIOS_ENTORNO = RAW / "dicionarios_de_dados_entorno.zip"
SETORES_BASICO = RAW / "Agregados_por_setores_basico_BR_20260520.zip"

POA = "4314902"  # o CD_BAIRRO do IBGE começa pelo código do município

# população em favelas, calculada na carga (tratamento.md)
FAVELAS = {
    "cod_variavel": "FCU_V0001",
    "tema": "favelas",
    "descricao": "Pessoas em setores de favela ou comunidade urbana (soma do V0001 dos setores com CD_FCU)",
}


def nome_do_tema(arquivo: Path) -> str:
    """"Agregados_por_bairros_entorno_domicílios_BR.zip" → "entorno_domicilios" (sem acento)."""
    tema = re.sub(r"^Agregados_por_bairros_|_BR.*$", "", arquivo.name)
    return unicodedata.normalize("NFKD", tema).encode("ascii", "ignore").decode("ascii")


def valor(coluna: pd.Series) -> pd.Series:
    """Valor do IBGE como texto que o Postgres lê como numeric.

    "X" (sigilo) e "." (bairro sem moradores) viram NULL, nunca zero. A vírgula decimal vira
    ponto; a renda às vezes já vem com ponto, e nenhum arquivo usa separador de milhar.
    """
    valores = coluna.str.strip().replace({"X": None, ".": None}).str.replace(",", ".", regex=False)
    invalidos = valores.dropna()[~valores.dropna().str.fullmatch(r"-?[0-9]+(\.[0-9]+)?")]
    if len(invalidos):
        raise ValueError(f"valores que não são número: {sorted(set(invalidos))[:5]}")
    return valores


def ler_tema(arquivo: Path) -> pd.DataFrame:
    """Um tema por bairro (CSV dentro do zip), só com os bairros de Porto Alegre."""
    tabela = pd.read_csv(arquivo, sep=";", encoding="latin-1", dtype=str, keep_default_na=False)
    return tabela[tabela["CD_BAIRRO"].str.startswith(POA)]


def para_longo(tabela: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por bairro e variável; os códigos em maiúsculas (o tema básico usa "v0001")."""
    variaveis = [c for c in tabela.columns if re.fullmatch(r"[Vv][0-9]+", c)]
    longo = tabela.melt(id_vars="CD_BAIRRO", value_vars=variaveis, var_name="cod_variavel", value_name="valor")
    longo["cod_variavel"] = longo["cod_variavel"].str.upper()
    longo["valor"] = valor(longo["valor"])
    return longo


def favelas(setores: pd.DataFrame) -> pd.DataFrame:
    """População em favelas por bairro: soma do v0001 dos setores com CD_FCU (tratamento.md).

    Os bairros sem nenhum setor de favela ficam com 0, que aqui é zero de verdade.
    """
    pessoas = valor(setores["v0001"]).astype(int)
    em_favela = setores["CD_FCU"].str.strip() != "."  # "." = setor fora de favela
    soma = pessoas.where(em_favela, 0).groupby(setores["CD_BAIRRO"]).sum()
    return pd.DataFrame({
        "CD_BAIRRO": soma.index, "cod_variavel": FAVELAS["cod_variavel"], "valor": soma.astype(str).values,
    })


def ler_dicionario() -> pd.Series:
    """Descrição de cada variável, juntando os dicionários do IBGE (código em maiúsculas)."""
    partes = [pd.read_excel(DICIONARIO, aba, dtype=str) for aba in ABAS]
    partes.append(pd.read_excel(DICIONARIO_RENDA, dtype=str))
    with zipfile.ZipFile(DICIONARIOS_ENTORNO) as z:
        partes += [pd.read_excel(io.BytesIO(z.read(nome)), dtype=str) for nome in z.namelist()]
    dicionario = pd.concat(partes)
    codigos = dicionario["Variável"].str.strip().str.upper()
    if codigos.duplicated().any():
        raise ValueError(f"variáveis repetidas nos dicionários: {sorted(set(codigos[codigos.duplicated()]))[:5]}")
    return pd.Series(dicionario["Descrição"].str.strip().values, index=codigos.values)


def preparar(
    por_tema: dict[str, pd.DataFrame], dicionario: pd.Series, setores: pd.DataFrame, ids_bairro: dict[str, int]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Monta as linhas de variavel_censo e de censo_bairro."""
    longos = {tema: para_longo(tabela) for tema, tabela in por_tema.items()}
    variaveis = pd.concat(
        [pd.DataFrame({"cod_variavel": longo["cod_variavel"].unique(), "tema": tema}) for tema, longo in longos.items()]
    )
    if variaveis["cod_variavel"].duplicated().any():
        raise ValueError("a mesma variável em dois temas")
    variaveis["descricao"] = variaveis["cod_variavel"].map(dicionario)
    if variaveis["descricao"].isna().any():
        raise ValueError(f"variáveis sem descrição: {list(variaveis.loc[variaveis['descricao'].isna(), 'cod_variavel'])[:5]}")
    variaveis = pd.concat([variaveis, pd.DataFrame([FAVELAS])], ignore_index=True)

    valores = pd.concat([*longos.values(), favelas(setores)], ignore_index=True)
    valores["id_bairro"] = valores["CD_BAIRRO"].map(ids_bairro)
    if valores["id_bairro"].isna().any():
        raise ValueError(
            f"bairros do IBGE sem bairro no banco (o território foi carregado?): "
            f"{sorted(set(valores.loc[valores['id_bairro'].isna(), 'CD_BAIRRO']))[:5]}"
        )
    valores["id_bairro"] = valores["id_bairro"].astype(int)
    return variaveis, valores[["id_bairro", "cod_variavel", "valor"]]


def gravar(engine: Engine, variaveis: pd.DataFrame, valores: pd.DataFrame) -> None:
    """Grava numa transação só. Quem já existe é atualizado, então rodar de novo dá o mesmo banco."""
    texto = io.StringIO()
    valores.to_csv(texto, sep="\t", header=False, index=False, na_rep="\\N")
    with engine.begin() as conexao:
        conexao.execute(text("""
            INSERT INTO variavel_censo (cod_variavel, tema, descricao)
            VALUES (:cod_variavel, :tema, :descricao)
            ON CONFLICT (cod_variavel) DO UPDATE SET tema = EXCLUDED.tema, descricao = EXCLUDED.descricao
        """), variaveis.to_dict("records"))
        cursor = conexao.connection.driver_connection.cursor()
        cursor.execute("CREATE TEMP TABLE carga_censo ON COMMIT DROP AS SELECT * FROM censo_bairro WITH NO DATA")
        with cursor.copy("COPY carga_censo (id_bairro, cod_variavel, valor) FROM STDIN") as copia:
            copia.write(texto.getvalue())
        cursor.execute("""
            INSERT INTO censo_bairro SELECT * FROM carga_censo
            ON CONFLICT (id_bairro, cod_variavel) DO UPDATE SET valor = EXCLUDED.valor
        """)


def ler_ids_bairro(engine: Engine) -> dict[str, int]:
    """Código do IBGE → id_bairro, da tabela bairro (etapa 23)."""
    with engine.connect() as conexao:
        return dict(conexao.execute(text("SELECT codigo_ibge, id_bairro FROM bairro WHERE id_bairro <> 0")).all())


def ler_setores() -> pd.DataFrame:
    colunas = ["CD_MUN", "CD_BAIRRO", "CD_FCU", "v0001"]
    setores = pd.read_csv(SETORES_BASICO, sep=";", encoding="latin-1", dtype=str, usecols=colunas)
    return setores[setores["CD_MUN"] == POA]


def carregar(engine: Engine) -> None:
    por_tema = {nome_do_tema(z): ler_tema(z) for z in sorted(RAW.glob("Agregados_por_bairros_*.zip"))}
    variaveis, valores = preparar(por_tema, ler_dicionario(), ler_setores(), ler_ids_bairro(engine))
    gravar(engine, variaveis, valores)
    print(f"Censo: {len(por_tema)} temas, {len(variaveis)} variáveis e {len(valores)} valores gravados")


if __name__ == "__main__":
    carregar(conectar())
