"""Transformação do SINASC para a tabela nascimento (etapa 25).

Cada função aplica uma regra do docs/tratamento.md. O DBF vem todo como texto, e o código de
ignorado vira NULL. Um valor que não é número faz a carga falhar, em vez de virar NULL calado.
"""

import pandas as pd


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
