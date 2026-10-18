import pytest

from etl.normalizacao import normalizar_nome


@pytest.mark.parametrize(
    ("bruto", "esperado"),
    [
        ("Mário Quintana", "MARIO QUINTANA"),  # acento e minúscula
        ("Conceição", "CONCEICAO"),  # cedilha e til
        ("  Lomba  do   Pinheiro ", "LOMBA DO PINHEIRO"),  # espaços nas pontas e repetidos
        ("Mont'Serrat", "MONTSERRAT"),  # apóstrofo some sem separar a palavra
        ("CEL. APARÍCIO BORGES", "CORONEL APARICIO BORGES"),  # abreviação com ponto
        ("Vila São José", "VILA SAO JOSE"),
    ],
)
def test_normaliza_variacoes_de_escrita(bruto, esperado):
    """Protege cada tipo de variação já encontrado entre as fontes."""
    assert normalizar_nome(bruto) == esperado


@pytest.mark.parametrize(
    ("fonte_a", "fonte_b"),
    [
        ("CEL. APARÍCIO BORGES", "Coronel Aparício Borges"),  # shapefile × CSV de população
        ("MONTSERRAT", "Mont'Serrat"),  # shapefile × CSV de população
    ],
)
def test_casos_reais_entre_fontes_casam(fonte_a, fonte_b):
    """Protege os dois casos reais que não casavam entre o shapefile e o CSV do ObservaPOA."""
    assert normalizar_nome(fonte_a) == normalizar_nome(fonte_b)


def test_abreviacao_so_como_palavra_inteira():
    """Protege contra trocar "CEL" no meio de outra palavra (CELESTE não vira CORONELESTE)."""
    assert normalizar_nome("Celeste") == "CELESTE"


def test_normalizar_duas_vezes_da_o_mesmo_resultado():
    """Protege a idempotência: um nome já normalizado não muda."""
    nome = normalizar_nome("Cel. Aparício Borges")
    assert normalizar_nome(nome) == nome
