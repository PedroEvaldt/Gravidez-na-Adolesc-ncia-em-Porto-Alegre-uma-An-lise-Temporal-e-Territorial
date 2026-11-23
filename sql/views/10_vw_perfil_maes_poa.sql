-- Perfil das mães de 10–19 anos de Porto Alegre comparado ao das mães de 20 anos ou mais, em
-- 2017–2024 somado (opção F, decisoes.md, 2026-11-23). Uma linha por grupo de idade, dimensão
-- e categoria. O percentual é sobre os nascimentos com a informação daquela dimensão: os
-- ignorados ficam fora, porque cada dimensão tem a sua completude (dados.md).
CREATE OR REPLACE VIEW vw_perfil_maes_poa AS
WITH poa AS (
    SELECT
        v.*,
        CASE WHEN v.idade_mae BETWEEN 10 AND 19 THEN 1 WHEN v.idade_mae >= 20 THEN 2 END AS ordem_grupo
    FROM vw_nascimento v
    WHERE v.cod_municipio = '4314902'
), categorias AS (
    SELECT ordem_grupo, 1 AS ordem_dimensao, 'Raça/cor da mãe' AS dimensao,
           r.cod_raca_cor AS ordem_categoria, r.descricao::text AS categoria
    FROM poa JOIN raca_cor r USING (cod_raca_cor)
    UNION ALL
    SELECT ordem_grupo, 2, 'Escolaridade da mãe', e.cod_escolaridade, e.descricao
    FROM poa JOIN escolaridade_mae e USING (cod_escolaridade)
    UNION ALL
    SELECT ordem_grupo, 3, 'Consultas de pré-natal', cod_faixa_consultas, faixa_consultas
    FROM poa WHERE cod_faixa_consultas IS NOT NULL
    UNION ALL
    SELECT ordem_grupo, 4, 'Tipo de parto', t.cod_tipo_parto, t.descricao
    FROM poa JOIN tipo_parto t USING (cod_tipo_parto)
    UNION ALL
    SELECT ordem_grupo, 5, 'Duração da gestação',
           CASE WHEN semanas_gestacao < 37 THEN 1 ELSE 2 END,
           CASE WHEN semanas_gestacao < 37 THEN 'Pré-termo (menos de 37 semanas)' ELSE 'A termo (37 semanas ou mais)' END
    FROM poa WHERE semanas_gestacao IS NOT NULL
    UNION ALL
    SELECT ordem_grupo, 6, 'Peso ao nascer',
           CASE WHEN peso_g < 2500 THEN 1 ELSE 2 END,
           CASE WHEN peso_g < 2500 THEN 'Baixo peso (menos de 2.500 g)' ELSE '2.500 g ou mais' END
    FROM poa WHERE peso_g IS NOT NULL
)
SELECT
    ordem_grupo,
    CASE ordem_grupo WHEN 1 THEN '10–19' ELSE '20 ou mais' END AS grupo_idade,
    ordem_dimensao,
    dimensao,
    ordem_categoria,
    categoria,
    count(*) AS nascidos,
    round(100.0 * count(*) / sum(count(*)) OVER (PARTITION BY ordem_grupo, ordem_dimensao), 2) AS pct
FROM categorias
WHERE ordem_grupo IS NOT NULL
GROUP BY ordem_grupo, ordem_dimensao, dimensao, ordem_categoria, categoria;
