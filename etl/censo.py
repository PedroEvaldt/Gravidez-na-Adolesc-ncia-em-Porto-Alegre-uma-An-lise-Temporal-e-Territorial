"""Carga do Censo 2022: variavel_censo, censo_municipio e censo_bairro, no formato longo.

O IBGE publica os mesmos 17 temas por município e por bairro, com as mesmas variáveis. A carga
lê os dois níveis com as mesmas funções: os 497 municípios do RS (opção F, decisoes.md,
2026-11-23) e os 94 bairros de POA (contexto da cidade). A população em favelas sai da soma dos
setores, nos dois níveis. Precisa do território já carregado.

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

# versões republicadas pelo IBGE (decisoes.md, 2026-11-23)
DICIONARIO = RAW / "dicionario_de_dados_agregados_por_setores_censitarios_20261113.xlsx"
ABAS = ["Dicionário Básico", "Dicionário não PCT", "Dicionário PCT - Indígenas", "Dicionário PCT - Quilombolas"]
DICIONARIO_RENDA = RAW / "dicionario_de_dados_renda_responsavel_20260508.xlsx"
DICIONARIOS_ENTORNO = RAW / "dicionarios_de_dados_entorno.zip"
SETORES_BASICO = RAW / "Agregados_por_setores_basico_BR_20260520.zip"

# Os arquivos de cada tema, por nome exato: com duas versões de um tema em data/raw, um glob
# pegaria as duas. O nome por município é o mesmo, trocando "bairros" por "municipios".
TEMAS_BAIRRO = [
    "Agregados_por_bairros_alfabetizacao_BR.zip",
    "Agregados_por_bairros_basico_BR_20260520.zip",
    "Agregados_por_bairros_caracteristicas_domicilio1_BR_20261021.zip",
    "Agregados_por_bairros_caracteristicas_domicilio2_BR_20250417.zip",
    "Agregados_por_bairros_caracteristicas_domicilio3_BR_20250417.zip",
    "Agregados_por_bairros_cor_ou_raca_BR.zip",
    "Agregados_por_bairros_demografia_BR.zip",
    "Agregados_por_bairros_domicilios_indigenas_BR.zip",
    "Agregados_por_bairros_domicilios_quilombolas_BR.zip",
    "Agregados_por_bairros_obitos_BR.zip",
    "Agregados_por_bairros_parentesco_BR.zip",
    "Agregados_por_bairros_pessoas_indigenas_BR.zip",
    "Agregados_por_bairros_pessoas_quilombolas_BR.zip",
    "Agregados_por_bairros_renda_responsavel_BR_20260508_csv.zip",
    "Agregados_por_bairros_entorno_domicílios_BR.zip",  # o acento está no nome do IBGE
    "Agregados_por_bairros_entorno_faces_BR.zip",
    "Agregados_por_bairros_entorno_moradores_BR.zip",
]
TEMAS_MUNICIPIO = [nome.replace("_bairros_", "_municipios_") for nome in TEMAS_BAIRRO]

POA = "4314902"  # o CD_BAIRRO do IBGE começa pelo código do município
RS = "43"
# a coluna que identifica o território em cada nível
CHAVE = {"bairro": "CD_BAIRRO", "municipio": "CD_MUN"}

# população em favelas, calculada na carga (tratamento.md)
FAVELAS = {
    "cod_variavel": "FCU_V0001",
    "tema": "favelas",
    "descricao": "Pessoas em setores de favela ou comunidade urbana (soma do V0001 dos setores com CD_FCU)",
}


def nome_do_tema(arquivo: Path) -> str:
    """"Agregados_por_bairros_entorno_domicílios_BR.zip" → "entorno_domicilios" (sem acento)."""
    tema = re.sub(r"^Agregados_por_(bairros|municipios)_|_BR.*$", "", arquivo.name)
    return unicodedata.normalize("NFKD", tema).encode("ascii", "ignore").decode("ascii")


def valor(coluna: pd.Series) -> pd.Series:
    """Valor do IBGE como texto que o Postgres lê como numeric.

    "X" (sigilo) e "." (território sem moradores) viram NULL, nunca zero. A vírgula decimal vira
    ponto; a renda às vezes já vem com ponto, e nenhum arquivo usa separador de milhar.
    """
    valores = coluna.str.strip().replace({"X": None, ".": None}).str.replace(",", ".", regex=False)
    invalidos = valores.dropna()[~valores.dropna().str.fullmatch(r"-?[0-9]+(\.[0-9]+)?")]
    if len(invalidos):
        raise ValueError(f"valores que não são número: {sorted(set(invalidos))[:5]}")
    return valores


def ler_tema(arquivo: Path, nivel: str = "bairro") -> pd.DataFrame:
    """Um tema (CSV dentro do zip): os bairros de POA ou os municípios do RS."""
    tabela = pd.read_csv(arquivo, sep=";", encoding="latin-1", dtype=str, keep_default_na=False)
    chave = CHAVE[nivel]
    return tabela[tabela[chave].str.startswith(POA if nivel == "bairro" else RS)]


def para_longo(tabela: pd.DataFrame, chave: str = "CD_BAIRRO") -> pd.DataFrame:
    """Uma linha por território e variável; os códigos em maiúsculas (o tema básico usa "v0001")."""
    variaveis = [c for c in tabela.columns if re.fullmatch(r"[Vv][0-9]+", c)]
    longo = tabela.melt(id_vars=chave, value_vars=variaveis, var_name="cod_variavel", value_name="valor")
    longo["cod_variavel"] = longo["cod_variavel"].str.upper()
    longo["valor"] = valor(longo["valor"])
    return longo


def favelas(setores: pd.DataFrame, chave: str = "CD_BAIRRO") -> pd.DataFrame:
    """População em favelas por território: soma do v0001 dos setores com CD_FCU (tratamento.md).

    Os territórios sem nenhum setor de favela ficam com 0, que aqui é zero de verdade.
    """
    pessoas = valor(setores["v0001"]).astype(int)
    em_favela = setores["CD_FCU"].str.strip() != "."  # "." = setor fora de favela
    soma = pessoas.where(em_favela, 0).groupby(setores[chave]).sum()
    return pd.DataFrame({chave: soma.index, "cod_variavel": FAVELAS["cod_variavel"], "valor": soma.astype(str).values})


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


def variaveis(por_tema: dict[str, pd.DataFrame], dicionario: pd.Series) -> pd.DataFrame:
    """As linhas de variavel_censo: cada variável com o tema de origem e a descrição do IBGE."""
    tabela = pd.concat([
        pd.DataFrame({"cod_variavel": [c.upper() for c in t.columns if re.fullmatch(r"[Vv][0-9]+", c)], "tema": tema})
        for tema, t in por_tema.items()
    ])
    if tabela["cod_variavel"].duplicated().any():
        raise ValueError("a mesma variável em dois temas")
    tabela["descricao"] = tabela["cod_variavel"].map(dicionario)
    if tabela["descricao"].isna().any():
        raise ValueError(f"variáveis sem descrição: {list(tabela.loc[tabela['descricao'].isna(), 'cod_variavel'])[:5]}")
    return pd.concat([tabela, pd.DataFrame([FAVELAS])], ignore_index=True)


def valores(por_tema: dict[str, pd.DataFrame], setores: pd.DataFrame, chave: str) -> pd.DataFrame:
    """Os valores de um nível, no formato longo, com a população em favelas."""
    longos = [para_longo(tabela, chave) for tabela in por_tema.values()]
    return pd.concat([*longos, favelas(setores, chave)], ignore_index=True)


def preparar(
    por_tema_bairro: dict[str, pd.DataFrame],
    por_tema_municipio: dict[str, pd.DataFrame],
    dicionario: pd.Series,
    setores: pd.DataFrame,
    ids_bairro: dict[str, int],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Monta as linhas de variavel_censo, censo_bairro e censo_municipio.

    setores são os setores do RS; os de POA dão as favelas por bairro.
    """
    lista = variaveis(por_tema_bairro, dicionario)
    if set(lista["cod_variavel"]) != set(variaveis(por_tema_municipio, dicionario)["cod_variavel"]):
        raise ValueError("variáveis diferentes por bairro e por município")

    bairros = valores(por_tema_bairro, setores[setores["CD_MUN"] == POA], "CD_BAIRRO")
    bairros["id_bairro"] = bairros["CD_BAIRRO"].map(ids_bairro)
    if bairros["id_bairro"].isna().any():
        raise ValueError(
            f"bairros do IBGE sem bairro no banco (o território foi carregado?): "
            f"{sorted(set(bairros.loc[bairros['id_bairro'].isna(), 'CD_BAIRRO']))[:5]}"
        )
    bairros["id_bairro"] = bairros["id_bairro"].astype(int)

    municipios = valores(por_tema_municipio, setores, "CD_MUN").rename(columns={"CD_MUN": "cod_municipio"})
    return lista, bairros[["id_bairro", "cod_variavel", "valor"]], municipios[["cod_municipio", "cod_variavel", "valor"]]


