"""Etapa 40: validação das fontes por município, para a opção F (decisoes.md, 2026-11-23).

Não mexe no banco. Confere, nos arquivos de data/raw:
  A. o Censo 2022 por município: temas, valores marcados e os números de POA já conhecidos;
  B. a regionalização do IBGE (região imediata e concentração urbana);
  C. a malha municipal;
  D. a ligação do SINASC com os códigos do IBGE e os municípios sem nascimento;
  E. uma prévia dos indicadores por grupo e por município;
  F. as versões republicadas do dicionário e do caracteristicas_domicilio1.

    uv run python -m etl.validacao.explorar_municipios
"""

import re
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd

from etl.censo import valor
from etl.sinasc import ANOS, idade_mae, ler_ano

BASE = Path(__file__).resolve().parents[2]
RAW = BASE / "data" / "raw" / "ibge_censo2022"

RS = "43"
POA = "4314902"
POA_SINASC = "431490"
SETORES_BASICO = RAW / "Agregados_por_setores_basico_BR_20260520.zip"
MALHA = RAW / "RS_Municipios_2022.zip!RS_Municipios_2022.shp"
MALHA_RGI = RAW / "RS_RG_Imediatas_2022.zip!RS_RG_Imediatas_2022.shp"
DIC_ANTIGO = RAW / "dicionario_de_dados_agregados_por_setores_censitarios_20260520.xlsx"
DIC_NOVO = RAW / "dicionario_de_dados_agregados_por_setores_censitarios_20261113.xlsx"
ABAS = ["Dicionário Básico", "Dicionário não PCT", "Dicionário PCT - Indígenas", "Dicionário PCT - Quilombolas"]

# Números de POA já conferidos por bairro (dados.md, etapas 27 e 32a)
POA_ESPERADO = {
    "populacao": 1_332_845, "mulheres_15_19": 37_105, "favela": 175_519,
    "pct_alfabetizados_15_mais": 98.26, "pct_sem_pavimentacao": 10.93,
}
IDADES_15_MAIS = [f"V00{n}" for n in range(644, 657)]
ALFAB_15_MAIS = [f"V00{n}" for n in range(748, 761)]
MINIMO_NASCIMENTOS = 300  # decisoes.md, 2026-11-23


def tema(arquivo: Path) -> str:
    return re.sub(r"^Agregados_por_(bairros|municipios)_|_BR.*$", "", arquivo.name)


def ler_municipal(arquivo: Path) -> pd.DataFrame:
    tabela = pd.read_csv(arquivo, sep=";", encoding="latin-1", dtype=str, keep_default_na=False)
    return tabela[tabela["CD_MUN"].str.startswith(RS)].set_index("CD_MUN")


def colunas_v(tabela: pd.DataFrame) -> list[str]:
    return [c for c in tabela.columns if re.fullmatch(r"[Vv][0-9]+", c)]


def num(tabela: pd.DataFrame, colunas) -> pd.DataFrame:
    return tabela[colunas].apply(valor).astype(float)


def secao(titulo: str) -> None:
    print(f"\n=== {titulo} ===")


# --------------------------------------------------------------------- A. Censo


