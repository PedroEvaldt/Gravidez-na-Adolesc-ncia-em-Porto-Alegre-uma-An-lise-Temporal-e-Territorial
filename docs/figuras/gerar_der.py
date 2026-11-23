"""Desenha o DER conceitual do banco em SVG, na notação de Heuser (etapa 17; refeito na etapa 41, opção F).

Rode com `uv run python docs/figuras/gerar_der.py`. O PNG do artigo sai do SVG:
`rsvg-convert -z 2 docs/figuras/der_conceitual.svg -o docs/figuras/der_conceitual.png`
(ou exporte pelo Inkscape ou pelo navegador). A explicação está em `docs/modelo.md`.
"""

from dataclasses import dataclass
from html import escape
from math import cos, hypot, radians, sin
from pathlib import Path

SAIDA = Path(__file__).with_name("der_conceitual.svg")
# recorte da área desenhada (x, y, largura, altura), sem a margem vazia de cima
RECORTE = (20, 40, 1980, 1080)
FONTE = "DejaVu Sans, Arial, Helvetica, sans-serif"
CINZA = "#666666"
PONTILHADO = "2,4"  # ligação calculada nas views, sem chave estrangeira

svg: list[str] = []


@dataclass
class Forma:
    x: float
    y: float
    meia_largura: float
    meia_altura: float
    losango: bool = False

    def borda(self, dx: float, dy: float) -> tuple[float, float]:
        """Ponto da borda na direção (dx, dy), saindo do centro."""
        if self.losango:
            t = 1 / (abs(dx) / self.meia_largura + abs(dy) / self.meia_altura)
        else:
            t = min(self.meia_largura / abs(dx) if dx else float("inf"),
                    self.meia_altura / abs(dy) if dy else float("inf"))
        return self.x + t * dx, self.y + t * dy


def texto(x, y, conteudo, tamanho=12, ancora="middle", estilo="", cor="black"):
    linhas = conteudo.split("\n")
    altura = tamanho * 1.2
    y0 = y - altura * (len(linhas) - 1) / 2
    for i, linha in enumerate(linhas):
        svg.append(
            f'<text x="{x:.1f}" y="{y0 + i * altura:.1f}" font-size="{tamanho}" text-anchor="{ancora}" '
            f'dominant-baseline="central" fill="{cor}" {estilo}>{escape(linha)}</text>'
        )


def linha(x1, y1, x2, y2, traco=None, cor="black"):
    tracos = f' stroke-dasharray="{traco}"' if traco else ""
    svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{cor}" '
               f'stroke-width="1.3"{tracos}/>')


def entidade(nome, x, y, largura=160) -> Forma:
    svg.append(f'<rect x="{x - largura / 2:.1f}" y="{y - 23}" width="{largura}" height="46" fill="white" '
               f'stroke="black" stroke-width="1.6"/>')
    texto(x, y, nome, 14, estilo='font-weight="bold"')
    return Forma(x, y, largura / 2, 23)


def relacionamento(nome, x, y, largura=140) -> Forma:
    m, a = largura / 2, 34
    svg.append(f'<polygon points="{x - m},{y} {x},{y - a} {x + m},{y} {x},{y + a}" fill="white" '
               f'stroke="black" stroke-width="1.6"/>')
    texto(x, y, nome, 12, estilo='font-style="italic"')
    return Forma(x, y, m, a, losango=True)


def ligar(ent: Forma, rel: Forma, cardinalidade, lado=1, ancora=None):
    """Linha entre entidade e relacionamento, com a cardinalidade (mín,máx) junto da entidade.

    `lado` escolhe de que lado da linha fica a cardinalidade; `ancora` fixa o ponto de saída
    na borda da entidade, para várias linhas não saírem do mesmo lugar.
    """
    x1, y1 = ancora or ent.borda(rel.x - ent.x, rel.y - ent.y)
    x2, y2 = rel.borda(x1 - rel.x, y1 - rel.y)
    linha(x1, y1, x2, y2)
    dx, dy = x2 - x1, y2 - y1
    n = hypot(dx, dy)
    ux, uy = dx / n, dy / n
    # 24 px ao longo da linha e 13 px para o lado
    cx, cy = x1 + 24 * ux - 13 * lado * uy, y1 + 24 * uy + 13 * lado * ux
    texto(cx, cy, cardinalidade, 12)


