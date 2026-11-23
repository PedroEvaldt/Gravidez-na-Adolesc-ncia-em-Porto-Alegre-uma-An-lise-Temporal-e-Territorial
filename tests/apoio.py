"""Território mínimo para os testes que gravam no banco.

Desde a opção F (decisoes.md, 2026-11-23), todo nascimento aponta para um município, e o
bairro aponta para Porto Alegre. Estes INSERTs montam esse mínimo dentro da transação de
cada teste.
"""

# um quadrado de 1 km em UTM 22S, dentro de Porto Alegre
QUADRADO = (
    "ST_GeomFromText('MULTIPOLYGON(((480000 6670000, 481000 6670000, 481000 6671000, "
    "480000 6671000, 480000 6670000)))', 31982)"
)

POA = "4314902"
CANOAS = "4304606"   # na concentração urbana de Porto Alegre
PELOTAS = "4314407"  # fora dela, na concentração urbana de Pelotas

TERRITORIO = [
    f"INSERT INTO regiao_imediata VALUES ('430001', 'Porto Alegre', {QUADRADO})",
    f"INSERT INTO regiao_imediata VALUES ('430003', 'Pelotas', {QUADRADO})",
    "INSERT INTO concentracao_urbana VALUES ('4314902', 'Porto Alegre/RS'), ('4314407', 'Pelotas/RS')",
    f"INSERT INTO municipio VALUES ('{POA}', 'Porto Alegre', '430001', '4314902', {QUADRADO})",
    f"INSERT INTO municipio VALUES ('{CANOAS}', 'Canoas', '430001', '4314902', {QUADRADO})",
    f"INSERT INTO municipio VALUES ('{PELOTAS}', 'Pelotas', '430003', '4314407', {QUADRADO})",
]

REGIAO_OP = f"INSERT INTO regiao_op VALUES (1, 'CENTRO', {QUADRADO})"
BAIRRO = f"INSERT INTO bairro (id_bairro, codigo_ibge, nome, id_regiao_op, geom) VALUES (101, '4314902001', 'ANCHIETA', 1, {QUADRADO})"


def gravar_territorio(conexao, *extras) -> None:
    """Grava o território mínimo (e os comandos extras) na conexão dada."""
    from sqlalchemy import text

    for comando in [*TERRITORIO, *extras]:
        conexao.execute(text(comando))
