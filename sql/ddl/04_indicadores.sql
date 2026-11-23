-- Censo 2022 (IBGE) no formato longo: uma linha por território e variável (decisoes.md,
-- 2026-10-18). O IBGE publica as mesmas variáveis por município e por bairro, então as duas
-- tabelas de valores dividem a mesma variavel_censo. As views transformam as variáveis em colunas.
BEGIN;

CREATE TABLE variavel_censo (
    cod_variavel varchar(10) PRIMARY KEY CHECK (cod_variavel = upper(cod_variavel)),  -- V01023, FCU_V0001
    tema         varchar(40) NOT NULL,  -- o arquivo de origem: demografia, renda_responsavel...
    descricao    text NOT NULL          -- dicionário do IBGE
);

-- Os 497 municípios do RS: comparação de Porto Alegre com o estado (opção F, 2026-11-23)
CREATE TABLE censo_municipio (
    cod_municipio char(7) NOT NULL REFERENCES municipio,
    cod_variavel  varchar(10) NOT NULL REFERENCES variavel_censo,
    valor         numeric,  -- NULL quando o IBGE marca o valor (X ou .), nunca zero
    PRIMARY KEY (cod_municipio, cod_variavel)
);

-- Os 94 bairros de POA: contexto social da cidade, sem ligação com os nascimentos
CREATE TABLE censo_bairro (
    id_bairro    smallint NOT NULL REFERENCES bairro,
    cod_variavel varchar(10) NOT NULL REFERENCES variavel_censo,
    valor        numeric,  -- NULL quando o IBGE marca o valor (X ou .), nunca zero
    PRIMARY KEY (id_bairro, cod_variavel)
);

-- as views buscam uma variável para todos os territórios, e a chave primária começa pelo território
CREATE INDEX censo_municipio_variavel_idx ON censo_municipio (cod_variavel);
CREATE INDEX censo_bairro_variavel_idx ON censo_bairro (cod_variavel);

COMMIT;
