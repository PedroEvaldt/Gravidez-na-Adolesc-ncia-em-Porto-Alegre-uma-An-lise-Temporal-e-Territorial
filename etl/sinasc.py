"""Carga do SINASC na tabela nascimento: leitura (etapa 26) e transformação (etapa 25).

Cada função de transformação aplica uma regra do docs/tratamento.md. O DBF vem todo como texto,
e o código de ignorado vira NULL. Um valor que não é número faz a carga falhar, em vez de virar
NULL calado.

    uv run python -m etl.sinasc
"""

import io
from pathlib import Path

import pandas as pd
from dbfread import DBF
from pyreaddbc import dbc2dbf
from sqlalchemy import Engine, text

from etl.banco import conectar

ANOS = list(range(2017, 2025))
BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw" / "sinasc"
PROCESSED = BASE / "data" / "processed" / "sinasc"

COD_POA = "431490"  # texto, não número; o SINASC usa os 6 primeiros dígitos do código do IBGE


def ler_ano(ano: int) -> pd.DataFrame:
    """Lê o DNRS de um ano (o RS inteiro), com todas as colunas como texto."""
    dbc = RAW / f"DNRS{ano}.dbc"
    dbf = PROCESSED / f"DNRS{ano}.dbf"
    if not dbf.exists():  # descompacta só na primeira vez
        PROCESSED.mkdir(parents=True, exist_ok=True)
        dbc2dbf(str(dbc), str(dbf))
    df = pd.DataFrame(iter(DBF(dbf, encoding="latin-1")))
    df.columns = df.columns.str.upper()  # 2017 traz "contador" em minúsculas
    return df.apply(lambda col: col.str.strip())  # a largura dos campos muda entre anos


def inteiro(coluna: pd.Series) -> pd.Series:
    """Texto do DBF → inteiro que aceita NULL; o vazio vira NULL."""
    return pd.to_numeric(coluna.str.strip().replace("", None), errors="raise").astype("Int64")


def codigo(coluna: pd.Series, ignorado: int = 9) -> pd.Series:
    """Código de domínio (ESCMAE2010, RACACORMAE, PARTO): 9 e vazio viram NULL."""
    valores = inteiro(coluna)
    return valores.mask(valores == ignorado)


def idade_mae(coluna: pd.Series) -> pd.Series:
    """IDADEMAE: 00, acima de 65 e vazio viram NULL."""
    valores = inteiro(coluna)
    return valores.where(valores.between(1, 65))


def consultas_prenatal(coluna: pd.Series) -> pd.Series:
    """CONSPRENAT: 99 vira NULL e o vazio vira 0, porque esses registros têm CONSULTAS = nenhuma."""
    valores = inteiro(coluna).fillna(0)
    return valores.mask(valores == 99)


def semanas_gestacao(coluna: pd.Series) -> pd.Series:
    """SEMAGESTAC: 99 e vazio viram NULL."""
    valores = inteiro(coluna)
    return valores.mask(valores == 99)


def peso(coluna: pd.Series) -> pd.Series:
    """PESO, em gramas: 0000, 9000 ou mais e vazio viram NULL."""
    valores = inteiro(coluna)
    return valores.where(valores.between(1, 8999))


def data_nascimento(coluna: pd.Series) -> pd.Series:
    """DTNASC vem como DDMMAAAA; uma data inválida faz a carga falhar."""
    return pd.to_datetime(coluna.str.strip(), format="%d%m%Y", errors="raise").dt.date


def cnes(coluna: pd.Series) -> pd.Series:
    """CODESTAB: o código CNES de 7 dígitos, como texto; o vazio vira NULL."""
    return coluna.str.strip().replace("", None)


def municipio_6_digitos(coluna: pd.Series) -> pd.Series:
    """CODMUNRES: o código do IBGE sem o dígito verificador; tem que ter 6 dígitos."""
    codigos = coluna.str.strip()
    invalidos = codigos[~codigos.str.fullmatch(r"[0-9]{6}")]
    if len(invalidos):
        raise ValueError(f"CODMUNRES fora do formato: {sorted(set(invalidos))[:5]}")
    return codigos


def transformar(bruto: pd.DataFrame) -> pd.DataFrame:
    """Colunas do DBF → colunas da tabela nascimento.

    O município sai com 6 dígitos (codmunres); a carga troca pelo código de 7 do IBGE.
    """
    return pd.DataFrame({
        "data_nascimento": data_nascimento(bruto["DTNASC"]),
        "contador": inteiro(bruto["CONTADOR"]),
        "codmunres": municipio_6_digitos(bruto["CODMUNRES"]),
        "idade_mae": idade_mae(bruto["IDADEMAE"]),
        "cod_escolaridade": codigo(bruto["ESCMAE2010"]),
        "serie_escolar_mae": inteiro(bruto["SERIESCMAE"]),
        "cod_raca_cor": codigo(bruto["RACACORMAE"]),
        "consultas_prenatal": consultas_prenatal(bruto["CONSPRENAT"]),
        "semanas_gestacao": semanas_gestacao(bruto["SEMAGESTAC"]),
        "peso_g": peso(bruto["PESO"]),
        "cod_tipo_parto": codigo(bruto["PARTO"]),
        "cnes_estabelecimento": cnes(bruto["CODESTAB"]),
    })