def copiar(cursor, tabela: str, colunas: list[str], linhas: pd.DataFrame, chave: str) -> None:
    """COPY numa tabela temporária e INSERT com atualização: rodar de novo dá o mesmo banco.

    Os valores vão como texto, para o numeric não passar por float.
    """
    texto = io.StringIO()
    linhas[colunas].to_csv(texto, sep="\t", header=False, index=False, na_rep="\\N")
    cursor.execute(f"CREATE TEMP TABLE carga_{tabela} ON COMMIT DROP AS SELECT * FROM {tabela} WITH NO DATA")
    with cursor.copy(f"COPY carga_{tabela} ({', '.join(colunas)}) FROM STDIN") as copia:
        copia.write(texto.getvalue())
    cursor.execute(f"""
        INSERT INTO {tabela} SELECT * FROM carga_{tabela}
        ON CONFLICT ({chave}, cod_variavel) DO UPDATE SET valor = EXCLUDED.valor
    """)


def gravar(engine: Engine, lista: pd.DataFrame, bairros: pd.DataFrame, municipios: pd.DataFrame) -> None:
    """Grava numa transação só. Quem já existe é atualizado, então rodar de novo dá o mesmo banco."""
    with engine.begin() as conexao:
        conexao.execute(text("""
            INSERT INTO variavel_censo (cod_variavel, tema, descricao)
            VALUES (:cod_variavel, :tema, :descricao)
            ON CONFLICT (cod_variavel) DO UPDATE SET tema = EXCLUDED.tema, descricao = EXCLUDED.descricao
        """), lista.to_dict("records"))
        cursor = conexao.connection.driver_connection.cursor()
        copiar(cursor, "censo_bairro", ["id_bairro", "cod_variavel", "valor"], bairros, "id_bairro")
        copiar(cursor, "censo_municipio", ["cod_municipio", "cod_variavel", "valor"], municipios, "cod_municipio")