def atributo(forma: Forma, nome, angulo, raio=110, identificador=False, rotulo=None):
    """Atributo como pirulito: linha da borda até um círculo, cheio se for identificador.

    O ângulo é em graus, no sentido anti-horário a partir da direita. O rótulo fica à
    esquerda ou à direita do círculo, conforme o lado, ou acima/abaixo se pedido.
    """
    a = radians(angulo)
    cx, cy = forma.x + raio * cos(a), forma.y - raio * sin(a)
    x1, y1 = forma.borda(cx - forma.x, cy - forma.y)
    n = hypot(cx - x1, cy - y1)
    linha(x1, y1, cx - 5 * (cx - x1) / n, cy - 5 * (cy - y1) / n)
    preenchimento = "black" if identificador else "white"
    svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5" fill="{preenchimento}" stroke="black" stroke-width="1.3"/>')
    rotulo = rotulo or ("esquerda" if cos(a) < -1e-9 else "direita" if cos(a) > 1e-9 else "acima")
    x, y, ancora = {
        "esquerda": (cx - 9, cy, "end"),
        "direita": (cx + 9, cy, "start"),
        "acima": (cx, cy - 14, "middle"),
        "abaixo": (cx, cy + 15, "middle"),
    }[rotulo]
    texto(x, y, nome, 12, ancora)


def legenda(x, y):
    svg.append(f'<rect x="{x}" y="{y}" width="330" height="124" fill="white" stroke="{CINZA}" stroke-width="1"/>')
    itens = [
        lambda yy: svg.append(f'<circle cx="{x + 30}" cy="{yy}" r="5" fill="black"/>'),
        lambda yy: svg.append(f'<circle cx="{x + 30}" cy="{yy}" r="5" fill="white" stroke="black" stroke-width="1.3"/>'),
        lambda yy: texto(x + 30, yy, "(mín,máx)", 11),
        lambda yy: linha(x + 12, yy, x + 50, yy, PONTILHADO),
    ]
    descricoes = [
        "atributo identificador",
        "atributo",
        "cardinalidade, junto da entidade",
        "ligação calculada nas views, sem FK",
    ]
    for i, (desenho, descricao) in enumerate(zip(itens, descricoes)):
        yy = y + 22 + i * 26
        desenho(yy)
        texto(x + 70, yy, descricao, 12, "start")