def censo() -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    secao("A. Censo 2022 por município (RS)")
    arquivos = sorted(RAW.glob("Agregados_por_municipios_*.zip"))
    por_tema = {tema(a): ler_municipal(a) for a in arquivos}
    print(f"{len(por_tema)} temas: {', '.join(por_tema)}")

    # mesmas variáveis dos temas por bairro?
    for t, tabela in por_tema.items():
        bairro = next(RAW.glob(f"Agregados_por_bairros_{t}_BR*.zip"), None)
        if t == "caracteristicas_domicilio1":
            bairro = RAW / "Agregados_por_bairros_caracteristicas_domicilio1_BR_20261021.zip"
        cab = pd.read_csv(bairro, sep=";", encoding="latin-1", dtype=str, nrows=0).columns
        iguais = {c.upper() for c in colunas_v(tabela)} == {c.upper() for c in cab if re.fullmatch(r"[Vv][0-9]+", c)}
        if not iguais:
            print(f"  ATENÇÃO: {t} tem variáveis diferentes do tema por bairro")
    n_var = sum(len(colunas_v(t)) for t in por_tema.values())
    print(f"variáveis: {n_var} (por bairro eram 3.511); todas iguais às do bairro, salvo aviso acima")

    basico = por_tema["basico"]
    print(f"municípios do RS: {len(basico)}")
    marcados = {t: int(tabela[colunas_v(tabela)].isin(["X", "."]).sum().sum()) for t, tabela in por_tema.items()}
    total_valores = sum(len(t) * len(colunas_v(t)) for t in por_tema.values())
    print(f"valores marcados (X ou .): {sum(marcados.values())} de {total_valores}")
    for t, n in marcados.items():
        if n:
            print(f"  {t}: {n}")

    # indicadores por município
    ind = pd.DataFrame(index=basico.index)
    ind["nome"] = basico["NM_MUN"]
    ind["populacao"] = num(basico, ["v0001"])["v0001"]
    ind["mulheres_15_19"] = num(por_tema["demografia"], ["V01023"])["V01023"]
    renda = num(por_tema["renda_responsavel"], ["V06004", "V06006"])
    ind["renda_media"], ind["renda_mediana"] = renda["V06004"], renda["V06006"]
    alf = por_tema["alfabetizacao"]
    ind["pct_alfabetizados"] = 100 * num(alf, ALFAB_15_MAIS).sum(axis=1) / num(alf, IDADES_15_MAIS).sum(axis=1)
    ent = num(por_tema["entorno_moradores"], ["V05200", "V05207"])
    ind["pct_sem_pavimentacao"] = 100 * ent["V05207"] / ent["V05200"]

    setores = pd.read_csv(SETORES_BASICO, sep=";", encoding="latin-1", dtype=str, keep_default_na=False,
                          usecols=["CD_MUN", "CD_FCU", "v0001"])
    setores = setores[setores["CD_MUN"].str.startswith(RS)]
    pessoas = valor(setores["v0001"]).astype(float)
    soma_setores = pessoas.groupby(setores["CD_MUN"]).sum()
    em_favela = setores["CD_FCU"].str.strip() != "."
    ind["favela"] = pessoas.where(em_favela, 0).groupby(setores["CD_MUN"]).sum().reindex(ind.index).fillna(0)
    ind["pct_favela"] = 100 * ind["favela"] / ind["populacao"]

    difere = (soma_setores.reindex(ind.index) != ind["populacao"]).sum()
    print(f"população somada dos setores ≠ publicada por município: {difere} municípios")
    print(f"municípios sem setor no arquivo de setores: {ind.index.difference(soma_setores.index).tolist()}")

    poa = ind.loc[POA]
    print("POA por município x POA somada dos bairros (dados.md):")
    print(f"  população      {poa.populacao:>12,.0f}  esperado {POA_ESPERADO['populacao']:,}")
    print(f"  mulheres 15–19 {poa.mulheres_15_19:>12,.0f}  esperado {POA_ESPERADO['mulheres_15_19']:,}")
    print(f"  favelas        {poa.favela:>12,.0f}  esperado {POA_ESPERADO['favela']:,}")
    print(f"  alfabetizados  {poa.pct_alfabetizados:>11.2f}%  esperado {POA_ESPERADO['pct_alfabetizados_15_mais']}%")
    print(f"  sem pavimento  {poa.pct_sem_pavimentacao:>11.2f}%  esperado {POA_ESPERADO['pct_sem_pavimentacao']}%")
    print(f"  renda média R$ {poa.renda_media:,.2f} e mediana R$ {poa.renda_mediana:,.2f} (publicadas por município)")

    print("Distribuição no RS (min / mediana / max):")
    for col in ["renda_mediana", "renda_media", "pct_alfabetizados", "pct_favela", "pct_sem_pavimentacao"]:
        s = ind[col]
        print(f"  {col:22} {s.min():>10.2f} {s.median():>10.2f} {s.max():>10.2f}   (NULL: {s.isna().sum()})")
    print(f"municípios com favela: {(ind.favela > 0).sum()}")
    return por_tema, ind


