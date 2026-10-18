import re
from pathlib import Path

import geopandas as gpd
import pandas as pd

from etl.normalizacao import normalizar_nome

BASE = Path(__file__).resolve().parents[2]
RAW = BASE / "data" / "raw" / "ibge_censo2022"
OBSERVAPOA = BASE / "data" / "raw" / "observapoa"

BAIRROS_OFICIAIS = OBSERVAPOA / "bairros_vigentes.zip!bairros_vigentes/bairros_vigentes.shp"
POP_OBSERVAPOA = OBSERVAPOA / "Pop_Bairro_Censo_2022.csv"
MALHA_IBGE = RAW / "RS_bairros_CD2022.gpkg"
DICIONARIO = RAW / "dicionario_de_dados_agregados_por_setores_censitarios_20260520.xlsx"
SETORES_BASICO = RAW / "Agregados_por_setores_basico_BR_20260520.zip"

# o CD_BAIRRO do IBGE começa pelo código do município (7 dígitos)
POA = "4314902"


def ler_tema(zip_csv: Path) -> pd.DataFrame:
    """Lê um tema dos agregados (CSV dentro do zip) e fica só com os bairros de Porto Alegre."""
    tabela = pd.read_csv(zip_csv, sep=";", encoding="latin-1", dtype=str, keep_default_na=False)
    return tabela[tabela["CD_BAIRRO"].str.startswith(POA)].reset_index(drop=True)


def temas() -> dict[str, pd.DataFrame]:
    arquivos = sorted(RAW.glob("Agregados_por_bairros_*.zip"))
    return {re.sub(r"Agregados_por_bairros_|_BR.*", "", z.name): ler_tema(z) for z in arquivos}


def variaveis(tabela: pd.DataFrame) -> list[str]:
    return [c for c in tabela.columns if c.upper().startswith("V")]


def etapa10(por_tema: dict[str, pd.DataFrame]) -> None:
    """Etapa 10: o que cada tema traz e como vêm os valores que não são número."""
    print("=== Etapa 10: temas por bairro (Porto Alegre) ===")
    for tema, tabela in por_tema.items():
        valores = tabela[variaveis(tabela)].stack()
        # inteiro ou decimal, com vírgula ou com ponto
        estranhos = valores[~valores.str.fullmatch(r"-?\d+([,.]\d+)?")]
        decimal_ponto = valores.str.fullmatch(r"-?\d+\.\d+").sum()
        print(
            f"{tema:28s} bairros={len(tabela):3d} variáveis={len(variaveis(tabela)):4d} "
            f"não numéricos={estranhos.value_counts().to_dict()} decimal com ponto={decimal_ponto}"
        )

    dicionario = pd.read_excel(DICIONARIO, sheet_name="Dicionário não PCT")
    procura = dicionario["Descrição"].str.contains("rend|instru|favela", case=False)
    print(f"variáveis de renda, nível de instrução ou favela no dicionário: {procura.sum()}")

    dm, alf = por_tema["demografia"], por_tema["alfabetizacao"]
    print(f"\nmulheres de 15–19 anos (V01023): {dm['V01023'].astype(int).sum()} na cidade")
    # V00644–V00656: pessoas por faixa de 15+; V00748–V00760: as alfabetizadas das mesmas faixas
    total = alf[[f"V00{i}" for i in range(644, 657)]].astype(int).sum(axis=1)
    alfabetizadas = alf[[f"V00{i}" for i in range(748, 761)]].astype(int).sum(axis=1)
    taxa = 100 * alfabetizadas / total
    print(f"alfabetização 15+: cidade {100 * alfabetizadas.sum() / total.sum():.2f}% | "
          f"bairros de {taxa.min():.2f}% a {taxa.max():.2f}% (mediana {taxa.median():.2f}%)")

    renda = por_tema["renda_responsavel"]
    mediana = renda["V06006"].str.replace(",", ".").astype(float)
    print(f"renda mediana do responsável (V06006): de R$ {mediana.min():.0f} a R$ {mediana.max():.0f}")


