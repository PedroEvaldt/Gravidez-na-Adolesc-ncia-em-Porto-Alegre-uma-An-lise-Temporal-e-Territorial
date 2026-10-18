import pandas as pd

from etl.validacao.explorar_sinasc import ANOS, COD_POA, ler_ano

# Códigos válidos segundo o dicionário (Estrutura_SINASC_para_CD.pdf, 12/2019).
# O 9 é "ignorado" onde o dicionário diz; RACACORMAE não tem código de ignorado.
CODIGOS = {
    "ESCMAE2010": {"0", "1", "2", "3", "4", "5", "9"},
    "CONSULTAS": {"1", "2", "3", "4", "9"},
    "RACACORMAE": {"1", "2", "3", "4", "5"},
    "PARTO": {"1", "2", "9"},
    "SERIESCMAE": {str(i) for i in range(1, 9)},
    "ESCMAEAGR1": {f"{i:02d}" for i in range(13)},
}
IGNORADO = {"ESCMAE2010": "9", "CONSULTAS": "9", "PARTO": "9", "ESCMAEAGR1": "09"}


def ler_poa() -> pd.DataFrame:
    partes = []
    for ano in ANOS:
        df = ler_ano(ano)
        partes.append(df[df["CODMUNRES"] == COD_POA].assign(ANO=ano))
        print(f"lido: {ano}")
    return pd.concat(partes, ignore_index=True)


def codigos(poa: pd.DataFrame) -> None:
    """Contagem de cada código por ano, marcando o que está fora do dicionário."""
    for var, validos in CODIGOS.items():
        tabela = pd.crosstab(poa[var].replace("", "(vazio)"), poa["ANO"])
        fora = sorted(set(tabela.index) - validos - {"(vazio)"})
        print(f"\n{var} (fora do dicionário: {fora or 'nenhum'}):")
        print(tabela)


def completude(poa: pd.DataFrame) -> None:
    """% vazio e % ignorado das variáveis que a etapa 14 pede."""
    linhas = []
    for var in ["PARTO", "SERIESCMAE", "DTNASCMAE", "ESCMAEAGR1", "ESCMAE2010"]:
        for ano, grupo in poa.groupby("ANO"):
            valores = grupo[var]
            linhas.append({
                "variavel": var,
                "ano": ano,
                "pct_vazio": 100 * (valores == "").mean(),
                "pct_ignorado": 100 * (valores == IGNORADO.get(var, "-")).mean(),
            })
    tabela = pd.DataFrame(linhas)
    for medida in ["pct_vazio", "pct_ignorado"]:
        print(f"\n{medida}:")
        print(tabela.pivot(index="variavel", columns="ano", values=medida).round(2))


def serie_por_nivel(poa: pd.DataFrame) -> None:
    """Em que níveis de escolaridade a série (SERIESCMAE) vem preenchida."""
    print("\nSERIESCMAE × ESCMAE2010 (todos os anos):")
    print(pd.crosstab(poa["SERIESCMAE"].replace("", "(vazio)"), poa["ESCMAE2010"].replace("", "(vazio)")))


def data_nascimento_mae(poa: pd.DataFrame) -> None:
    """DTNASCMAE: a data é válida e a idade calculada bate com IDADEMAE?"""
    nasc_mae = pd.to_datetime(poa["DTNASCMAE"], format="%d%m%Y", errors="coerce")
    nasc_bebe = pd.to_datetime(poa["DTNASC"], format="%d%m%Y", errors="coerce")
    preenchida = poa["DTNASCMAE"] != ""
    print(f"\nDTNASCMAE preenchida: {preenchida.mean():.2%} | "
          f"preenchida mas inválida: {(preenchida & nasc_mae.isna()).sum()}")
    # idade em anos completos na data do parto
    idade = (nasc_bebe.dt.year - nasc_mae.dt.year
             - ((nasc_bebe.dt.month * 100 + nasc_bebe.dt.day) < (nasc_mae.dt.month * 100 + nasc_mae.dt.day)))
    idade_declarada = pd.to_numeric(poa["IDADEMAE"], errors="coerce")
    ok = idade.notna() & idade_declarada.notna()
    diferenca = (idade[ok] - idade_declarada[ok]).astype(int)
    print("idade calculada − IDADEMAE (registros com as duas):")
    print(diferenca.value_counts().sort_index().to_string())


def extremos(poa: pd.DataFrame) -> None:
    """Valores extremos de PESO, CONSPRENAT, IDADEMAE e SEMAGESTAC."""
    num = {v: pd.to_numeric(poa[v], errors="coerce") for v in ["PESO", "CONSPRENAT", "IDADEMAE", "SEMAGESTAC"]}
    peso, sem = num["PESO"], num["SEMAGESTAC"]
    print(f"\nPESO: vazio {peso.isna().sum()} | 0000 ou ≥ 9000 (ignorado no TabNet): {((peso == 0) | (peso >= 9000)).sum()}")
    print(f"PESO < 500 g: {(peso < 500).sum()} | < 300 g: {(peso < 300).sum()} | > 5000 g: {(peso > 5000).sum()}")
    print("menores pesos, com a idade gestacional:")
    menores = poa.assign(peso=peso, semanas=sem).nsmallest(10, "peso")
    print(menores[["ANO", "peso", "semanas", "GESTACAO", "IDADEMAE"]].to_string(index=False))
    print("maiores pesos:")
    print(poa.assign(peso=peso, semanas=sem).nlargest(5, "peso")[["ANO", "peso", "semanas"]].to_string(index=False))

    cons = num["CONSPRENAT"]
    print(f"\nCONSPRENAT: vazio {cons.isna().sum()} | 99: {(cons == 99).sum()} | "
          f"0: {(cons == 0).sum()} | 20–50: {cons.between(20, 50).sum()} | > 50 e ≠ 99: {((cons > 50) & (cons != 99)).sum()}")
    print("distribuição acima de 20:", cons[(cons > 20) & (cons != 99)].value_counts().sort_index().to_dict())
    # CONSULTAS é a versão agrupada de CONSPRENAT: as duas concordam?
    faixa = pd.cut(cons.where(cons != 99), [-1, 0, 3, 6, 50], labels=["1", "2", "3", "4"]).astype(str)
    ambos = cons.notna() & (cons != 99) & poa["CONSULTAS"].isin(["1", "2", "3", "4"])
    print(f"CONSULTAS coerente com CONSPRENAT: {(faixa[ambos] == poa.loc[ambos, 'CONSULTAS']).mean():.2%}")
    print("CONSULTAS quando CONSPRENAT = 99:", poa.loc[cons == 99, "CONSULTAS"].value_counts().to_dict())

    idade = num["IDADEMAE"]
    print(f"\nIDADEMAE: 99 → {(idade == 99).sum()} | < 12 → {(idade < 12).sum()} | > 55 e ≠ 99 → {((idade > 55) & (idade != 99)).sum()}")
    print("idades de 10 a 14:", idade[idade.between(10, 14)].value_counts().sort_index().to_dict())
    print(f"\nSEMAGESTAC: vazio {sem.isna().sum()} | 99: {(sem == 99).sum()} | < 22: {(sem < 22).sum()} | > 44: {((sem > 44) & (sem != 99)).sum()}")


def main() -> None:
    pd.set_option("display.width", 200)
    poa = ler_poa()
    print(f"\nnascimentos de POA, 2017–2024: {len(poa)}")
    codigos(poa)
    completude(poa)
    serie_por_nivel(poa)
    data_nascimento_mae(poa)
    extremos(poa)


if __name__ == "__main__":
    main()