# --------------------------------------------------------------------- B. Regiões


def regioes(basico: pd.DataFrame) -> pd.DataFrame:
    secao("B. Regionalização do IBGE (arquivo básico por município)")
    reg = basico[["NM_MUN", "CD_RGI", "NM_RGI", "CD_RGINT", "NM_RGINT", "CD_CONCURB", "NM_CONCURB"]].copy()
    for col in ["CD_RGI", "CD_RGINT", "CD_CONCURB"]:
        reg[col] = reg[col].str.strip()
    print(f"municípios sem região imediata: {(reg.CD_RGI.isin(['', '.'])).sum()}")
    print(f"regiões imediatas: {reg.CD_RGI.nunique()}, intermediárias: {reg.CD_RGINT.nunique()}")
    por_rgi = reg.groupby("NM_RGI").size()
    print(f"municípios por região imediata: de {por_rgi.min()} a {por_rgi.max()} (mediana {por_rgi.median():.0f})")
    print(f"região imediata de POA: {reg.loc[POA, 'NM_RGI']} ({por_rgi[reg.loc[POA, 'NM_RGI']]} municípios)")
    concurb = reg[reg.CD_CONCURB == POA]
    print(f"concentração urbana de POA ({reg.loc[POA, 'NM_CONCURB']}): {len(concurb)} municípios")
    print("  " + ", ".join(sorted(concurb.NM_MUN)))
    fora = sorted(set(concurb.NM_RGI))
    print(f"  regiões imediatas dessas cidades: {fora}")
    outras = reg[~reg.CD_CONCURB.isin(["", "."])].groupby("NM_CONCURB").size().sort_values(ascending=False)
    print(f"outras concentrações urbanas no RS: {len(outras) - 1}")
    return reg


# --------------------------------------------------------------------- C. Malha


def malha(ind: pd.DataFrame, reg: pd.DataFrame) -> None:
    secao("C. Malha municipal e de regiões imediatas (IBGE 2022)")
    mun = gpd.read_file(MALHA)
    print(f"municípios: {len(mun)} polígonos, colunas {list(mun.columns)}, CRS {mun.crs.to_epsg()}")
    print(f"geometrias inválidas: {(~mun.is_valid).sum()}; multipartes: {(mun.geom_type == 'MultiPolygon').sum()}")
    codigos = set(mun["CD_MUN"])
    print(f"códigos da malha que não estão no Censo: {sorted(codigos - set(ind.index))}")
    print(f"códigos do Censo que não estão na malha: {sorted(set(ind.index) - codigos)}")
    rgi = gpd.read_file(MALHA_RGI)
    print(f"regiões imediatas: {len(rgi)} polígonos, colunas {list(rgi.columns)}")
    so_malha = rgi[~rgi["CD_RGI"].isin(reg["CD_RGI"])]
    print(f"regiões da malha que não estão no Censo: {list(zip(so_malha.CD_RGI, so_malha.NM_RGI))}")
    print(f"regiões do Censo que não estão na malha: {sorted(set(reg['CD_RGI']) - set(rgi['CD_RGI']))}")
    lagoas = mun[~mun["CD_MUN"].isin(ind.index)]
    print(f"polígonos da malha fora do Censo: {list(zip(lagoas.CD_MUN, lagoas.NM_MUN))}")
    # cada município cai inteiro na sua região? (área da interseção)
    m = mun.to_crs(31982).merge(reg[["CD_RGI"]], left_on="CD_MUN", right_index=True)
    r = rgi.to_crs(31982).set_index("CD_RGI")
    dentro = m.apply(lambda x: x.geometry.intersection(r.loc[x.CD_RGI].geometry).area / x.geometry.area, axis=1)
    print(f"menor fração da área de um município dentro da sua região: {dentro.min():.4f}")


# --------------------------------------------------------------------- D. SINASC