def etapa11(basico: pd.DataFrame) -> None:
    """Etapa 11: os bairros do Censo são os 94 oficiais? Nome, população e desenho."""
    print("\n=== Etapa 11: bairros do Censo × bairros oficiais ===")
    oficiais = gpd.read_file(BAIRROS_OFICIAIS).dissolve("CODIGO", aggfunc={"NOME": "first"}).reset_index()
    oficiais["chave"] = oficiais["NOME"].map(normalizar_nome)
    basico = basico.assign(chave=basico["NM_BAIRRO"].map(normalizar_nome))

    print(f"bairros: IBGE {len(basico)} | oficiais {len(oficiais)}")
    print(f"nomes iguais sem normalizar: {len(set(basico['NM_BAIRRO']) & set(oficiais['NOME']))}")
    print(f"nomes que casam depois de normalizar: {len(set(basico['chave']) & set(oficiais['chave']))}")
    print(f"só no IBGE: {sorted(set(basico['chave']) - set(oficiais['chave']))}")
    print(f"só nos oficiais: {sorted(set(oficiais['chave']) - set(basico['chave']))}")

    pares = basico.merge(oficiais[["chave", "CODIGO", "NOME"]], on="chave")
    mesmo_codigo = (pares["CD_BAIRRO"].str[-3:].astype(int) == pares["CODIGO"]).sum()
    print(f"final do CD_BAIRRO igual ao CODIGO oficial: {mesmo_codigo} de {len(pares)}")
    diferentes = pares[pares["NM_BAIRRO"].str.upper() != pares["NOME"]]
    print("nomes que só casam por causa da normalização:")
    print(diferentes[["NM_BAIRRO", "NOME"]].to_string(index=False))

    # população: o CSV do ObservaPOA tem título na 1ª linha e rodapé depois dos 94 bairros
    pop = pd.read_csv(POP_OBSERVAPOA, sep=";", encoding="latin-1", skiprows=1, dtype=str).iloc[:94]
    pop["chave"] = pop["Bairro"].map(normalizar_nome)
    pop["pop_observapoa"] = pop["Número"].str.replace(".", "", regex=False).astype(int)
    pop = pares.merge(pop[["chave", "pop_observapoa"]], on="chave")
    iguais = (pop["v0001"].astype(int) == pop["pop_observapoa"]).sum()
    print(f"\npopulação igual à do ObservaPOA: {iguais} de {len(pop)} | "
          f"total IBGE {basico['v0001'].astype(int).sum()}")

    # desenho: quanto de cada bairro oficial cai no bairro do IBGE de mesmo nome, e vice-versa
    ibge = gpd.read_file(MALHA_IBGE)
    ibge = ibge[ibge["CD_MUN"] == POA].to_crs(oficiais.crs)
    ibge = ibge.dissolve("CD_BAIRRO", aggfunc={"NM_BAIRRO": "first"}).reset_index()
    ibge["chave"] = ibge["NM_BAIRRO"].map(normalizar_nome)
    print(f"\nárea total: IBGE {ibge.area.sum() / 1e6:.2f} km² | oficiais {oficiais.area.sum() / 1e6:.2f} km²")
    cruzamento = gpd.overlay(
        oficiais[["chave", "NOME", "geometry"]],
        ibge[["chave", "geometry"]].rename(columns={"chave": "chave_ibge"}),
        how="intersection",
        keep_geom_type=True,
    )
    comum = cruzamento[cruzamento["chave"] == cruzamento["chave_ibge"]].set_index("chave").area
    comp = oficiais.set_index("chave")[["NOME"]]
    comp["km2_oficial"] = oficiais.set_index("chave").area / 1e6
    comp["km2_ibge"] = ibge.set_index("chave").area / 1e6
    comp["pct_do_oficial"] = 100 * comum / 1e6 / comp["km2_oficial"]
    comp["pct_do_ibge"] = 100 * comum / 1e6 / comp["km2_ibge"]
    print(comp[["pct_do_oficial", "pct_do_ibge"]].describe().round(2).to_string())
    print("\nbairros com menos de 97% em comum:")
    piores = comp[(comp["pct_do_oficial"] < 97) | (comp["pct_do_ibge"] < 97)]
    print(piores.round(2).to_string(index=False))


