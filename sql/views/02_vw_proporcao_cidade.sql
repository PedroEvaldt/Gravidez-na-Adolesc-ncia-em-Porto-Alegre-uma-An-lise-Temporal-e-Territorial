-- Indicador principal, por ano, em Porto Alegre (decisoes.md): nascidos vivos de mães de 10 a
-- 19 anos ÷ total de nascidos vivos × 100. O total inclui os nascimentos com a idade da mãe
-- ignorada, como faz a SMS. O banco tem o RS inteiro, então o filtro de POA é obrigatório.
-- As contagens vão junto para que nenhuma proporção precise ser somada ou tirada a média.
-- As proporções saem com 2 casas, então a soma das faixas pode diferir da de 10–19 em 0,01.
CREATE OR REPLACE VIEW vw_proporcao_cidade AS
SELECT
    ano,
    count(*) AS nascidos_vivos,
    count(*) FILTER (WHERE idade_mae BETWEEN 10 AND 19) AS nascidos_maes_10_19,
    count(*) FILTER (WHERE idade_mae BETWEEN 10 AND 14) AS nascidos_maes_10_14,
    count(*) FILTER (WHERE idade_mae BETWEEN 15 AND 19) AS nascidos_maes_15_19,
    round(100.0 * count(*) FILTER (WHERE idade_mae BETWEEN 10 AND 19) / count(*), 2) AS proporcao_10_19,
    round(100.0 * count(*) FILTER (WHERE idade_mae BETWEEN 10 AND 14) / count(*), 2) AS proporcao_10_14,
    round(100.0 * count(*) FILTER (WHERE idade_mae BETWEEN 15 AND 19) / count(*), 2) AS proporcao_15_19
FROM vw_nascimento
WHERE cod_municipio = '4314902'  -- Porto Alegre
GROUP BY ano;
