"""Normalização de nomes de bairro, para casar fontes que escrevem o mesmo nome de jeitos diferentes."""

import re
import unicodedata

# Abreviações encontradas nas fontes, sempre como palavra inteira.
# Cada entrada nova vem de um caso real, registrado em docs/tratamento.md.
ABREVIACOES = {
    "CEL": "CORONEL",  # shapefile: "CEL. APARÍCIO BORGES"; ObservaPOA: "Coronel Aparício Borges"
}


def normalizar_nome(nome: str) -> str:
    """Chave de comparação: sem acento, maiúscula, sem pontuação e com abreviações por extenso.

    >>> normalizar_nome("  Cel. Aparício   Borges ")
    'CORONEL APARICIO BORGES'
    """
    # NFKD separa a letra do acento ("á" -> "a" + "´"); o encode descarta o acento
    texto = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode("ascii")
    texto = texto.upper().replace("'", "")  # "Mont'Serrat" -> "MONTSERRAT"
    texto = re.sub(r"[^A-Z0-9]+", " ", texto)  # outra pontuação vira espaço
    palavras = [ABREVIACOES.get(p, p) for p in texto.split()]  # split também tira espaços extras
    return " ".join(palavras)
