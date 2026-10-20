import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box
from sqlalchemy import text

from etl import cnes

# dois bairros vizinhos perto do centro de POA, desenhados em graus e convertidos para o SRID do banco
BAIRROS = gpd.GeoDataFrame(
    {"id_bairro": [103, 140], "nome": ["CEL. APARICIO BORGES", "CENTRO HISTÓRICO"]},
    geometry=[box(-51.20, -30.08, -51.18, -30.06), box(-51.24, -30.04, -51.21, -30.02)],
    crs="EPSG:4674",
).to_crs(epsg=31982)


def estabelecimentos(*linhas):
    """Linhas de tbEstabelecimento a partir de (CNES, nome, bairro escrito, CEP, latitude, longitude)."""
    return pd.DataFrame(linhas, columns=["CO_CNES", "NO_FANTASIA", "NO_BAIRRO", "CO_CEP", "NU_LATITUDE", "NU_LONGITUDE"])


def lista(coluna):
    return [None if pd.isna(v) else v for v in coluna]


def test_mais_recente_fica_com_a_primeira_base():
    """Protege a escolha da base: o nome e o bairro vêm da mais recente em que o CNES aparece."""
    nova = estabelecimentos(("1", "NOME NOVO", "", "", "", ""))
    antiga = estabelecimentos(("1", "NOME ANTIGO", "", "", "", ""), ("2", "SÓ NA ANTIGA", "", "", "", ""))
    juntas = cnes.mais_recente([nova, antiga])
    assert dict(zip(juntas["CO_CNES"], juntas["NO_FANTASIA"])) == {"1": "NOME NOVO", "2": "SÓ NA ANTIGA"}


def test_em_poa_pelo_cep():
    """Protege o recorte do endereço: só CEP de 90000-000 a 91999-999 é de Porto Alegre."""
    assert list(cnes.em_poa(pd.Series(["90560910", "91796000", "92000000", "89000000", "9056091", ""]))) == [
        True, True, False, False, False, False,
    ]


def test_bairro_pelo_texto_casa_pelo_nome_normalizado():
    """Protege o texto do CNES, que abrevia e tira o acento; um nome antigo ("CENTRO") não casa."""
    assert lista(cnes.bairro_pelo_texto(pd.Series(["CEL APARICIO BORGES", "Centro Histórico", "CENTRO"]), BAIRROS)) == [
        103, 140, None,
    ]


def test_bairro_pelas_coordenadas_ignora_a_coordenada_padrao():
    """Protege contra o ponto padrão do CNES (-30.033, -51.23), que cairia no Centro Histórico."""
    estab = estabelecimentos(
        ("1", "A", "", "", "-30.03", "-51.22"),     # dentro do Centro Histórico
        ("2", "B", "", "", "-30.033", "-51.23"),    # a coordenada padrão, também dentro dele
        ("3", "C", "", "", "", ""),                 # sem coordenada
        ("4", "D", "", "", "-30,07", "-51,19"),     # vírgula decimal, dentro do Cel. Aparício Borges
        ("5", "E", "", "", "-29.70", "-51.10"),     # fora dos bairros
    )
    assert lista(cnes.bairro_pelas_coordenadas(estab, BAIRROS)) == [140, None, None, 103, None]


def test_preparar_aplica_a_regra_da_decisao():
    """Protege a regra de 2026-10-20: texto primeiro, coordenadas de reserva, e sem bairro fora de POA."""
    estab = estabelecimentos(
        ("0000001", "TEXTO VENCE", "CEL APARICIO BORGES", "91710330", "-30.03", "-51.22"),
        ("0000002", "TEXTO ANTIGO", "CENTRO", "90020090", "-30.03", "-51.22"),
        ("0000003", "FORA DE POA", "CENTRO HISTORICO", "95000000", "-30.03", "-51.22"),
        ("0000004", "NÃO CITADO", "CENTRO HISTORICO", "90020090", "", ""),
    )
    linhas = cnes.preparar(estab, {"0000001", "0000002", "0000003"}, BAIRROS)
    assert list(zip(linhas["cnes"], linhas["nome"], lista(linhas["id_bairro"]))) == [
        ("0000001", "TEXTO VENCE", 103), ("0000002", "TEXTO ANTIGO", 140), ("0000003", "FORA DE POA", None),
    ]


def test_preparar_deixa_de_fora_o_citado_que_nao_existe():
    """Protege a decisão de 2026-10-20: o código inexistente não vira um estabelecimento inventado."""
    linhas = cnes.preparar(estabelecimentos(("0000001", "A", "", "", "", "")), {"0000001", "0000009"}, BAIRROS)
    assert list(linhas["cnes"]) == ["0000001"]


@pytest.mark.banco
def test_gravar_duas_vezes_da_o_mesmo_banco(banco_carga):
    """Protege a idempotência e o NULL do bairro, que não pode virar NaN no INSERT."""
    linhas = pd.DataFrame({"cnes": ["2237571", "2232081"], "nome": ["HOSPITAL A", "HOSPITAL B"],
                           "id_bairro": pd.array([None, None], dtype="Int64")})
    cnes.gravar(banco_carga, linhas)
    cnes.gravar(banco_carga, linhas)
    with banco_carga.connect() as conexao:
        assert conexao.execute(text("SELECT * FROM estabelecimento ORDER BY cnes")).all() == [
            ("2232081", "HOSPITAL B", None), ("2237571", "HOSPITAL A", None),
        ]