def sinasc(ind: pd.DataFrame) -> pd.DataFrame:
    secao("D. SINASC × códigos do IBGE")
    partes = []
    for ano in ANOS:
        d = ler_ano(ano)[["CODMUNRES", "IDADEMAE"]]
        partes.append(pd.DataFrame({"ano": ano, "mun6": d["CODMUNRES"], "idade": idade_mae(d["IDADEMAE"])}))
    nasc = pd.concat(partes, ignore_index=True)
    print(f"nascimentos 2017–2024 (RS): {len(nasc):,}")
    seis = pd.Series(ind.index.str[:6], index=ind.index)
    if seis.duplicated().any():
        print("ATENÇÃO: dois municípios do IBGE com os mesmos 6 primeiros dígitos")
    para_ibge = dict(zip(seis.values, seis.index))
    nasc["cd_mun"] = nasc["mun6"].map(para_ibge)
    sem = nasc[nasc["cd_mun"].isna()]
    print(f"CODMUNRES sem município do IBGE: {len(sem)} nascimentos, códigos {sorted(sem.mun6.unique())[:10]}")
    print(f"nascimentos de POA: {(nasc.mun6 == POA_SINASC).sum():,} (esperado 122.621)")
    com = set(nasc.cd_mun.dropna())
    nunca = ind.index.difference(list(com))
    print(f"municípios do Censo sem nenhum nascimento em 2017–2024: {[(c, ind.loc[c, 'nome']) for c in nunca]}")
    tri = nasc[nasc.ano.between(2021, 2023)]
    sem_tri = ind.index.difference(list(set(tri.cd_mun.dropna())))
    print(f"municípios sem nascimento no triênio 2021–2023: {[(c, ind.loc[c, 'nome'], ind.loc[c, 'populacao']) for c in sem_tri]}")
    print(f"idade da mãe ignorada: {nasc.idade.isna().sum()} nascimentos")
    return nasc


# --------------------------------------------------------------------- E. Prévia


def previa(nasc: pd.DataFrame, ind: pd.DataFrame, reg: pd.DataFrame) -> None:
    secao("E. Prévia dos indicadores")
    grupo = pd.Series("resto do RS", index=reg.index)
    grupo[reg.CD_CONCURB == POA] = "concentração urbana (sem POA)"
    grupo[POA] = "Porto Alegre"
    nasc["grupo"] = nasc["cd_mun"].map(grupo)
    nasc["adol"] = nasc["idade"].between(10, 19)
    serie = nasc.groupby(["ano", "grupo"]).agg(n=("adol", "size"), a=("adol", "sum"))
    serie["p"] = (100 * serie.a / serie.n).round(2)
    print("Proporção de nascidos de mães de 10–19 (%), por grupo:")
    print(serie["p"].unstack().to_string())

    tri = nasc[nasc.ano.between(2021, 2023)]
    m = tri.groupby("cd_mun").agg(n=("adol", "size"), a=("adol", "sum"),
                                  n15=("idade", lambda s: s.between(15, 19).sum()))
    m = m.join(ind)
    m["proporcao"] = 100 * m.a / m.n
    m["taxa"] = 1000 * (m.n15 / 3) / m.mulheres_15_19
    print(f"\ntaxa de fecundidade 15–19 de POA no triênio: {m.loc[POA, 'taxa']:.2f} por mil (esperado 25,59)")
    rs = tri.idade.between(15, 19).sum() / 3 / ind.mulheres_15_19.sum() * 1000
    print(f"taxa do RS inteiro: {rs:.2f} por mil")
    grandes = m[m.n >= MINIMO_NASCIMENTOS]
    print(f"municípios com {MINIMO_NASCIMENTOS}+ nascimentos no triênio: {len(grandes)}, "
          f"com {grandes.n.sum() / m.n.sum():.1%} dos nascimentos e {grandes.populacao.sum() / ind.populacao.sum():.1%} da população")
    print(f"proporção entre eles: de {grandes.proporcao.min():.1f}% a {grandes.proporcao.max():.1f}%; "
          f"POA {m.loc[POA, 'proporcao']:.2f}% fica em {(grandes.proporcao < m.loc[POA, 'proporcao']).sum() + 1}º de {len(grandes)} (do menor ao maior)")
    print(f"taxa entre eles: de {grandes.taxa.min():.1f} a {grandes.taxa.max():.1f} por mil")
    print("correlação com a proporção de 10–19 (Pearson / Spearman):")
    for col in ["renda_mediana", "renda_media", "pct_alfabetizados", "pct_favela", "pct_sem_pavimentacao"]:
        print(f"  {col:22} {grandes.proporcao.corr(grandes[col]):+.2f} / "
              f"{grandes.proporcao.rank().corr(grandes[col].rank()):+.2f}")  # Spearman sem scipy
    print("maiores e menores proporções:")
    ordem = grandes.sort_values("proporcao")
    for cd, x in pd.concat([ordem.head(3), ordem.tail(3)]).iterrows():
        print(f"  {x.nome:28} {x.proporcao:5.1f}%  renda mediana R$ {x.renda_mediana:,.0f}  ({x.n:,} nascimentos)")


