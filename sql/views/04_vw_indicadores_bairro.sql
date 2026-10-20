-- Eixos sociais de cada bairro oficial, do Censo 2022 (decisoes.md): renda do responsável,
-- alfabetização de 15+, população em favelas e entorno, mais a população e as mulheres de
-- 15 a 19 anos. Vira o formato longo de censo_bairro em colunas e não depende do bairro do
-- nascimento. As contagens vão junto dos percentuais, para que uma região possa ser
-- recalculada; a renda mediana não pode ser somada nem tirada a média entre bairros.
CREATE OR REPLACE VIEW vw_indicadores_bairro AS
WITH censo AS (
    SELECT
        id_bairro,
        max(valor) FILTER (WHERE cod_variavel = 'V0001') AS populacao,
        max(valor) FILTER (WHERE cod_variavel = 'V01023') AS mulheres_15_19,
        max(valor) FILTER (WHERE cod_variavel = 'V06004') AS renda_media_responsavel,
        max(valor) FILTER (WHERE cod_variavel = 'V06006') AS renda_mediana_responsavel,
        -- pessoas de 15 anos ou mais, nas 13 faixas de idade, e as alfabetizadas nas mesmas faixas
        sum(valor) FILTER (WHERE cod_variavel IN (
            'V00644', 'V00645', 'V00646', 'V00647', 'V00648', 'V00649', 'V00650',
            'V00651', 'V00652', 'V00653', 'V00654', 'V00655', 'V00656'
        )) AS pessoas_15_mais,
        sum(valor) FILTER (WHERE cod_variavel IN (
            'V00748', 'V00749', 'V00750', 'V00751', 'V00752', 'V00753', 'V00754',
            'V00755', 'V00756', 'V00757', 'V00758', 'V00759', 'V00760'
        )) AS alfabetizadas_15_mais,
        max(valor) FILTER (WHERE cod_variavel = 'FCU_V0001') AS populacao_favela,
        -- entorno: moradores pesquisados e os que moram em face de quadra sem cada item
        max(valor) FILTER (WHERE cod_variavel = 'V05200') AS moradores_entorno,
        max(valor) FILTER (WHERE cod_variavel = 'V05207') AS moradores_sem_pavimentacao,
        max(valor) FILTER (WHERE cod_variavel = 'V05210') AS moradores_sem_bueiro,
        max(valor) FILTER (WHERE cod_variavel = 'V05213') AS moradores_sem_iluminacao,
        max(valor) FILTER (WHERE cod_variavel = 'V05222') AS moradores_sem_calcada
    FROM censo_bairro
    GROUP BY id_bairro
)
SELECT
    b.id_bairro,
    b.nome AS bairro,
    b.id_regiao_op,
    r.nome AS regiao_op,
    c.populacao,
    c.mulheres_15_19,
    c.renda_media_responsavel,
    c.renda_mediana_responsavel,
    c.pessoas_15_mais,
    c.alfabetizadas_15_mais,
    round(100 * c.alfabetizadas_15_mais / nullif(c.pessoas_15_mais, 0), 2) AS pct_alfabetizados_15_mais,
    c.populacao_favela,
    round(100 * c.populacao_favela / nullif(c.populacao, 0), 2) AS pct_favela,
    c.moradores_entorno,
    c.moradores_sem_pavimentacao,
    c.moradores_sem_bueiro,
    c.moradores_sem_iluminacao,
    c.moradores_sem_calcada,
    round(100 * c.moradores_sem_pavimentacao / nullif(c.moradores_entorno, 0), 2) AS pct_sem_pavimentacao,
    round(100 * c.moradores_sem_bueiro / nullif(c.moradores_entorno, 0), 2) AS pct_sem_bueiro,
    round(100 * c.moradores_sem_iluminacao / nullif(c.moradores_entorno, 0), 2) AS pct_sem_iluminacao,
    round(100 * c.moradores_sem_calcada / nullif(c.moradores_entorno, 0), 2) AS pct_sem_calcada
FROM bairro b
JOIN regiao_op r USING (id_regiao_op)
JOIN censo c USING (id_bairro);  -- o "Não informado" não tem Censo e fica de fora
