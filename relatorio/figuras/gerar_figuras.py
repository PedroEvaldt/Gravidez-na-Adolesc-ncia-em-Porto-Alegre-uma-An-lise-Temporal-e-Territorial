"""Gera as figuras do relatório final (PDF vetorial) a partir do banco.

Os gráficos e os mapas saem das views e das tabelas do banco carregado, sem
nenhum cálculo de indicador aqui: o script só desenha o que as views devolvem.
Se a carga mudar, basta rodar de novo e recompilar o relatório.

    uv run --group relatorio python relatorio/figuras/gerar_figuras.py

Precisa do banco no ar e carregado (``uv run python -m etl.reconstruir``). No fim,
imprime os números que o texto do relatório cita, para conferência.
"""

from __future__ import annotations

import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parents[1]
sys.path.insert(0, str(RAIZ))

import geopandas as gpd  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
from sqlalchemy import text  # noqa: E402

from etl.banco import conectar  # noqa: E402

POA = "4314902"
# Referência externa conferida antes de gerar (CLAUDE.md, "Checagens de referência").
SMS_2023_NASCIDOS = 13_663
SMS_2023_PROPORCAO = 6.41

# Tolerância da simplificação dos contornos, em metros (EPSG:31982).
TOLERANCIA_RS = 300
TOLERANCIA_POA = 15

# Mesma paleta do pitch (gerar_pitch.py), validada pela skill dataviz.
TINTA = "#1b1f24"
TINTA_2 = "#4d535c"
GRADE = "#e3e1da"
AZUL, LARANJA, VERDE_AGUA = "#2a78d6", "#eb6834", "#1baf7a"
LIMITES_PROPORCAO = [7, 9, 11, 13]
RAMPA_PROPORCAO = ["#fde3d6", "#f7b796", "#f08a5c", "#d95926", "#a33d12"]
RAMPA_AZUL = ["#dbe9f8", "#a9c9ee", "#6fa3e0", "#3a7bd0", "#1f4f94"]
NAO_ANALISAVEL = "#e9e7e1"

# Largura do texto do template SBC (A4, 3 cm de margem de cada lado), em polegadas.
LARGURA = 5.9

plt.rcParams.update({
    # Liberation Serif tem as métricas da Times, a fonte do template; TrueType embutida (tipo 42)
    "font.family": "serif",
    "font.serif": ["Liberation Serif", "Nimbus Roman", "TeX Gyre Termes", "DejaVu Serif"],
    "font.size": 8.5,
    "pdf.fonttype": 42,
    "axes.edgecolor": TINTA_2,
    "axes.labelcolor": TINTA,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": TINTA_2,
    "ytick.color": TINTA_2,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "legend.frameon": False,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
})


# ---------------------------------------------------------------- formatação


def num(valor: float, casas: int = 0) -> str:
    """Número no formato brasileiro: 122.621 e 11,83."""
    texto = f"{float(valor):,.{casas}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def pct(valor: float, casas: int = 2) -> str:
    return num(valor, casas) + "%"


def sinal(valor: float, casas: int = 2) -> str:
    """Correlação com sinal tipográfico: −0,66 e +0,40."""
    return ("−" if valor < 0 else "+") + num(abs(float(valor)), casas)


EIXO_PCT = FuncFormatter(lambda v, _: f"{num(v)}%")
EIXO_REAIS = FuncFormatter(lambda v, _: f"R$ {num(v)}")


def grade_horizontal(ax) -> None:
    ax.grid(axis="y", color=GRADE, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5)


def afastar(posicoes: list[float], minimo: float) -> list[float]:
    """Afasta rótulos verticais que ficariam colados, mantendo a ordem."""
    ordem = sorted(range(len(posicoes)), key=lambda i: posicoes[i])
    novas = list(posicoes)
    for anterior, atual in zip(ordem, ordem[1:]):
        if novas[atual] - novas[anterior] < minimo:
            novas[atual] = novas[anterior] + minimo
    return novas


# ---------------------------------------------------------------- consultas


