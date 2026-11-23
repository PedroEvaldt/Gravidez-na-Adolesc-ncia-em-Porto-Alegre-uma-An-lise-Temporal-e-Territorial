-- Taxa de fecundidade de 15 a 19 anos na cidade, no triênio 2021–2023 (decisoes.md): média
-- anual dos nascidos vivos de mães de 15 a 19 anos ÷ mulheres de 15 a 19 anos do Censo 2022
-- (V01023, publicado por município) × 1000. Só Porto Alegre: o banco tem o RS inteiro.
CREATE OR REPLACE VIEW vw_taxa_fecundidade_cidade AS
WITH nascidos AS (
    SELECT count(*) AS nascidos_maes_15_19
    FROM vw_nascimento
    WHERE cod_municipio = '4314902' AND ano BETWEEN 2021 AND 2023 AND idade_mae BETWEEN 15 AND 19
), mulheres AS (
    SELECT valor AS mulheres_15_19 FROM censo_municipio WHERE cod_municipio = '4314902' AND cod_variavel = 'V01023'
)
SELECT
    '2021–2023'::text AS trienio,
    n.nascidos_maes_15_19,
    round(n.nascidos_maes_15_19 / 3.0, 2) AS media_anual_nascidos,
    m.mulheres_15_19,
    round(1000 * n.nascidos_maes_15_19 / 3.0 / m.mulheres_15_19, 2) AS taxa_por_mil
FROM nascidos n
CROSS JOIN mulheres m;
