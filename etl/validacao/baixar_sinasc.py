from ftplib import FTP
from pathlib import Path


ANOS = list(range(2017, 2025))
BASE = Path(__file__).resolve().parents[2]
DESTINO = BASE / "data" / "raw" / "sinasc"

PASTA = "/dissemin/publicos/SINASC/1996_/"
# dicionário oficial (estrutura do arquivo) e tabelas de conversão do TabNet
# (.cnv), que dão o rótulo de cada código
DOCUMENTOS = {
    "Estrutura_SINASC_para_CD.pdf": PASTA + "Doc/",
    "Arq_Para_Tabulacao_A_Partir_1996.zip": PASTA + "Auxiliar/",
}


def baixar(ftp: FTP, nome: str, destino: Path) -> None:
    arquivo = destino / nome
    if arquivo.exists():  # não baixa de novo o que já existe
        return
    # baixa com outro nome e só renomeia no fim: se cair no meio,
    # o .part fica para trás e é sobrescrito na próxima execução
    parcial = destino / f"{nome}.part"
    with open(parcial, "wb") as f:
        ftp.retrbinary(f"RETR {nome}", f.write)
    parcial.replace(arquivo)
    print("baixado:", nome)


def salvar(anos: list[int], destino: Path = DESTINO) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    with FTP("ftp.datasus.gov.br") as ftp:
        ftp.login()  # acesso anônimo
        ftp.cwd(PASTA + "Dados/DNRES/")
        for ano in anos:
            baixar(ftp, f"DNRS{ano}.dbc", destino)


def salvar_documentacao(destino: Path = DESTINO / "doc") -> None:
    destino.mkdir(parents=True, exist_ok=True)
    with FTP("ftp.datasus.gov.br") as ftp:
        ftp.login()
        for nome, pasta in DOCUMENTOS.items():
            ftp.cwd(pasta)
            baixar(ftp, nome, destino)


if __name__ == "__main__":
    salvar(ANOS, DESTINO)
    salvar_documentacao()