def consultar(engine) -> dict:
    with engine.connect() as c:
        def linhas(sql, **p):
            return c.execute(text(sql), p).mappings().all()

        dados = {
            "proporcao": linhas("SELECT * FROM vw_proporcao_cidade ORDER BY ano"),
            "grupos": linhas("SELECT ano, ordem_grupo, grupo, nascidos_vivos, nascidos_maes_10_19, proporcao_10_19 "
                             "FROM vw_proporcao_grupo ORDER BY ordem_grupo, ano"),
            "atraso": linhas("SELECT * FROM vw_atraso_escolar_cidade ORDER BY ano"),
            "taxa": linhas("SELECT * FROM vw_taxa_fecundidade_cidade")[0],
            "taxa_rs": c.execute(text("SELECT round(1000 * sum(nascidos_maes_15_19) / 3.0 / sum(mulheres_15_19), 2) "
                                      "FROM vw_municipio_trienio")).scalar(),
            "trienio": linhas("SELECT cod_municipio, municipio, nascidos_vivos, proporcao_10_19, taxa_por_mil, "
                              "analisavel, renda_mediana_responsavel AS renda, pct_alfabetizados_15_mais AS alfab "
                              "FROM vw_municipio_trienio"),
            "correlacao": linhas("SELECT * FROM vw_correlacao_municipio ORDER BY ordem"),
            "perfil": linhas("SELECT ordem_grupo, dimensao, categoria, nascidos FROM vw_perfil_maes_poa"),
            "volume": linhas(
                "SELECT (SELECT count(*) FROM nascimento) AS nascimentos, "
                "       (SELECT count(*) FROM nascimento WHERE cod_municipio = :poa) AS nascimentos_poa, "
                "       (SELECT count(*) FROM censo_municipio) AS censo_municipio, "
                "       (SELECT count(*) FROM censo_bairro) AS censo_bairro, "
                "       (SELECT count(*) FROM variavel_censo) AS variaveis_censo, "
                "       (SELECT count(*) FROM estabelecimento) AS estabelecimentos, "
                "       (SELECT count(*) FROM municipio) AS municipios",
                poa=POA)[0],
            "esquema": linhas(
                "SELECT (SELECT count(*) FROM information_schema.tables "
                "        WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
                "          AND table_name <> 'spatial_ref_sys') AS tabelas, "
                "       (SELECT count(*) FROM information_schema.table_constraints "
                "        WHERE table_schema = 'public' AND constraint_type = 'FOREIGN KEY') AS fks, "
                "       (SELECT count(*) FROM information_schema.views "
                "        WHERE table_schema = 'public' AND table_name LIKE 'vw\\_%') AS views")[0],
            "bairros_resumo": linhas("SELECT min(renda_mediana_responsavel) AS renda_min, "
                                     "max(renda_mediana_responsavel) AS renda_max, max(pct_favela) AS favela_max, "
                                     "count(*) FILTER (WHERE pct_favela > 0) AS com_favela, count(*) AS bairros "
                                     "FROM vw_indicadores_bairro")[0],
        }
    dados["mapa_rs"] = gpd.read_postgis(
        text("SELECT m.cod_municipio, ST_SimplifyPreserveTopology(m.geom, :tol) AS geom, "
             "       t.proporcao_10_19, t.analisavel "
             "FROM municipio m JOIN vw_municipio_trienio t USING (cod_municipio)"),
        engine, geom_col="geom", params={"tol": TOLERANCIA_RS})
    dados["mapa_bairros"] = gpd.read_postgis(
        text("SELECT b.id_bairro, ST_SimplifyPreserveTopology(b.geom, :tol) AS geom, "
             "       i.renda_mediana_responsavel AS renda, i.pct_favela "
             "FROM bairro b JOIN vw_indicadores_bairro i USING (id_bairro)"),
        engine, geom_col="geom", params={"tol": TOLERANCIA_POA})
    dados["mapa_regioes_op"] = gpd.read_postgis(
        text("SELECT id_regiao_op, ST_SimplifyPreserveTopology(geom, :tol) AS geom FROM regiao_op"),
        engine, geom_col="geom", params={"tol": TOLERANCIA_POA})
    return dados


