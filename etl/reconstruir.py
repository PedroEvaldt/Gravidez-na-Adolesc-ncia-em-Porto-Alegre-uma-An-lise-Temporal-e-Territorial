"""Reconstrói o banco do zero (etapa 29): apaga, cria o esquema, carrega as fontes e cria as views.

Tudo sai de data/raw, então rodar de novo dá exatamente o mesmo banco.

    uv run python -m etl.reconstruir
"""

import time

from sqlalchemy import Engine

from etl import censo, cnes, sinasc, territorio
from etl.banco import conectar, criar_views, recriar_banco


def reconstruir(engine: Engine) -> None:
    inicio = time.perf_counter()
    recriar_banco(engine)
    print(f"banco {engine.url.database} recriado com o sql/ddl")
    territorio.carregar(engine)  # antes de tudo: nascimento, Censo e CNES apontam para o município
    nascimentos = sinasc.ler_rs()  # lido uma vez só: o CNES precisa saber quais estabelecimentos são citados
    cnes.carregar(engine, set(nascimentos["cnes_estabelecimento"].dropna()))  # antes do SINASC, pela FK
    sinasc.carregar(engine, nascimentos)
    censo.carregar(engine)
    criar_views(engine)
    print(f"views criadas; banco reconstruído em {time.perf_counter() - inicio:.0f} s")


if __name__ == "__main__":
    reconstruir(conectar())
