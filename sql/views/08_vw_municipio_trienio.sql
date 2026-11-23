-- Os indicadores de cada município do RS no triênio 2021–2023 somado, ao lado dos eixos
-- sociais (opção F, decisoes.md, 2026-11-23). A proporção e a taxa seguem as mesmas regras de
-- POA: a taxa usa a média anual dos nascimentos do triênio (decisoes.md, 2026-10-19).
-- "analisavel" marca os municípios com 300 ou mais nascimentos no triênio, os únicos que
-- entram na correlação: abaixo disso, poucos nascimentos mudam muito a proporção.
CREATE OR REPLACE VIEW vw_municipio_trienio AS
WITH nascidos AS (
    SELECT
        cod_municipio,
        count(*) AS nascidos_vivos,
        count(*) FILTER (WHERE idade_mae BETWEEN 10 AND 19) AS nascidos_maes_10_19,
        count(*) FILTER (WHERE idade_mae BETWEEN 15 AND 19) AS nascidos_maes_15_19
    FROM nascimento
    WHERE ano BETWEEN 2021 AND 2023
    GROUP BY cod_municipio
)
SELECT
    i.cod_municipio,
    i.municipio,
    i.cod_regiao_imediata,
    i.regiao_imediata,
    i.cod_concentracao_urbana,
    i.concentracao_urbana,
    coalesce(n.nascidos_vivos, 0) AS nascidos_vivos,
    coalesce(n.nascidos_maes_10_19, 0) AS nascidos_maes_10_19,
    round(100.0 * n.nascidos_maes_10_19 / nullif(n.nascidos_vivos, 0), 2) AS proporcao_10_19,
    coalesce(n.nascidos_maes_15_19, 0) AS nascidos_maes_15_19,
    round(coalesce(n.nascidos_maes_15_19, 0) / 3.0, 2) AS media_anual_nascidos_15_19,
    i.mulheres_15_19,
    round(1000 * coalesce(n.nascidos_maes_15_19, 0) / 3.0 / nullif(i.mulheres_15_19, 0), 2) AS taxa_por_mil,
    coalesce(n.nascidos_vivos, 0) >= 300 AS analisavel,
    i.populacao,
    i.renda_media_responsavel,
    i.renda_mediana_responsavel,
    i.pct_alfabetizados_15_mais,
    i.pct_favela,
    i.pct_sem_pavimentacao,
    i.pct_sem_bueiro,
    i.pct_sem_iluminacao,
    i.pct_sem_calcada
FROM vw_indicadores_municipio i
LEFT JOIN nascidos n USING (cod_municipio);
