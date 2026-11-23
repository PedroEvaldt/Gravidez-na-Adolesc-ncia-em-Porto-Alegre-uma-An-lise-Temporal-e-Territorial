-- Atraso escolar das mães de 10 a 19 anos, por ano, na cidade (decisoes.md, 2026-10-19):
-- mães em atraso ÷ mães com o atraso conhecido × 100, em cada faixa. As mães sem informação
-- (nível ignorado, ou série vazia ou fora do nível) ficam fora do denominador, e a contagem
-- delas vai junto. Só Porto Alegre: o banco tem o RS inteiro.
CREATE OR REPLACE VIEW vw_atraso_escolar_cidade AS
SELECT
    ano,
    count(*) AS maes_10_19,
    count(*) - count(atraso_escolar) AS maes_10_19_sem_informacao,
    count(atraso_escolar) AS maes_10_19_com_informacao,
    count(*) FILTER (WHERE atraso_escolar) AS maes_10_19_em_atraso,
    round(100.0 * count(*) FILTER (WHERE atraso_escolar) / nullif(count(atraso_escolar), 0), 2)
        AS pct_atraso_10_19,
    count(atraso_escolar) FILTER (WHERE idade_mae <= 14) AS maes_10_14_com_informacao,
    count(*) FILTER (WHERE atraso_escolar AND idade_mae <= 14) AS maes_10_14_em_atraso,
    round(100.0 * count(*) FILTER (WHERE atraso_escolar AND idade_mae <= 14)
        / nullif(count(atraso_escolar) FILTER (WHERE idade_mae <= 14), 0), 2) AS pct_atraso_10_14,
    count(atraso_escolar) FILTER (WHERE idade_mae >= 15) AS maes_15_19_com_informacao,
    count(*) FILTER (WHERE atraso_escolar AND idade_mae >= 15) AS maes_15_19_em_atraso,
    round(100.0 * count(*) FILTER (WHERE atraso_escolar AND idade_mae >= 15)
        / nullif(count(atraso_escolar) FILTER (WHERE idade_mae >= 15), 0), 2) AS pct_atraso_15_19
FROM vw_nascimento
WHERE cod_municipio = '4314902' AND idade_mae BETWEEN 10 AND 19
GROUP BY ano;