def ler_rs(anos=ANOS) -> pd.DataFrame:
    """Nascimentos de mães residentes no RS (opção F, decisoes.md, 2026-11-23), já transformados.

    O DNRS já vem por residência no RS (dados.md), então nenhuma linha fica de fora.
    """
    return pd.concat([transformar(bruto) for bruto in map(ler_ano, anos)], ignore_index=True)


def com_municipio(nascimentos: pd.DataFrame, municipios: dict[str, str]) -> pd.DataFrame:
    """Troca o código de 6 dígitos pelo do IBGE (cod_municipio), pelo mapa 6 → 7 da tabela municipio."""
    codigos = nascimentos["codmunres"].map(municipios)
    if codigos.isna().any():
        raise ValueError(f"municípios do SINASC fora da tabela municipio: {sorted(set(nascimentos.loc[codigos.isna(), 'codmunres']))[:5]}")
    return nascimentos.drop(columns="codmunres").assign(cod_municipio=codigos)


# as colunas de nascimento que vêm do SINASC
COLUNAS = [
    "data_nascimento", "contador", "cod_municipio", "idade_mae", "cod_escolaridade", "serie_escolar_mae",
    "cod_raca_cor", "consultas_prenatal", "semanas_gestacao", "peso_g", "cod_tipo_parto",
    "cnes_estabelecimento",
]


def gravar(engine: Engine, nascimentos: pd.DataFrame) -> None:
    """Grava por COPY numa tabela temporária e passa para nascimento numa transação só.

    Quem já existe (mesmo ano e contador) é atualizado. Os novos entram na ordem de
    (ano, contador), para o id_nascimento sair igual a cada reconstrução.
    """
    texto = io.StringIO()
    nascimentos[COLUNAS].to_csv(texto, sep="\t", header=False, index=False, na_rep="\\N")
    colunas = ", ".join(COLUNAS)
    atualizar = ", ".join(f"{c} = EXCLUDED.{c}" for c in COLUNAS if c != "contador")
    with engine.begin() as conexao:
        cursor = conexao.connection.driver_connection.cursor()
        # mesmos tipos de nascimento, sem as restrições: quem confere é o INSERT final
        cursor.execute(
            f"CREATE TEMP TABLE carga_nascimento ON COMMIT DROP AS SELECT {colunas} FROM nascimento WITH NO DATA"
        )
        with cursor.copy(f"COPY carga_nascimento ({colunas}) FROM STDIN") as copia:
            copia.write(texto.getvalue())
        cursor.execute(f"""
            INSERT INTO nascimento ({colunas})
            SELECT {colunas} FROM carga_nascimento
            ORDER BY extract(year FROM data_nascimento), contador
            ON CONFLICT (ano, contador) DO UPDATE SET {atualizar}
        """)


def anular_cnes_desconhecidos(nascimentos: pd.DataFrame, conhecidos: set[str]) -> pd.DataFrame:
    """CODESTAB que não existe no CNES vira NULL, como código inválido (decisoes.md, 2026-10-20)."""
    codigos = nascimentos["cnes_estabelecimento"]
    return nascimentos.assign(cnes_estabelecimento=codigos.where(codigos.isna() | codigos.isin(conhecidos)))


def ler_cnes_conhecidos(engine: Engine) -> set[str]:
    """Os CNES da tabela estabelecimento; vazia, a carga pararia anulando todos os códigos."""
    with engine.connect() as conexao:
        conhecidos = set(conexao.execute(text("SELECT cnes FROM estabelecimento")).scalars())
    if not conhecidos:
        raise ValueError("a tabela estabelecimento está vazia: carregue o CNES antes (uv run python -m etl.cnes)")
    return conhecidos


def ler_municipios(engine: Engine) -> dict[str, str]:
    """Mapa dos 6 primeiros dígitos para o código do IBGE, da tabela municipio (etl.territorio)."""
    with engine.connect() as conexao:
        municipios = dict(conexao.execute(text("SELECT left(cod_municipio, 6), cod_municipio FROM municipio")).all())
    if not municipios:
        raise ValueError("a tabela municipio está vazia: carregue o território antes (uv run python -m etl.territorio)")
    return municipios


def carregar(engine: Engine, nascimentos: pd.DataFrame | None = None) -> None:
    """Carrega os nascimentos; o etl.reconstruir passa os já lidos, para não ler o SINASC duas vezes."""
    if nascimentos is None:
        nascimentos = ler_rs()
    nascimentos = com_municipio(nascimentos, ler_municipios(engine))
    antes = nascimentos["cnes_estabelecimento"].notna().sum()
    nascimentos = anular_cnes_desconhecidos(nascimentos, ler_cnes_conhecidos(engine))
    gravar(engine, nascimentos)
    print(f"SINASC: {len(nascimentos)} nascimentos gravados; "
          f"{antes - nascimentos['cnes_estabelecimento'].notna().sum()} com CODESTAB inexistente no CNES, anulado")


if __name__ == "__main__":
    carregar(conectar())
