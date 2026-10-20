"""Baixa a base completa do CNES (etapa 37) do FTP do DATASUS para data/raw/cnes/.

    uv run python -m etl.validacao.baixar_cnes
"""

from ftplib import FTP
from pathlib import Path

from etl.cnes import COMPETENCIAS
from etl.validacao.baixar_sinasc import baixar

BASE = Path(__file__).resolve().parents[2]
DESTINO = BASE / "data" / "raw" / "cnes"

PASTA = "/cnes/"  # cada zip tem de 350 a 750 MB, com o Brasil inteiro


def salvar(competencias: list[str] = COMPETENCIAS, destino: Path = DESTINO) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    with FTP("ftp.datasus.gov.br", timeout=120) as ftp:
        ftp.login()  # acesso anônimo
        ftp.cwd(PASTA)
        for competencia in competencias:
            baixar(ftp, f"BASE_DE_DADOS_CNES_{competencia}.ZIP", destino)


if __name__ == "__main__":
    salvar()
