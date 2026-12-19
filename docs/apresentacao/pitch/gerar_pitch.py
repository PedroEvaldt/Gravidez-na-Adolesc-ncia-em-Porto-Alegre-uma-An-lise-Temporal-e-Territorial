"""Gera o pitch dos resultados parciais (slides 16:9 em PDF) a partir do banco.

Os números, os gráficos e os mapas saem das views e tabelas do banco carregado,
então o PDF acompanha o banco: se a carga mudar, basta rodar de novo.

    uv run python docs/apresentacao/pitch/gerar_pitch.py

Precisa do banco no ar e carregado (``uv run python -m etl.reconstruir``) e de
um navegador da família Chromium (Chromium, Chrome ou Edge) para imprimir o PDF.
Se nenhum for achado, o script deixa o HTML pronto para imprimir à mão
(Ctrl+P, "Salvar como PDF", margens "Nenhuma"). Para indicar outro navegador,
use a variável de ambiente ``NAVEGADOR`` com o caminho do executável.

O texto dos slides fica em ``modelo.html``; os trechos ``{{chave}}`` são
preenchidos aqui. Desde a opção F (docs/decisoes.md, 2026-11-23), o pitch compara
Porto Alegre com os municípios do RS.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parents[2]
sys.path.insert(0, str(RAIZ))

from sqlalchemy import text  # noqa: E402

from etl.banco import conectar  # noqa: E402

MODELO = PASTA / "modelo.html"
SAIDA_HTML = PASTA / "pitch_resultados_parciais.html"
SAIDA_PDF = PASTA / "pitch_resultados_parciais.pdf"
N_SLIDES = 12

POA = "4314902"
# Referência externa conferida antes de gerar (CLAUDE.md, "Checagens de referência").
SMS_2023_NASCIDOS = 13_663
SMS_2023_PROPORCAO = 6.41

# Tolerância da simplificação dos contornos, em metros (EPSG:31982). No mapa de
# POA (400 px), 1 px vale cerca de 100 m; no do RS (430 px), cerca de 1,8 km.
TOLERANCIA_POA = 15
TOLERANCIA_RS = 300

SUPERFICIE = "#ffffff"
GRADE = "#e3e1da"
TINTA = "#1b1f24"
TINTA_2 = "#4d535c"
APAGADO = "#6b7079"
# séries categóricas, na ordem fixa da paleta validada (skill dataviz)
AZUL, LARANJA, VERDE_AGUA = "#2a78d6", "#eb6834", "#1baf7a"

# mapa dos municípios: proporção de mães de 10–19, rampa de uma cor, do claro ao escuro
LIMITES_PROPORCAO = [7, 9, 11, 13]
RAMPA_PROPORCAO = ["#fde3d6", "#f7b796", "#f08a5c", "#d95926", "#a33d12"]
NAO_ANALISAVEL = "#e9e7e1"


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


def variacao(antes: float, depois: float) -> str:
    """Variação percentual arredondada, com o sinal de menos tipográfico."""
    v = round((float(depois) - float(antes)) / float(antes) * 100)
    return ("−" if v < 0 else "+") + f"{abs(v)}%"


# ---------------------------------------------------------------- consultas


def consultar(engine) -> dict:
    with engine.connect() as c:
        def linhas(sql, **p):
            return c.execute(text(sql), p).mappings().all()

        dados = {
            "proporcao": linhas("SELECT ano, nascidos_vivos, nascidos_maes_10_19, proporcao_10_19 "
                                "FROM vw_proporcao_cidade ORDER BY ano"),
            "grupos": linhas("SELECT ano, ordem_grupo, grupo, proporcao_10_19 FROM vw_proporcao_grupo "
                             "ORDER BY ordem_grupo, ano"),
            "atraso": linhas("SELECT ano, maes_10_19_com_informacao, maes_10_19_em_atraso, pct_atraso_10_19 "
                             "FROM vw_atraso_escolar_cidade ORDER BY ano"),
            "taxa": linhas("SELECT * FROM vw_taxa_fecundidade_cidade")[0],
            "taxa_rs": c.execute(text("SELECT round(1000 * sum(nascidos_maes_15_19) / 3.0 / sum(mulheres_15_19), 2) "
                                      "FROM vw_municipio_trienio")).scalar(),
            "volume": linhas(
                "SELECT (SELECT count(*) FROM nascimento) AS nascimentos, "
                "       (SELECT count(*) FROM nascimento WHERE cod_municipio = :poa) AS nascimentos_poa, "
                "       (SELECT count(*) FROM censo_municipio) + (SELECT count(*) FROM censo_bairro) AS valores_censo, "
                "       (SELECT count(*) FROM variavel_censo) AS variaveis_censo, "
                "       (SELECT count(*) FROM estabelecimento) AS estabelecimentos, "
                "       (SELECT count(*) FROM municipio) AS municipios, "
                "       (SELECT count(*) FROM regiao_imediata) AS regioes_imediatas, "
                "       (SELECT count(*) FROM municipio WHERE cod_concentracao_urbana = :poa) AS grande_poa, "
                "       (SELECT count(*) FROM bairro) AS bairros, "
                "       (SELECT count(*) FROM regiao_op) AS regioes_op", poa=POA)[0],
            "esquema": linhas(
                "SELECT (SELECT count(*) FROM information_schema.tables "
                "         WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
                "           AND table_name <> 'spatial_ref_sys') AS tabelas, "
                "       (SELECT count(*) FROM information_schema.table_constraints "
                "         WHERE table_schema = 'public' AND constraint_type = 'FOREIGN KEY') AS fks, "
                "       (SELECT count(*) FROM information_schema.views "
                "         WHERE table_schema = 'public' AND table_name LIKE 'vw\\_%') AS views")[0],
            "municipios": linhas(
                "SELECT t.cod_municipio, t.municipio, t.nascidos_vivos, t.proporcao_10_19, t.analisavel, "
                "       t.renda_mediana_responsavel AS renda, "
                "       ST_AsSVG(ST_SimplifyPreserveTopology(m.geom, :tol), 0, 0) AS d, "
                "       ST_X(ST_PointOnSurface(m.geom)) AS x, ST_Y(ST_PointOnSurface(m.geom)) AS y "
                "FROM vw_municipio_trienio t JOIN municipio m USING (cod_municipio) ORDER BY t.cod_municipio",
                tol=TOLERANCIA_RS),
            "caixa_rs": tuple(c.execute(text(
                "SELECT ST_XMin(e), ST_YMin(e), ST_XMax(e), ST_YMax(e) "
                "FROM (SELECT ST_Extent(geom)::geometry AS e FROM municipio) s")).one()),
            "correlacao": linhas("SELECT * FROM vw_correlacao_municipio ORDER BY ordem"),
            "perfil": linhas("SELECT ordem_grupo, dimensao, categoria, nascidos FROM vw_perfil_maes_poa"),
            "bairros": linhas(
                "SELECT ST_AsSVG(ST_SimplifyPreserveTopology(geom, :tol), 0, 0) AS d FROM bairro ORDER BY id_bairro",
                tol=TOLERANCIA_POA),
            "regioes_op": c.execute(text(
                "SELECT ST_AsSVG(ST_SimplifyPreserveTopology(geom, :tol), 0, 0) FROM regiao_op ORDER BY id_regiao_op"
            ), {"tol": TOLERANCIA_POA}).scalars().all(),
            "caixa_poa": tuple(c.execute(text(
                "SELECT ST_XMin(e), ST_YMin(e), ST_XMax(e), ST_YMax(e) "
                "FROM (SELECT ST_Extent(geom)::geometry AS e FROM regiao_op) s")).one()),
            "renda_bairros": linhas("SELECT min(renda_mediana_responsavel) AS menor, max(renda_mediana_responsavel) AS maior "
                                    "FROM vw_indicadores_bairro")[0],
        }
    return dados


def contar_testes() -> int:
    """Quantos testes a suíte tem (só coleta, não roda)."""
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"],
        cwd=RAIZ, capture_output=True, text=True,
    )
    achado = re.search(r"(\d+) tests? collected", r.stdout)
    if not achado:
        raise SystemExit("não consegui contar os testes:\n" + r.stdout + r.stderr)
    return int(achado.group(1))


# ---------------------------------------------------------------- gráficos


def eixos(partes, largura, altura, esq, dir_, topo, base, ymax, passo, sufixo="%", casas=0):
    """Grade horizontal e rótulos do eixo y; devolve a função y(v)."""
    alt_util = altura - topo - base

    def y(v):
        return topo + (1 - float(v) / ymax) * alt_util

    v = 0
    while v <= ymax + 1e-9:
        partes.append(f'<line x1="{esq}" x2="{largura - dir_}" y1="{y(v):.1f}" y2="{y(v):.1f}" '
                      f'stroke="{"#c9c6bc" if v == 0 else GRADE}" stroke-width="1"/>')
        partes.append(f'<text x="{esq - 10}" y="{y(v) + 5:.1f}" text-anchor="end" class="eixo">{num(v, casas)}{sufixo}</text>')
        v += passo
    return y


def grafico_linha(anos, valores, *, ymax, passo, rotulos, largura=640, altura=320) -> str:
    """Série anual de uma só medida, em SVG, com rótulo direto no primeiro e no último ponto."""
    esq, dir_, topo, base, folga = 52, 16, 30, 40, 26
    n = len(valores)

    def x(i):
        return esq + folga + i * (largura - esq - dir_ - 2 * folga) / (n - 1)

    partes = [f'<svg class="grafico" viewBox="0 0 {largura} {altura}" width="{largura}" height="{altura}" role="img">']
    y = eixos(partes, largura, altura, esq, dir_, topo, base, ymax, passo)
    for i, ano in enumerate(anos):
        partes.append(f'<text x="{x(i):.1f}" y="{altura - 12}" text-anchor="middle" class="eixo">{ano}</text>')
    pontos = [(x(i), y(v)) for i, v in enumerate(valores)]
    area = (f"M{pontos[0][0]:.1f},{y(0):.1f} " + " ".join(f"L{px:.1f},{py:.1f}" for px, py in pontos)
            + f" L{pontos[-1][0]:.1f},{y(0):.1f} Z")
    partes.append(f'<path d="{area}" fill="{AZUL}" fill-opacity="0.08"/>')
    partes.append(f'<path d="{" ".join(("M" if i == 0 else "L") + f"{px:.1f},{py:.1f}" for i, (px, py) in enumerate(pontos))}" '
                  f'fill="none" stroke="{AZUL}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
    for px, py in pontos:
        partes.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{AZUL}" stroke="{SUPERFICIE}" stroke-width="2"/>')
    for i in rotulos:
        px, py = pontos[i]
        ancora, dx = ("start", -8) if i == 0 else ("end", 8)
        partes.append(f'<text x="{px + dx:.1f}" y="{py - 16:.1f}" text-anchor="{ancora}" class="valor">{pct(valores[i])}</text>')
    partes.append("</svg>")
    return "\n".join(partes)


def afastar(posicoes: list[float], minimo: float) -> list[float]:
    """Separa rótulos verticais que se sobrepõem, mantendo a ordem e o centro do grupo."""
    ordem = sorted(range(len(posicoes)), key=lambda i: posicoes[i])
    novas = [posicoes[i] for i in ordem]
    for _ in range(50):
        mudou = False
        for k in range(1, len(novas)):
            if novas[k] - novas[k - 1] < minimo:
                meio = (novas[k] + novas[k - 1]) / 2
                novas[k - 1], novas[k] = meio - minimo / 2, meio + minimo / 2
                mudou = True
        if not mudou:
            break
    resultado = [0.0] * len(posicoes)
    for k, i in enumerate(ordem):
        resultado[i] = novas[k]
    return resultado


def grafico_series(anos, series, *, ymax, passo, largura=720, altura=380) -> str:
    """Várias séries anuais (até três), com rótulo direto no fim de cada linha.

    series: lista de (nome, valores, cor, destaque). A série em destaque tem linha mais
    grossa e marcadores; as outras ficam mais finas. O texto sai em tinta, e a cor da série
    vai num traço ao lado do rótulo (a cor carrega a identidade, não o texto).
    """
    esq, dir_, topo, base, folga = 52, 210, 24, 40, 20
    n = len(anos)

    def x(i):
        return esq + folga + i * (largura - esq - dir_ - 2 * folga) / (n - 1)

    partes = [f'<svg class="grafico" viewBox="0 0 {largura} {altura}" width="{largura}" height="{altura}" role="img">']
    y = eixos(partes, largura, altura, esq, dir_, topo, base, ymax, passo)
    for i, ano in enumerate(anos):
        partes.append(f'<text x="{x(i):.1f}" y="{altura - 12}" text-anchor="middle" class="eixo">{ano}</text>')
    for nome, valores, cor, destaque in sorted(series, key=lambda s: s[3]):  # o destaque por cima
        pontos = [(x(i), y(v)) for i, v in enumerate(valores)]
        caminho = " ".join(("M" if i == 0 else "L") + f"{px:.1f},{py:.1f}" for i, (px, py) in enumerate(pontos))
        partes.append(f'<path d="{caminho}" fill="none" stroke="{cor}" stroke-width="{3.5 if destaque else 2.5}" '
                      f'stroke-linejoin="round" stroke-linecap="round"/>')
        for px, py in pontos:
            partes.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{5.5 if destaque else 4}" fill="{cor}" '
                          f'stroke="{SUPERFICIE}" stroke-width="2"/>')
    # rótulos no fim das linhas, afastados para não se cobrirem
    xf = x(n - 1) + 14
    ys = afastar([y(s[1][-1]) for s in series], 42)
    for (nome, valores, cor, destaque), yy in zip(series, ys):
        partes.append(f'<line x1="{xf}" x2="{xf + 14}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{cor}" stroke-width="4" stroke-linecap="round"/>')
        partes.append(f'<text x="{xf + 22}" y="{yy - 3:.1f}" class="valor">{pct(valores[-1])}</text>')
        partes.append(f'<text x="{xf + 22}" y="{yy + 14:.1f}" class="nota-grafico">{nome}</text>')
    partes.append("</svg>")
    return "\n".join(partes)


def dispersao(municipios, poa, *, largura=440, altura=318) -> str:
    """Renda mediana (x) × proporção de mães de 10–19 (y), um ponto por município analisável."""
    esq, dir_, topo, base = 46, 14, 14, 46
    xmin, xmax, ymax = 1000, 3200, 25

    def x(v):
        return esq + (float(v) - xmin) / (xmax - xmin) * (largura - esq - dir_)

    partes = [f'<svg class="grafico" viewBox="0 0 {largura} {altura}" width="{largura}" height="{altura}" role="img">']
    y = eixos(partes, largura, altura, esq, dir_, topo, base, ymax, 5)
    for v in (1200, 1800, 2400, 3000):
        partes.append(f'<text x="{x(v):.1f}" y="{altura - base + 22}" text-anchor="middle" class="eixo">R$ {num(v)}</text>')
    partes.append(f'<text x="{(esq + largura - dir_) / 2:.1f}" y="{altura - 4}" text-anchor="middle" class="nota-grafico">'
                  f'renda mediana do responsável (Censo 2022)</text>')
    for m in municipios:
        if m["cod_municipio"] != poa["cod_municipio"]:
            partes.append(f'<circle cx="{x(m["renda"]):.1f}" cy="{y(m["proporcao_10_19"]):.1f}" r="4.5" fill="{AZUL}" '
                          f'fill-opacity="0.55" stroke="{SUPERFICIE}" stroke-width="0.8"/>')
    px, py = x(poa["renda"]), y(poa["proporcao_10_19"])
    partes.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="8" fill="{LARANJA}" stroke="{SUPERFICIE}" stroke-width="2"/>')
    # rótulo acima, alinhado à margem direita, onde não há pontos, com uma linha até POA
    xr, yr = largura - dir_, py - 52
    partes.append(f'<line x1="{px:.1f}" y1="{py - 9:.1f}" x2="{px:.1f}" y2="{yr + 8:.1f}" stroke="{TINTA}" stroke-width="1"/>')
    partes.append(f'<text x="{xr}" y="{yr - 16:.1f}" text-anchor="end" class="valor">Porto Alegre</text>')
    partes.append(f'<text x="{xr}" y="{yr + 2:.1f}" text-anchor="end" class="nota-grafico">{pct(poa["proporcao_10_19"])}</text>')
    partes.append("</svg>")
    return "\n".join(partes)


def barras_perfil(indicadores, *, largura=760, altura=420) -> str:
    """Barras horizontais agrupadas: cada indicador do perfil para as mães de 10–19 e de 20+."""
    rotulo, fim = 300, 70
    linha = (altura - 10) / len(indicadores)
    larg_barra = largura - rotulo - fim

    partes = [f'<svg class="grafico" viewBox="0 0 {largura} {altura}" width="{largura}" height="{altura}" role="img">']
    for i, (nome, adolescentes, adultas) in enumerate(indicadores):
        y0 = 6 + i * linha
        partes.append(f'<text x="{rotulo - 16}" y="{y0 + linha / 2 - 4:.1f}" text-anchor="end" class="rotulo-barra">{nome}</text>')
        for j, (valor, cor) in enumerate([(adolescentes, LARANJA), (adultas, AZUL)]):
            yb = y0 + 12 + j * 28
            w = max(2, float(valor) / 100 * larg_barra)
            partes.append(f'<rect x="{rotulo}" y="{yb:.1f}" width="{w:.1f}" height="23" rx="4" fill="{cor}"/>')
            partes.append(f'<text x="{rotulo + w + 8:.1f}" y="{yb + 17:.1f}" class="{"valor-barra" if j == 0 else "nota-grafico"}">'
                          f'{pct(valor, 1)}</text>')
        if i:
            partes.append(f'<line x1="20" x2="{largura - 10}" y1="{y0 - 1:.1f}" y2="{y0 - 1:.1f}" stroke="{GRADE}"/>')
    partes.append("</svg>")
    return "\n".join(partes)


# ---------------------------------------------------------------- mapas


def caixa_svg(caixa, margem):
    """viewBox do mapa. O ST_AsSVG inverte o y, então o topo é -ymax."""
    xmin, ymin, xmax, ymax = caixa
    return (xmin - margem, -(ymax + margem), (xmax - xmin) + 2 * margem, (ymax - ymin) + 2 * margem)


def mapa_capa(bairros, regioes, caixa, altura=570) -> str:
    vx, vy, vw, vh = caixa_svg(caixa, 400)
    largura = round(altura * vw / vh)
    partes = [f'<svg class="mapa" viewBox="{vx:.0f} {vy:.0f} {vw:.0f} {vh:.0f}" width="{largura}" height="{altura}" aria-hidden="true">',
              '<g fill="#ffffff" fill-opacity="0.04" stroke="#ffffff" stroke-opacity="0.28" stroke-width="0.8" stroke-linejoin="round">']
    partes.extend(f'<path d="{b["d"]}" fill-rule="evenodd"/>' for b in bairros)
    partes.append('</g><g fill="none" stroke="#ffffff" stroke-opacity="0.7" stroke-width="1.4" stroke-linejoin="round">')
    partes.extend(f'<path d="{d}"/>' for d in regioes)
    partes.append("</g></svg>")
    return "\n".join(partes)


def classe(valor, limites) -> int:
    for i, limite in enumerate(limites):
        if float(valor) <= limite:
            return i
    return len(limites)


def mapa_municipios(municipios, caixa, altura=390) -> tuple[str, list]:
    """Municípios do RS pela proporção de mães de 10–19 no triênio; POA com contorno e rótulo.

    O desenho fica em coordenadas do mapa dentro de um <g> escalado, e o rótulo de POA em
    pixels, por fora, para o texto não escalar com o mapa.
    """
    xmin, ymin, xmax, ymax = caixa
    margem = 6000
    escala = altura / ((ymax - ymin) + 2 * margem)
    largura = round(((xmax - xmin) + 2 * margem) * escala)

    def px(x, y):
        return (x - xmin + margem) * escala, (ymax + margem - y) * escala

    # ST_AsSVG dá (x, −y); o pixel é e·(x − xmin + m, ymax + m − y) = e·(x, −y) + (e(m − xmin), e(ymax + m))
    transformacao = f"matrix({escala:.6f},0,0,{escala:.6f},{escala * (margem - xmin):.2f},{escala * (ymax + margem):.2f})"
    contagem = [0] * (len(LIMITES_PROPORCAO) + 1)
    partes = [f'<svg class="mapa" viewBox="0 0 {largura} {altura}" width="{largura}" height="{altura}" role="img">',
              f'<g transform="{transformacao}" stroke="#ffffff" stroke-width="0.4" stroke-linejoin="round">']
    poa = None
    for m in municipios:
        if m["analisavel"]:
            k = classe(m["proporcao_10_19"], LIMITES_PROPORCAO)
            contagem[k] += 1
            cor = RAMPA_PROPORCAO[k]
        else:
            cor = NAO_ANALISAVEL
        partes.append(f'<path d="{m["d"]}" fill="{cor}" fill-rule="evenodd"/>')
        if m["cod_municipio"] == POA:
            poa = m
    partes.append(f'</g><g transform="{transformacao}">'
                  f'<path d="{poa["d"]}" fill="none" stroke="{TINTA}" stroke-width="2.2" fill-rule="evenodd"/></g>')
    cx, cy = px(poa["x"], poa["y"])
    # rótulo à esquerda, um pouco abaixo, sobre um fundo branco para ler sobre o mapa. Um fundo,
    # e não um contorno no texto: texto com contorno vira fonte Type 3 no PDF.
    partes.append(f'<line x1="{cx - 4:.1f}" y1="{cy + 4:.1f}" x2="{cx - 34:.1f}" y2="{cy + 34:.1f}" stroke="{TINTA}" stroke-width="1.2"/>')
    partes.append(f'<rect x="{cx - 144:.1f}" y="{cy + 29:.1f}" width="110" height="21" rx="4" fill="#ffffff" fill-opacity="0.9"/>')
    partes.append(f'<text x="{cx - 38:.1f}" y="{cy + 44:.1f}" text-anchor="end" class="valor">Porto Alegre</text>')
    partes.append("</svg>")
    return "\n".join(partes), contagem


def legenda(itens) -> str:
    linhas = "".join(
        f'<li><span class="amostra" style="background:{cor}"></span>{rotulo}<span class="qtd">{qtd}</span></li>'
        for cor, rotulo, qtd in itens
    )
    return f'<ul class="legenda">{linhas}</ul>'


# ---------------------------------------------------------------- montagem


def perfil(linhas) -> list[tuple[str, float, float]]:
    """Os cinco indicadores do slide de perfil, em % para (10–19, 20 ou mais), das contagens."""
    def parte(dimensao, categorias, grupo):
        da_dimensao = [l for l in linhas if l["dimensao"] == dimensao and l["ordem_grupo"] == grupo]
        total = sum(l["nascidos"] for l in da_dimensao)
        return 100 * sum(l["nascidos"] for l in da_dimensao if l["categoria"] in categorias) / total

    itens = [
        ("Mães pretas ou pardas", "Raça/cor da mãe", {"Preta", "Parda"}),
        ("Sete ou mais consultas de pré-natal", "Consultas de pré-natal", {"Sete ou mais"}),
        ("Parto cesáreo", "Tipo de parto", {"Cesário"}),
        ("Pré-termo (menos de 37 semanas)", "Duração da gestação", {"Pré-termo (menos de 37 semanas)"}),
        ("Baixo peso (menos de 2.500 g)", "Peso ao nascer", {"Baixo peso (menos de 2.500 g)"}),
    ]
    return [(nome, parte(d, c, 1), parte(d, c, 2)) for nome, d, c in itens]


def preencher(dados, n_testes) -> dict:
    p, a, t, vol, esq = dados["proporcao"], dados["atraso"], dados["taxa"], dados["volume"], dados["esquema"]
    por_ano = {linha["ano"]: linha for linha in p}
    anos = [linha["ano"] for linha in p]
    primeiro, ultimo = p[0], p[-1]

    p2023 = por_ano[2023]
    if (p2023["nascidos_vivos"] != SMS_2023_NASCIDOS or float(p2023["proporcao_10_19"]) != SMS_2023_PROPORCAO):
        raise SystemExit("2023 não bate mais com o boletim da SMS: confira a carga antes do pitch.")

    # comparação por grupo
    grupos = {}
    for linha in dados["grupos"]:
        grupos.setdefault((linha["ordem_grupo"], linha["grupo"]), []).append(linha["proporcao_10_19"])
    (g1, v1), (g2, v2), (g3, v3) = sorted(grupos.items())
    series = [(g1[1], v1, AZUL, True), ("Concentração urbana", v2, LARANJA, False), (g3[1], v3, VERDE_AGUA, False)]

    # municípios
    municipios = dados["municipios"]
    analisaveis = [m for m in municipios if m["analisavel"]]
    poa = next(m for m in municipios if m["cod_municipio"] == POA)
    posicao = 1 + sum(1 for m in analisaveis if m["proporcao_10_19"] < poa["proporcao_10_19"])
    mapa, contagem = mapa_municipios(municipios, dados["caixa_rs"])
    rotulos = ["até 7%", "de 7 a 9%", "de 9 a 11%", "de 11 a 13%", "acima de 13%"]
    itens_legenda = [(RAMPA_PROPORCAO[k], rotulos[k], str(contagem[k])) for k in range(5)]
    itens_legenda.append((NAO_ANALISAVEL, "menos de 300 nascimentos", str(len(municipios) - len(analisaveis))))
    corr = {linha["eixo"]: linha for linha in dados["correlacao"]}
    renda = corr["Renda mediana do responsável"]
    alfab = corr["Alfabetizados de 15 anos ou mais (%)"]
    pavim = corr["Moradores em face sem pavimentação (%)"]
    maiores = sorted(analisaveis, key=lambda m: -m["proporcao_10_19"])

    indicadores = perfil(dados["perfil"])

    valores = {
        "n_slides": str(N_SLIDES),
        "ano_inicio": str(anos[0]), "ano_fim": str(anos[-1]),
        # volume e esquema
        "nascimentos": num(vol["nascimentos"]), "nascimentos_poa": num(vol["nascimentos_poa"]),
        "valores_censo_mi": num(vol["valores_censo"] / 1e6, 1), "variaveis_censo": num(vol["variaveis_censo"]),
        "estabelecimentos": num(vol["estabelecimentos"]), "municipios": num(vol["municipios"]),
        "regioes_imediatas": num(vol["regioes_imediatas"]), "grande_poa_sem": num(vol["grande_poa"] - 1),
        "bairros": num(vol["bairros"]), "regioes": num(vol["regioes_op"]),
        "tabelas": num(esq["tabelas"]), "fks": num(esq["fks"]), "views": num(esq["views"]), "testes": num(n_testes),
        "renda_menor": num(dados["renda_bairros"]["menor"]), "renda_maior": num(dados["renda_bairros"]["maior"]),
        # motivação
        "prop_2023": pct(p2023["proporcao_10_19"]),
        # série
        "prop_inicio": pct(primeiro["proporcao_10_19"]), "prop_fim": pct(ultimo["proporcao_10_19"]),
        "adol_inicio": num(primeiro["nascidos_maes_10_19"]), "adol_fim": num(ultimo["nascidos_maes_10_19"]),
        "adol_var": variacao(primeiro["nascidos_maes_10_19"], ultimo["nascidos_maes_10_19"]),
        "grupo2_fim": pct(v2[-1]), "grupo3_fim": pct(v3[-1]),
        "grafico_grupos": grafico_series(anos, series, ymax=14, passo=2),
        # fecundidade e atraso
        "taxa": num(t["taxa_por_mil"], 2), "taxa_rs": num(dados["taxa_rs"], 2), "taxa_trienio": str(t["trienio"]),
        "taxa_media": num(t["media_anual_nascidos"], 0), "taxa_mulheres": num(t["mulheres_15_19"]),
        "atraso_inicio": pct(a[0]["pct_atraso_10_19"]), "atraso_fim": pct(a[-1]["pct_atraso_10_19"]),
        "atraso_fim_n": num(a[-1]["maes_10_19_em_atraso"]), "atraso_fim_base": num(a[-1]["maes_10_19_com_informacao"]),
        "grafico_atraso": grafico_linha([l["ano"] for l in a], [l["pct_atraso_10_19"] for l in a],
                                        ymax=80, passo=20, rotulos=[0, len(a) - 1]),
        # municípios
        "mapa_municipios": mapa, "legenda_municipios": legenda(itens_legenda),
        "analisaveis": num(len(analisaveis)),
        "prop_min": pct(min(m["proporcao_10_19"] for m in analisaveis), 1),
        "prop_max": pct(max(m["proporcao_10_19"] for m in analisaveis), 1),
        "prop_max_nome": maiores[0]["municipio"],
        "poa_trienio": pct(poa["proporcao_10_19"]), "poa_posicao": f"{posicao}ª",
        "dispersao": dispersao(analisaveis, poa),
        "r_renda": sinal(renda["pearson_proporcao"]), "s_renda": sinal(renda["spearman_proporcao"]),
        "r_alfab": sinal(alfab["pearson_proporcao"]), "s_alfab": sinal(alfab["spearman_proporcao"]),
        "r_pavim": sinal(pavim["pearson_proporcao"]),
        # perfil
        "barras_perfil": barras_perfil(indicadores),
        "perfil_raca_a": pct(indicadores[0][1], 1), "perfil_raca_b": pct(indicadores[0][2], 1),
        "perfil_cesarea_a": pct(indicadores[2][1], 1), "perfil_cesarea_b": pct(indicadores[2][2], 1),
        "mapa_capa": mapa_capa(dados["bairros"], dados["regioes_op"], dados["caixa_poa"]),
    }
    return valores


def renderizar(valores: dict) -> str:
    html = MODELO.read_text(encoding="utf-8")
    for chave, valor in valores.items():
        html = html.replace("{{" + chave + "}}", valor)
    sobra = re.findall(r"\{\{(\w+)\}\}", html)
    if sobra:
        raise SystemExit(f"chaves sem valor no modelo: {sorted(set(sobra))}")
    # Não quebrar linha dentro de "10–19" nem entre "R$" e o valor.
    html = re.sub(r"(\d)–(\d)", "\\1\u2060–\u2060\\2", html)
    return html.replace("R$ ", "R$\u00a0")


def achar_navegador() -> str | None:
    if os.environ.get("NAVEGADOR"):
        return os.environ["NAVEGADOR"]
    for nome in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome", "msedge"):
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    candidatos = [
        Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    ]
    return next((str(c) for c in candidatos if c.exists()), None)


def imprimir_pdf(navegador: str) -> None:
    # O virtual-time-budget dá tempo para a fonte web carregar antes de imprimir.
    subprocess.run(
        [navegador, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
         "--virtual-time-budget=15000", f"--print-to-pdf={SAIDA_PDF}", SAIDA_HTML.as_uri()],
        check=True, capture_output=True,
    )


def main() -> None:
    engine = conectar()
    dados = consultar(engine)
    if dados["volume"]["nascimentos"] == 0:
        raise SystemExit("o banco está vazio: rode `uv run python -m etl.reconstruir` antes.")
    valores = preencher(dados, contar_testes())
    SAIDA_HTML.write_text(renderizar(valores), encoding="utf-8")
    print(f"HTML: {SAIDA_HTML.relative_to(RAIZ)}")
    navegador = achar_navegador()
    if navegador is None:
        print("Nenhum Chromium, Chrome ou Edge encontrado: abra o HTML e imprima em PDF "
              "(paisagem, margens 'Nenhuma', com gráficos de fundo).")
        return
    imprimir_pdf(navegador)
    print(f"PDF:  {SAIDA_PDF.relative_to(RAIZ)}")
    # Fonte Type 3 aparece quando a Inter não carrega e entra uma fonte variável no lugar;
    # alguns leitores de PDF mostram essas letras cortadas.
    if b"/Type3" in SAIDA_PDF.read_bytes():
        print("AVISO: o PDF saiu com fonte Type 3 (a Inter carregou?). Confira o PDF em outro leitor.")


if __name__ == "__main__":
    main()
