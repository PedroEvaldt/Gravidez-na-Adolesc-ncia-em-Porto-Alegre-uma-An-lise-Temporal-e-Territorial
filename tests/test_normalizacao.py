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
        ("Menino-Deus", "MENINO DEUS"),  # hífen vira espaço
    ],
)
def test_normaliza_variacoes_de_escrita(bruto, esperado):
    """Protege cada tipo de variação já encontrado entre as fontes."""
    assert normalizar_nome(bruto) == esperado


@pytest.mark.parametrize(
    ("fonte_a", "fonte_b"),
    [
        ("CEL. APARICIO BORGES", "Coronel Aparício Borges"),  # shapefile × ObservaPOA e Censo
        ("MONTSERRAT", "Mont'Serrat"),  # shapefile × CSV de população do ObservaPOA
        ("MONTSERRAT", "MontSerrat"),  # shapefile × Censo
        ("MENINO DEUS", "Menino-Deus"),  # shapefile × Censo
        ("VILA  ASSUNÇÃO", "Vila Assunção"),  # shapefile (espaço duplo) × Censo
    ],
)
def test_casos_reais_entre_fontes_casam(fonte_a, fonte_b):
    """Protege os casos reais que não casavam entre o shapefile, o ObservaPOA e o Censo."""
    assert normalizar_nome(fonte_a) == normalizar_nome(fonte_b)


def test_abreviacao_so_como_palavra_inteira():
    """Protege contra trocar "CEL" no meio de outra palavra (CELESTE não vira CORONELESTE)."""
    assert normalizar_nome("Celeste") == "CELESTE"


def test_normalizar_duas_vezes_da_o_mesmo_resultado():
    """Protege a idempotência: um nome já normalizado não muda."""
    nome = normalizar_nome("Cel. Aparício Borges")
    assert normalizar_nome(nome) == nome