# ---------------------------------------------------------------- figuras


def figura_series(dados) -> None:
    """(a) Proporção de mães de 10–19 nos três grupos; (b) atraso escolar das mães de 10–19 de POA."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(LARGURA, 2.35), gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.42})

    series = {}
    for linha in dados["grupos"]:
        series.setdefault(linha["ordem_grupo"], []).append((linha["ano"], float(linha["proporcao_10_19"])))
    estilos = {1: ("Porto Alegre", AZUL, "o"), 2: ("Concentração urbana (sem POA)", LARANJA, "s"),
               3: ("Resto do RS", VERDE_AGUA, "^")}
    finais = []
    for ordem, pontos in sorted(series.items()):
        nome, cor, marca = estilos[ordem]
        anos, valores = zip(*pontos)
        a.plot(anos, valores, color=cor, linewidth=1.6, marker=marca, markersize=3.6,
               markeredgecolor="white", markeredgewidth=0.5, label=nome, zorder=3)
        finais.append((anos[-1], valores[-1]))
    # rótulo direto só no último ano (os de 2017 estão no texto), afastados se colarem
    for (x, valor), y in zip(finais, afastar([v for _, v in finais], 1.0)):
        a.text(x + 0.25, y, pct(valor), ha="left", va="center", fontsize=7.2, color=TINTA)
    a.set_xlim(2016.6, 2025.4)
    a.set_ylim(0, 15)
    a.set_yticks(range(0, 15, 3))
    a.set_xticks(range(2017, 2025))
    a.tick_params(axis="x", labelsize=7)
    a.yaxis.set_major_formatter(EIXO_PCT)
    grade_horizontal(a)
    a.set_title("(a) Nascidos vivos de mães de 10–19 anos", fontsize=8.5, loc="left", color=TINTA)
    a.legend(loc="lower left", fontsize=7, handlelength=1.8, borderaxespad=0.2)

    anos = [l["ano"] for l in dados["atraso"]]
    valores = [float(l["pct_atraso_10_19"]) for l in dados["atraso"]]
    b.plot(anos, valores, color=AZUL, linewidth=1.6, marker="o", markersize=3.6,
           markeredgecolor="white", markeredgewidth=0.5, zorder=3)
    b.text(anos[0], valores[0] + 4.5, pct(valores[0]), ha="left", va="bottom", fontsize=7.2, color=TINTA)
    b.text(anos[-1] + 0.25, valores[-1], pct(valores[-1]), ha="left", va="center", fontsize=7.2, color=TINTA)
    b.set_ylim(0, 80)
    b.set_yticks(range(0, 81, 20))
    b.set_xlim(2016.6, 2025.6)
    b.set_xticks(range(2017, 2025, 2))
    b.yaxis.set_major_formatter(EIXO_PCT)
    grade_horizontal(b)
    b.set_title("(b) Mães de 10–19 anos com atraso escolar (POA)", fontsize=8.5, loc="left", color=TINTA)

    fig.savefig(PASTA / "series.pdf")
    plt.close(fig)


def classe(valor, limites) -> int:
    for i, limite in enumerate(limites):
        if float(valor) <= limite:
            return i
    return len(limites)


def figura_municipios(dados) -> None:
    """(a) Mapa dos municípios pela proporção no triênio; (b) proporção × renda mediana."""
    fig = plt.figure(figsize=(LARGURA, 2.9))
    a = fig.add_axes([0.0, 0.0, 0.5, 0.9])
    b = fig.add_axes([0.6, 0.13, 0.39, 0.74])

    mapa = dados["mapa_rs"].copy()
    mapa["cor"] = [RAMPA_PROPORCAO[classe(p, LIMITES_PROPORCAO)] if ok else NAO_ANALISAVEL
                   for p, ok in zip(mapa["proporcao_10_19"], mapa["analisavel"])]
    mapa.plot(ax=a, color=mapa["cor"], edgecolor="white", linewidth=0.15)
    poa = mapa[mapa["cod_municipio"] == POA]
    poa.plot(ax=a, facecolor="none", edgecolor=TINTA, linewidth=1.0)
    cx, cy = poa.geometry.iloc[0].representative_point().coords[0]
    a.annotate("Porto Alegre", xy=(cx, cy), xytext=(cx + 60_000, cy - 140_000), fontsize=7.5, color=TINTA,
               ha="left", arrowprops={"arrowstyle": "-", "color": TINTA, "linewidth": 0.6},
               bbox={"boxstyle": "round,pad=0.15", "facecolor": "white", "edgecolor": "none", "alpha": 0.9})
    a.set_axis_off()
    a.set_title("(a) Proporção no triênio 2021–2023", fontsize=8.5, loc="left", color=TINTA)

    analisaveis = mapa[mapa["analisavel"]]
    contagem = [sum(1 for p in analisaveis["proporcao_10_19"] if classe(p, LIMITES_PROPORCAO) == k) for k in range(5)]
    rotulos = ["até 7%", "7 a 9%", "9 a 11%", "11 a 13%", "acima de 13%"]
    itens = [Patch(facecolor=RAMPA_PROPORCAO[k], edgecolor="none", label=f"{rotulos[k]} ({contagem[k]})") for k in range(5)]
    itens.append(Patch(facecolor=NAO_ANALISAVEL, edgecolor="none",
                       label=f"< 300 nascimentos ({len(mapa) - len(analisaveis)})"))
    a.legend(handles=itens, loc="lower left", fontsize=6.6, handlelength=1.1, handleheight=0.9,
             borderaxespad=0, bbox_to_anchor=(0.0, 0.0))

    pontos = [m for m in dados["trienio"] if m["analisavel"]]
    outros = [m for m in pontos if m["cod_municipio"] != POA]
    capital = next(m for m in pontos if m["cod_municipio"] == POA)
    b.scatter([float(m["renda"]) for m in outros], [float(m["proporcao_10_19"]) for m in outros],
              s=11, color=AZUL, alpha=0.55, edgecolors="white", linewidths=0.4, zorder=3)
    b.scatter([float(capital["renda"])], [float(capital["proporcao_10_19"])], s=34, color=LARANJA,
              edgecolors="white", linewidths=0.9, zorder=4, marker="D")
    b.annotate(f"Porto Alegre\n{pct(capital['proporcao_10_19'])}",
               xy=(float(capital["renda"]), float(capital["proporcao_10_19"])),
               xytext=(float(capital["renda"]) - 80, 18.5), ha="right", fontsize=7.2, color=TINTA,
               arrowprops={"arrowstyle": "-", "color": TINTA, "linewidth": 0.6})
    renda = next(l for l in dados["correlacao"] if l["eixo"] == "Renda mediana do responsável")
    b.text(0.98, 0.98, f"Pearson {sinal(renda['pearson_proporcao'])}\nSpearman {sinal(renda['spearman_proporcao'])}",
           transform=b.transAxes, ha="right", va="top", fontsize=7.2, color=TINTA_2)
    b.set_xlim(1100, 3150)
    b.set_ylim(0, 25)
    b.set_xticks([1200, 1800, 2400, 3000])
    b.xaxis.set_major_formatter(EIXO_REAIS)
    b.yaxis.set_major_formatter(EIXO_PCT)
    b.set_xlabel("Renda mediana do responsável (Censo 2022)", fontsize=7.5)
    grade_horizontal(b)
    b.set_title(f"(b) {len(pontos)} municípios com 300+ nascimentos", fontsize=8.5, loc="left", color=TINTA)

    fig.savefig(PASTA / "municipios.pdf")
    plt.close(fig)


def perfil(linhas) -> list[tuple[str, float, float]]:
    """Indicadores do perfil, em % para (10–19, 20 ou mais), a partir das contagens da view."""
    def parte(dimensao, categorias, grupo):
        da_dimensao = [l for l in linhas if l["dimensao"] == dimensao and l["ordem_grupo"] == grupo]
        total = sum(l["nascidos"] for l in da_dimensao)
        return 100 * sum(l["nascidos"] for l in da_dimensao if l["categoria"] in categorias) / total

    itens = [
        ("Mães pretas ou pardas", "Raça/cor da mãe", {"Preta", "Parda"}),
        ("Sete ou mais consultas de pré-natal", "Consultas de pré-natal", {"Sete ou mais"}),
        ("Parto cesáreo", "Tipo de parto", {"Cesário"}),
        ("Pré-termo (< 37 semanas)", "Duração da gestação", {"Pré-termo (menos de 37 semanas)"}),
        ("Baixo peso ao nascer (< 2.500 g)", "Peso ao nascer", {"Baixo peso (menos de 2.500 g)"}),
    ]
    return [(nome, parte(d, c, 1), parte(d, c, 2)) for nome, d, c in itens]


def figura_perfil(indicadores) -> None:
    """Barras horizontais pareadas: cada indicador para as mães de 10–19 e de 20 anos ou mais."""
    fig, ax = plt.subplots(figsize=(LARGURA, 2.3))
    altura = 0.36
    for i, (nome, adolescentes, adultas) in enumerate(indicadores):
        y = len(indicadores) - 1 - i
        for valor, cor, deslocamento, rotulo in ((adolescentes, LARANJA, altura / 2, "Mães de 10–19 anos"),
                                                 (adultas, AZUL, -altura / 2, "Mães de 20 anos ou mais")):
            ax.barh(y + deslocamento, valor, height=altura - 0.04, color=cor, label=rotulo if i == 0 else None)
            ax.text(valor + 1, y + deslocamento, pct(valor, 1), va="center", fontsize=7.2, color=TINTA)
    ax.set_yticks(range(len(indicadores)))
    ax.set_yticklabels([nome for nome, *_ in reversed(indicadores)], fontsize=8)
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(EIXO_PCT)
    ax.grid(axis="x", color=GRADE, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.legend(loc="lower right", fontsize=7.2, ncols=1, borderaxespad=0.2)
    fig.savefig(PASTA / "perfil.pdf")
    plt.close(fig)


def figura_bairros(dados) -> None:
    """Contexto de POA: (a) renda mediana e (b) população em favelas, por bairro, com as regiões do OP."""
    # cada mapa com a legenda à direita, fora do desenho, no espaço que o contorno estreito de POA deixa
    fig = plt.figure(figsize=(LARGURA, 2.9))
    a = fig.add_axes([0.0, 0.0, 0.31, 0.9])
    b = fig.add_axes([0.5, 0.0, 0.31, 0.9])
    bairros = dados["mapa_bairros"]
    regioes = dados["mapa_regioes_op"]

    def desenhar(ax, coluna, limites, rotulos, titulo):
        cores = [RAMPA_AZUL[classe(v, limites)] if v is not None and v == v else NAO_ANALISAVEL
                 for v in bairros[coluna]]
        bairros.plot(ax=ax, color=cores, edgecolor="white", linewidth=0.3)
        regioes.plot(ax=ax, facecolor="none", edgecolor=TINTA_2, linewidth=0.55)
        contagem = [sum(1 for v in bairros[coluna] if v == v and classe(v, limites) == k) for k in range(5)]
        itens = [Patch(facecolor=RAMPA_AZUL[k], edgecolor="none", label=f"{rotulos[k]} ({contagem[k]})")
                 for k in range(5)]
        ax.legend(handles=itens, loc="lower left", bbox_to_anchor=(0.92, 0.0), fontsize=6.6,
                  handlelength=1.1, handleheight=0.9, borderaxespad=0)
        ax.set_axis_off()
        ax.set_title(titulo, fontsize=8.5, loc="left", color=TINTA)

    desenhar(a, "renda", [1500, 2500, 4000, 7000],
             ["até R$ 1.500", "R$ 1.501 a 2.500", "R$ 2.501 a 4.000", "R$ 4.001 a 7.000", "acima de R$ 7.000"],
             "(a) Renda mediana do responsável")
    desenhar(b, "pct_favela", [0, 5, 15, 30],
             ["nenhuma", "até 5%", "5 a 15%", "15 a 30%", "acima de 30%"],
             "(b) População em favelas")
    fig.savefig(PASTA / "bairros.pdf")
    plt.close(fig)


# ---------------------------------------------------------------- conferência


def resumo(dados, indicadores) -> None:
    """Imprime os números que o texto cita, para conferir o .tex à mão."""
    p = {l["ano"]: l for l in dados["proporcao"]}
    if p[2023]["nascidos_vivos"] != SMS_2023_NASCIDOS or float(p[2023]["proporcao_10_19"]) != SMS_2023_PROPORCAO:
        raise SystemExit("2023 não bate mais com o boletim da SMS: confira a carga antes do relatório.")
    print("volume:", dict(dados["volume"]))
    print("esquema:", dict(dados["esquema"]))
    print("bairros:", dict(dados["bairros_resumo"]))
    print("\nPOA por ano (nascidos, 10-19, 10-14, prop 10-19, prop 10-14, prop 15-19):")
    for l in dados["proporcao"]:
        print(f"  {l['ano']}: {l['nascidos_vivos']} {l['nascidos_maes_10_19']} {l['nascidos_maes_10_14']} "
              f"{l['proporcao_10_19']} {l['proporcao_10_14']} {l['proporcao_15_19']}")
    print("\ngrupos (ano, grupo, prop):")
    for l in dados["grupos"]:
        print(f"  {l['ano']} {l['ordem_grupo']} {l['nascidos_vivos']} {l['proporcao_10_19']}")
    print("\natraso:")
    for l in dados["atraso"]:
        print(f"  {l['ano']}: {l['maes_10_19_em_atraso']}/{l['maes_10_19_com_informacao']} = {l['pct_atraso_10_19']}"
              f" (10-14 {l['pct_atraso_10_14']}, 15-19 {l['pct_atraso_15_19']}, sem info {l['maes_10_19_sem_informacao']})")
    print("\ntaxa POA:", dict(dados["taxa"]), "| taxa RS:", dados["taxa_rs"])
    analisaveis = [m for m in dados["trienio"] if m["analisavel"]]
    poa = next(m for m in analisaveis if m["cod_municipio"] == POA)
    posicao = 1 + sum(1 for m in analisaveis if m["proporcao_10_19"] < poa["proporcao_10_19"])
    total = sum(m["nascidos_vivos"] for m in dados["trienio"])
    print(f"\nanalisáveis: {len(analisaveis)}, com {sum(m['nascidos_vivos'] for m in analisaveis)} de {total} nascimentos;"
          f" POA {poa['proporcao_10_19']} ({posicao}ª menor), taxa {poa['taxa_por_mil']}")
    extremos = sorted(analisaveis, key=lambda m: m["proporcao_10_19"])
    print("menores:", [(m["municipio"], m["proporcao_10_19"]) for m in extremos[:3]])
    print("maiores:", [(m["municipio"], m["proporcao_10_19"]) for m in extremos[-3:]])
    print("\ncorrelação:")
    for l in dados["correlacao"]:
        print(f"  {l['eixo']}: n={l['municipios']} prop {l['pearson_proporcao']}/{l['spearman_proporcao']}"
              f" taxa {l['pearson_taxa']}/{l['spearman_taxa']}")
    print("\nperfil (10-19, 20+):")
    for nome, adol, adul in indicadores:
        print(f"  {nome}: {adol:.1f} {adul:.1f}")


def main() -> None:
    engine = conectar()
    dados = consultar(engine)
    if dados["volume"]["nascimentos"] == 0:
        raise SystemExit("o banco está vazio: rode `uv run python -m etl.reconstruir` antes.")
    indicadores = perfil(dados["perfil"])
    figura_series(dados)
    figura_municipios(dados)
    figura_perfil(indicadores)
    figura_bairros(dados)
    resumo(dados, indicadores)


if __name__ == "__main__":
    main()