def main():
    # Nascimento no centro, com os atributos em leque por cima
    nascimento = entidade("Nascimento", 700, 470, largura=240)
    for nome, angulo, ident in [
        ("ano", 100, True), ("data de nascimento", 122, False), ("idade da mãe", 144, False),
        ("série escolar da mãe", 166, False),
        ("contador", 80, True), ("consultas de pré-natal", 62, False), ("semanas de gestação", 44, False),
        ("peso ao nascer", 26, False),
    ]:
        atributo(nascimento, nome, angulo, raio=170, identificador=ident)

    # Faixa etária, à esquerda: ligada pela idade da mãe nas views, sem relacionamento gravado
    faixa = entidade("Faixa etária", 300, 470, largura=150)
    for nome, angulo, ident in [("código", 105, True), ("rótulo", 130, False),
                                ("idade mínima", 155, False), ("idade máxima", 180, False)]:
        atributo(faixa, nome, angulo, identificador=ident)
    linha(faixa.x + 75, 470, nascimento.x - 120, 470, PONTILHADO)
    texto((faixa.x + 75 + nascimento.x - 120) / 2, 492, "pela idade da mãe\n(calculada nas views)", 11)

    # Domínios do SINASC, embaixo
    dominios = [
        ("Escolaridade", "escolaridade\nda mãe", 130, 170),
        ("Raça/cor", "raça/cor\nda mãe", 360, 140),
        ("Tipo de parto", "via de\nparto", 590, 150),
    ]
    for i, (nome, rel_nome, x, largura) in enumerate(dominios):
        dominio = entidade(nome, x, 860, largura=largura)
        rel = relacionamento(rel_nome, x, 690, largura=120)
        ligar(nascimento, rel, "(0,n)", lado=-1, ancora=(600 + 60 * i, 493))
        ligar(dominio, rel, "(0,1)", lado=-1)
        atributo(dominio, "código", 235, raio=65, identificador=True)
        atributo(dominio, "descrição", 305, raio=65)

    # Faixa de consultas: como a faixa etária, ligada nas views pelo número de consultas
    consultas = entidade("Faixa de consultas", 850, 860, largura=170)
    linha(790, 493, consultas.x - 10, consultas.y - 23, PONTILHADO)
    texto(800, 665, "pelo nº de consultas\n(calculada nas views)", 11, "end")
    for nome, angulo, ident in [("código", 215, True), ("descrição", 245, False),
                                ("mínimo", 295, False), ("máximo", 325, False)]:
        atributo(consultas, nome, angulo, raio=70, identificador=ident)

    # Território, à direita (opção F): o município liga o nascimento, o Censo e o estabelecimento
    municipio = entidade("Município", 1240, 470, largura=150)
    reside = relacionamento("mãe reside em", 1010, 470, largura=140)
    ligar(nascimento, reside, "(0,n)", lado=-1)
    ligar(municipio, reside, "(1,1)", lado=1)
    for nome, angulo, ident in [("código IBGE", 124, True), ("nome", 146, False), ("contorno", 168, False)]:
        atributo(municipio, nome, angulo, raio=125, identificador=ident)

    regiao = entidade("Região imediata", 1240, 160, largura=170)
    pertence = relacionamento("pertence a", 1240, 315, largura=120)
    ligar(regiao, pertence, "(1,1)", lado=-1)
    ligar(municipio, pertence, "(1,n)", lado=-1)
    for nome, angulo, ident in [("código", 150, True), ("nome", 180, False), ("contorno", 210, False)]:
        atributo(regiao, nome, angulo, raio=105, identificador=ident)

    concentracao = entidade("Concentração urbana", 1760, 160, largura=200)
    parte = relacionamento("faz parte de", 1500, 300, largura=130)
    ligar(concentracao, parte, "(0,1)", lado=-1)
    ligar(municipio, parte, "(1,n)", lado=1, ancora=(1315, 447))
    atributo(concentracao, "código", 25, raio=125, identificador=True)
    atributo(concentracao, "nome", -15, raio=125)

    # Censo 2022: relacionamento N:N com a variável, por município e por bairro, com o valor
    variavel = entidade("Variável do Censo", 1760, 470, largura=180)
    censo = relacionamento("Censo 2022", 1500, 470, largura=130)
    ligar(municipio, censo, "(1,n)", lado=1)
    ligar(variavel, censo, "(1,n)", lado=-1)
    atributo(censo, "valor", 90, raio=75)
    atributo(variavel, "código", 25, raio=115, identificador=True)
    atributo(variavel, "tema", 0, raio=115)
    atributo(variavel, "descrição", -25, raio=115)

    # Bairro e região do OP: contexto social de POA, sem ligação com o nascimento
    bairro = entidade("Bairro (POA)", 1760, 800, largura=160)
    censo_bairro = relacionamento("Censo 2022\npor bairro", 1760, 635, largura=130)
    ligar(variavel, censo_bairro, "(1,n)", lado=1)
    ligar(bairro, censo_bairro, "(1,n)", lado=-1)
    atributo(censo_bairro, "valor", 0, raio=100)
    esta = relacionamento("está em", 1500, 800, largura=110)
    ligar(municipio, esta, "(1,1)", lado=-1, ancora=(1262, 493))
    ligar(bairro, esta, "(0,n)", lado=1)
    for nome, angulo, ident in [("código oficial", 40, True), ("código IBGE", 15, False),
                                ("nome", -10, False), ("contorno", -35, False)]:
        atributo(bairro, nome, angulo, raio=125, identificador=ident)
    regiao_op = entidade("Região do OP", 1760, 1050, largura=160)
    pertence_op = relacionamento("pertence a", 1760, 925, largura=120)
    ligar(regiao_op, pertence_op, "(1,1)", lado=-1)
    ligar(bairro, pertence_op, "(1,n)", lado=-1)
    for nome, angulo, ident in [("número", 20, True), ("nome", 0, False), ("contorno", -20, False)]:
        atributo(regiao_op, nome, angulo, raio=110, identificador=ident)

    # CNES
    estab = entidade("Estabelecimento", 1240, 800, largura=170)
    fica = relacionamento("fica em", 1240, 635, largura=110)
    ligar(municipio, fica, "(0,1)", lado=1)
    ligar(estab, fica, "(0,n)", lado=1)
    nasce = relacionamento("nasce em", 1010, 800, largura=120)
    ligar(nascimento, nasce, "(0,n)", lado=-1, ancora=(820, 488))
    ligar(estab, nasce, "(0,1)", lado=1)
    atributo(estab, "CNES", 235, raio=70, identificador=True)
    atributo(estab, "nome", 305, raio=70)

    legenda(1000, 960)

    corpo = "\n".join(svg)
    SAIDA.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{RECORTE[2]}" height="{RECORTE[3]}" '
        f'viewBox="{" ".join(map(str, RECORTE))}" font-family="{FONTE}">\n'
        f'<rect x="{RECORTE[0]}" y="{RECORTE[1]}" width="{RECORTE[2]}" height="{RECORTE[3]}" fill="white"/>\n'
        f'{corpo}\n</svg>\n',
        encoding="utf-8",
    )
    print("gerado:", SAIDA)


if __name__ == "__main__":
    main()