# --------------------------------------------------------------------- F. Republicados


def republicados() -> None:
    secao("F. Arquivos republicados pelo IBGE")
    def dicionario(arquivo):
        partes = [pd.read_excel(arquivo, aba, dtype=str) for aba in ABAS]
        d = pd.concat(partes)
        return pd.Series(d["Descrição"].str.strip().values, index=d["Variável"].str.strip().str.upper().values)
    antigo, novo = dicionario(DIC_ANTIGO), dicionario(DIC_NOVO)
    print(f"dicionário: {len(antigo)} variáveis (2026-05-20) e {len(novo)} (2026-11-13)")
    print(f"  só no antigo: {sorted(set(antigo.index) - set(novo.index))[:10]}")
    print(f"  só no novo: {sorted(set(novo.index) - set(antigo.index))[:10]}")
    comuns = antigo.index.intersection(novo.index)
    mudou = [c for c in comuns if antigo[c] != novo[c]]
    print(f"  descrições diferentes: {len(mudou)} {mudou[:5]}")
    for c in mudou[:3]:
        print(f"    {c}: «{antigo[c]}» → «{novo[c]}»")

    velho = RAW / "Agregados_por_bairros_caracteristicas_domicilio1_BR.zip"
    novo_z = RAW / "Agregados_por_bairros_caracteristicas_domicilio1_BR_20261021.zip"
    a = pd.read_csv(velho, sep=";", encoding="latin-1", dtype=str, keep_default_na=False)
    b = pd.read_csv(novo_z, sep=";", encoding="latin-1", dtype=str, keep_default_na=False)
    print(f"caracteristicas_domicilio1 por bairro: {a.shape} antes e {b.shape} depois")
    print(f"  colunas iguais: {list(a.columns) == list(b.columns)}")
    a_poa = a[a.CD_BAIRRO.str.startswith(POA)].set_index("CD_BAIRRO").sort_index()
    b_poa = b[b.CD_BAIRRO.str.startswith(POA)].set_index("CD_BAIRRO").sort_index()
    if a_poa.index.equals(b_poa.index) and list(a_poa.columns) == list(b_poa.columns):
        dif = (a_poa != b_poa)
        print(f"  valores diferentes em POA: {int(dif.values.sum())} de {dif.size}, "
              f"nas variáveis {list(dif.columns[dif.any()])[:10]}")
    a_all = a.set_index("CD_BAIRRO").sort_index()
    b_all = b.set_index("CD_BAIRRO").sort_index()
    comum = a_all.index.intersection(b_all.index)
    cols = [c for c in a_all.columns if c in b_all.columns]
    dif = a_all.loc[comum, cols] != b_all.loc[comum, cols]
    print(f"  no Brasil: {int(dif.values.sum())} valores diferentes, em {int(dif.any(axis=1).sum())} bairros")


def main() -> None:
    por_tema, ind = censo()
    reg = regioes(por_tema["basico"])
    malha(ind, reg)
    nasc = sinasc(ind)
    previa(nasc, ind, reg)
    republicados()


if __name__ == "__main__":
    main()
