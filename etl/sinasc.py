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

COD_POA = "431490"  # texto, não número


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


def transformar(bruto: pd.DataFrame) -> pd.DataFrame:
    """Colunas do DBF (já recortado para POA) → colunas da tabela nascimento.

    O id_bairro fica de fora: o padrão do banco é 0 ("Não informado") até a resposta da SMS.
    """
    return pd.DataFrame({
        "data_nascimento": data_nascimento(bruto["DTNASC"]),
        "contador": inteiro(bruto["CONTADOR"]),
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


def ler_poa(anos=ANOS) -> pd.DataFrame:
    """Nascimentos de mães residentes em POA, já transformados."""
    partes = [transformar(bruto[bruto["CODMUNRES"] == COD_POA]) for bruto in map(ler_ano, anos)]
    return pd.concat(partes, ignore_index=True)


# as colunas de nascimento que vêm do SINASC; o id_bairro fica no padrão do banco
COLUNAS = [
    "data_nascimento", "contador", "idade_mae", "cod_escolaridade", "serie_escolar_mae",
    "cod_raca_cor", "consultas_prenatal", "semanas_gestacao", "peso_g", "cod_tipo_parto",
    "cnes_estabelecimento",
]


def gravar(engine: Engine, nascimentos: pd.DataFrame) -> None:
    """Grava por COPY numa tabela temporária e passa para nascimento numa transação só.

    Quem já existe (mesmo ano e contador) é atualizado, sem mexer no id_bairro, que não vem
    do SINASC. Os novos entram na ordem de (ano, contador), para o id_nascimento sair igual
    a cada reconstrução.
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


def carregar(engine: Engine, nascimentos: pd.DataFrame | None = None) -> None:
    """Carrega os nascimentos; o etl.reconstruir passa os já lidos, para não ler o SINASC duas vezes."""
    if nascimentos is None:
        nascimentos = ler_poa()
    antes = nascimentos["cnes_estabelecimento"].notna().sum()
    nascimentos = anular_cnes_desconhecidos(nascimentos, ler_cnes_conhecidos(engine))
    gravar(engine, nascimentos)
    print(f"SINASC: {len(nascimentos)} nascimentos gravados; "
          f"{antes - nascimentos['cnes_estabelecimento'].notna().sum()} com CODESTAB inexistente no CNES, anulado")


if __name__ == "__main__":
    carregar(conectar())
