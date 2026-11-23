-- Nascimento com os valores derivados, que não são gravados na tabela (decisoes.md,
-- 2026-10-18 e 2026-10-19): faixa etária, faixa de consultas e atraso escolar.
-- É a base das views de indicadores. Traz o RS inteiro: as views de POA filtram o município.
CREATE OR REPLACE VIEW vw_nascimento AS
SELECT
    n.id_nascimento,
    n.ano,
    n.data_nascimento,
    n.cod_municipio,
    n.idade_mae,
    fe.id_faixa_etaria,
    fe.rotulo AS faixa_etaria,
    n.cod_escolaridade,
    n.serie_escolar_mae,
    e.series_concluidas,
    -- distorção idade-série do INEP: 2 anos ou mais abaixo do esperado (idade − 7),
    -- só para mães de 10 a 19 anos
    CASE WHEN n.idade_mae BETWEEN 10 AND 19 THEN e.series_concluidas <= n.idade_mae - 9 END
        AS atraso_escolar,
    n.cod_raca_cor,
    n.consultas_prenatal,
    fc.cod_faixa_consultas,
    fc.descricao AS faixa_consultas,
    n.semanas_gestacao,
    n.peso_g,
    n.cod_tipo_parto,
    n.cnes_estabelecimento
FROM nascimento n
-- séries concluídas da educação básica, de 0 a 11, na escala da DN (fundamental de 8 séries).
-- Fica NULL com o nível ignorado, ou com a série vazia ou fora do nível.
CROSS JOIN LATERAL (
    SELECT CASE
        WHEN n.cod_escolaridade = 0 THEN 0
        WHEN n.cod_escolaridade = 1 AND n.serie_escolar_mae BETWEEN 1 AND 4 THEN n.serie_escolar_mae
        WHEN n.cod_escolaridade = 2 AND n.serie_escolar_mae BETWEEN 5 AND 8 THEN n.serie_escolar_mae
        WHEN n.cod_escolaridade = 3 AND n.serie_escolar_mae BETWEEN 1 AND 3 THEN 8 + n.serie_escolar_mae
        WHEN n.cod_escolaridade IN (4, 5) THEN 11  -- superior: a educação básica está completa
    END AS series_concluidas
) e
-- o int4range trata o máximo nulo como sem limite (35+, sete ou mais); o <@ exige integer,
-- e as colunas são smallint
LEFT JOIN faixa_etaria fe ON n.idade_mae::int <@ int4range(fe.idade_min, fe.idade_max, '[]')
LEFT JOIN faixa_consultas fc
    ON n.consultas_prenatal::int <@ int4range(fc.consultas_min, fc.consultas_max, '[]');
