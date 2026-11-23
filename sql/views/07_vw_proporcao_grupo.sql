-- Série do indicador principal em três grupos que não se sobrepõem (opção F, decisoes.md,
-- 2026-11-23): Porto Alegre, o resto da concentração urbana de Porto Alegre (IBGE, a
-- "Grande POA") e o resto do RS. Somar os três dá o RS inteiro. As contagens vão junto, para
-- que nenhuma proporção precise ser somada ou tirada a média.
CREATE OR REPLACE VIEW vw_proporcao_grupo AS
WITH grupo AS (
    SELECT
        cod_municipio,
        CASE
            WHEN cod_municipio = '4314902' THEN 1
            WHEN cod_concentracao_urbana = '4314902' THEN 2
            ELSE 3
        END AS ordem_grupo
    FROM municipio
)
SELECT
    v.ano,
    g.ordem_grupo,
    CASE g.ordem_grupo
        WHEN 1 THEN 'Porto Alegre'
        WHEN 2 THEN 'Concentração urbana (sem POA)'
        ELSE 'Resto do RS'
    END AS grupo,
    count(*) AS nascidos_vivos,
    count(*) FILTER (WHERE v.idade_mae BETWEEN 10 AND 19) AS nascidos_maes_10_19,
    count(*) FILTER (WHERE v.idade_mae BETWEEN 10 AND 14) AS nascidos_maes_10_14,
    count(*) FILTER (WHERE v.idade_mae BETWEEN 15 AND 19) AS nascidos_maes_15_19,
    round(100.0 * count(*) FILTER (WHERE v.idade_mae BETWEEN 10 AND 19) / count(*), 2) AS proporcao_10_19,
    round(100.0 * count(*) FILTER (WHERE v.idade_mae BETWEEN 10 AND 14) / count(*), 2) AS proporcao_10_14,
    round(100.0 * count(*) FILTER (WHERE v.idade_mae BETWEEN 15 AND 19) / count(*), 2) AS proporcao_15_19
FROM vw_nascimento v
JOIN grupo g USING (cod_municipio)
GROUP BY v.ano, g.ordem_grupo;
