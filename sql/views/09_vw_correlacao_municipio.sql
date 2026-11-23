-- Correlação, entre os municípios analisáveis (300 ou mais nascimentos no triênio 2021–2023),
-- da proporção de mães de 10–19 e da taxa de fecundidade de 15–19 com cada eixo social
-- (opção F, decisoes.md, 2026-11-23). As favelas ficam de fora: entre municípios elas medem o
-- porte urbano, e não a vulnerabilidade (decisoes.md, 2026-11-23).
-- Pearson mede a relação linear; Spearman, a de ordem, e resiste a valores extremos. O Spearman
-- é o Pearson dos postos, com a média dos postos nos empates (a renda mediana tem muitos).
CREATE OR REPLACE VIEW vw_correlacao_municipio AS
WITH eixos AS (
    SELECT m.cod_municipio, m.proporcao_10_19, m.taxa_por_mil, e.ordem, e.eixo, e.valor
    FROM vw_municipio_trienio m
    CROSS JOIN LATERAL (VALUES
        (1, 'Renda mediana do responsável', m.renda_mediana_responsavel),
        (2, 'Renda média do responsável', m.renda_media_responsavel),
        (3, 'Alfabetizados de 15 anos ou mais (%)', m.pct_alfabetizados_15_mais),
        (4, 'Moradores em face sem pavimentação (%)', m.pct_sem_pavimentacao),
        (5, 'Moradores em face sem bueiro (%)', m.pct_sem_bueiro),
        (6, 'Moradores em face sem iluminação (%)', m.pct_sem_iluminacao),
        (7, 'Moradores em face sem calçada (%)', m.pct_sem_calcada)
    ) AS e (ordem, eixo, valor)
    -- só os pares completos: um valor ausente não pode ganhar posto (no RS não falta nenhum, etapa 40)
    WHERE m.analisavel AND e.valor IS NOT NULL AND m.taxa_por_mil IS NOT NULL
), postos AS (
    SELECT
        *,
        rank() OVER (PARTITION BY ordem ORDER BY valor)
            + (count(*) OVER (PARTITION BY ordem, valor) - 1) / 2.0 AS posto_valor,
        rank() OVER (PARTITION BY ordem ORDER BY proporcao_10_19)
            + (count(*) OVER (PARTITION BY ordem, proporcao_10_19) - 1) / 2.0 AS posto_proporcao,
        rank() OVER (PARTITION BY ordem ORDER BY taxa_por_mil)
            + (count(*) OVER (PARTITION BY ordem, taxa_por_mil) - 1) / 2.0 AS posto_taxa
    FROM eixos
)
SELECT
    ordem,
    eixo,
    count(*) AS municipios,
    round(corr(proporcao_10_19, valor)::numeric, 2) AS pearson_proporcao,
    round(corr(posto_proporcao, posto_valor)::numeric, 2) AS spearman_proporcao,
    round(corr(taxa_por_mil, valor)::numeric, 2) AS pearson_taxa,
    round(corr(posto_taxa, posto_valor)::numeric, 2) AS spearman_taxa
FROM postos
GROUP BY ordem, eixo;
