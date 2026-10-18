from ftplib import FTP
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
DESTINO = BASE / "data" / "raw" / "ibge_censo2022"

PASTA = "/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/"
# Nomes exatos: quando o IBGE republica um arquivo, a data no nome muda e o
# download falha, em vez de trocar o dado sem ninguém perceber.
DICIONARIO = "dicionario_de_dados_agregados_por_setores_censitarios_20260520.xlsx"
BAIRROS = [
    "Agregados_por_bairros_alfabetizacao_BR.zip",
    "Agregados_por_bairros_basico_BR_20260520.zip",
    "Agregados_por_bairros_caracteristicas_domicilio1_BR.zip",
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
]
# Desenho dos bairros usado pelo IBGE, para comparar com o shapefile oficial
MALHA = "RS_bairros_CD2022.gpkg"
# A renda saiu depois, numa pasta própria, com dicionário próprio
RENDA = "/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/"
# Por setor, só o tema básico: ele marca os setores de favela (CD_FCU) e diz o
# bairro de cada setor, o que permite somar a população em favelas por bairro
SETORES_BASICO = "Agregados_por_setores_basico_BR_20260520.zip"
# O entorno (pavimentação, iluminação, calçada...) também tem pasta própria
ENTORNO = (
    "/Censos/Censo_Demografico_2022/"
    "Agregados_por_Setores_Censitarios_Caracteristicas_urbanisticas_do_entorno_dos_domicilios/"
)
ENTORNO_BAIRROS = [
    "Agregados_por_bairros_entorno_domicílios_BR.zip",  # o acento está no nome do IBGE
    "Agregados_por_bairros_entorno_faces_BR.zip",
    "Agregados_por_bairros_entorno_moradores_BR.zip",
]
ARQUIVOS = {
    DICIONARIO: PASTA,
    **{nome: PASTA + "Agregados_por_Bairro_csv/" for nome in BAIRROS},
    MALHA: PASTA + "malha_com_atributos/bairros/gpkg/UF/RS/",
    "dicionario_de_dados_renda_responsavel_20260508.xlsx": RENDA,
    "Agregados_por_bairros_renda_responsavel_BR_20260508_csv.zip": RENDA,
    SETORES_BASICO: PASTA + "Agregados_por_Setor_csv/",
    "dicionarios_de_dados_entorno.zip": ENTORNO,
    **{nome: ENTORNO + "Agregados_por_Bairro_csv/" for nome in ENTORNO_BAIRROS},
}


def salvar(arquivos: dict[str, str], destino: Path = DESTINO) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    with FTP("ftp.ibge.gov.br", timeout=120) as ftp:
        ftp.login()  # acesso anônimo
        for nome, pasta in arquivos.items():
            arquivo = destino / nome
            if arquivo.exists():  # não baixa de novo o que já existe
                continue
            parcial = destino / f"{nome}.part"  # mesmo esquema do baixar_sinasc.py
            ftp.cwd(pasta)
            with open(parcial, "wb") as f:
                ftp.retrbinary(f"RETR {nome}", f.write)
            parcial.replace(arquivo)
            print("baixado:", nome)


if __name__ == "__main__":
    salvar(ARQUIVOS, DESTINO)
