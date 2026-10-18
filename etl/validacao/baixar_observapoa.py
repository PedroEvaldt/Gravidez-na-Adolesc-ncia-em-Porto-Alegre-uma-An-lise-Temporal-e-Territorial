import zipfile
from pathlib import Path
from urllib.request import urlopen

BASE = Path(__file__).resolve().parents[2]
DESTINO = BASE / "data" / "raw" / "observapoa"

# Links da página de mapas do ObservaPOA (prefeitura.poa.br/smpae/observapoa/mapas).
# Os shapefiles ficam no Google Drive; confirm=t pula o aviso de "arquivo sem verificação".
DRIVE = "https://drive.usercontent.google.com/download?export=download&confirm=t&id="
ARQUIVOS = {
    "bairros_vigentes.zip": DRIVE + "1uv0Gi4oU51K9akQCg5NX087EsXTv-V5D",
    "rop.zip": DRIVE + "1AFBiIhs1qL1pfJqO-i2JMNllyi_7pG7K",
    "Pop_Bairro_Censo_2022.csv": (
        "https://prefeitura.poa.br/sites/default/files/usu_doc/hotsites/smpae/"
        "observapoa/Pop_Bairro_Censo_2022.csv"
    ),
}


def salvar(arquivos: dict[str, str], destino: Path = DESTINO) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for nome, url in arquivos.items():
        arquivo = destino / nome
        if arquivo.exists():  # não baixa de novo o que já existe
            continue
        parcial = destino / f"{nome}.part"  # mesmo esquema do baixar_sinasc.py
        with urlopen(url) as resposta, open(parcial, "wb") as f:
            f.write(resposta.read())
        # se o Drive negar o download, ele devolve uma página HTML no lugar do zip
        if nome.endswith(".zip") and not zipfile.is_zipfile(parcial):
            parcial.unlink()
            raise RuntimeError(f"{nome}: o Google Drive não devolveu um zip")
        parcial.replace(arquivo)
        print("baixado:", nome)


if __name__ == "__main__":
    salvar(ARQUIVOS, DESTINO)