def favelas(basico: pd.DataFrame) -> None:
    """População em favelas por bairro: soma dos setores com CD_FCU (favela ou comunidade urbana)."""
    print("\n=== Favelas: setores somados por bairro ===")
    colunas = ["CD_SETOR", "CD_TIPO", "CD_MUN", "CD_BAIRRO", "CD_FCU", "v0001", "v0007"]
    setores = pd.read_csv(SETORES_BASICO, sep=";", encoding="latin-1", dtype=str, usecols=colunas)
    setores = setores[setores["CD_MUN"] == POA]
    em_fcu = setores["CD_FCU"] != "."  # "." = setor fora de favela
    print(f"setores: {len(setores)} | em favela: {em_fcu.sum()} | favelas distintas: "
          f"{setores.loc[em_fcu, 'CD_FCU'].nunique()} | CD_TIPO dos setores em favela: "
          f"{setores.loc[em_fcu, 'CD_TIPO'].unique().tolist()}")
    nao_numericos = (~setores["v0001"].str.fullmatch(r"\d+")).sum()
    print(f"valores não numéricos em v0001: {nao_numericos}")

    setores["pessoas"] = setores["v0001"].astype(int)
    setores["pessoas_fcu"] = setores["pessoas"].where(em_fcu, 0)
    por_bairro = setores.groupby("CD_BAIRRO")[["pessoas", "pessoas_fcu"]].sum()
    # a soma dos setores tem que dar a população publicada por bairro
    publicado = basico.set_index("CD_BAIRRO")["v0001"].astype(int)
    print(f"bairros: {len(por_bairro)} | soma dos setores igual ao publicado por bairro: "
          f"{(por_bairro['pessoas'] == publicado.reindex(por_bairro.index)).sum()}")
    pct = 100 * por_bairro["pessoas_fcu"] / por_bairro["pessoas"]
    print(f"pessoas em favela: {por_bairro['pessoas_fcu'].sum()} "
          f"({100 * por_bairro['pessoas_fcu'].sum() / por_bairro['pessoas'].sum():.2f}% da cidade) | "
          f"bairros com favela: {(pct > 0).sum()} | maior %: {pct.max():.1f}")
    nomes = basico.set_index("CD_BAIRRO")["NM_BAIRRO"]
    print(pct.sort_values(ascending=False).head(5).rename(nomes).round(1).to_string())


def entorno(por_tema: dict[str, pd.DataFrame]) -> None:
    """Entorno por bairro: % de moradores em face de quadra sem cada item."""
    print("\n=== Entorno dos domicílios por bairro ===")
    moradores = por_tema["entorno_moradores"].set_index("NM_BAIRRO")
    moradores = moradores[variaveis(moradores)].astype(int)
    # V05200: moradores em domicílios particulares permanentes ocupados onde o entorno foi pesquisado
    print(f"moradores pesquisados (V05200): {moradores['V05200'].sum()}")
    itens = {"pavimentação": (5206, 5207, 5208), "bueiro": (5209, 5210, 5211),
             "iluminação": (5212, 5213, 5214), "calçada": (5221, 5222, 5223)}
    for item, (sim, nao, nd) in itens.items():
        soma_bate = (moradores[[f"V0{sim}", f"V0{nao}", f"V0{nd}"]].sum(axis=1) == moradores["V05200"]).all()
        pct = 100 * moradores[f"V0{nao}"] / moradores["V05200"]
        print(f"sem {item:13s} cidade {100 * moradores[f'V0{nao}'].sum() / moradores['V05200'].sum():5.2f}% | "
              f"bairros de {pct.min():.2f}% a {pct.max():.2f}% | sim+não+não declarado = V05200: {soma_bate}")


def main() -> None:
    pd.set_option("display.width", 200)
    por_tema = temas()
    etapa10(por_tema)
    etapa11(por_tema["basico"])
    favelas(por_tema["basico"])
    entorno(por_tema)


if __name__ == "__main__":
    main()