def ler_ids_bairro(engine: Engine) -> dict[str, int]:
    """Código do IBGE → id_bairro, da tabela bairro (etapa 23)."""
    with engine.connect() as conexao:
        return dict(conexao.execute(text("SELECT codigo_ibge, id_bairro FROM bairro")).all())


def ler_setores() -> pd.DataFrame:
    """Os setores do RS com município (o arquivo tem setores com CD_MUN = "." , dados.md)."""
    colunas = ["CD_MUN", "CD_BAIRRO", "CD_FCU", "v0001"]
    setores = pd.read_csv(SETORES_BASICO, sep=";", encoding="latin-1", dtype=str, usecols=colunas, keep_default_na=False)
    return setores[setores["CD_MUN"].str.startswith(RS)].reset_index(drop=True)


def carregar(engine: Engine) -> None:
    por_tema_bairro = {nome_do_tema(RAW / a): ler_tema(RAW / a, "bairro") for a in TEMAS_BAIRRO}
    por_tema_municipio = {nome_do_tema(RAW / a): ler_tema(RAW / a, "municipio") for a in TEMAS_MUNICIPIO}
    lista, bairros, municipios = preparar(
        por_tema_bairro, por_tema_municipio, ler_dicionario(), ler_setores(), ler_ids_bairro(engine)
    )
    gravar(engine, lista, bairros, municipios)
    print(f"Censo: {len(por_tema_bairro)} temas e {len(lista)} variáveis; "
          f"{len(municipios)} valores por município e {len(bairros)} por bairro gravados")


if __name__ == "__main__":
    carregar(conectar())
