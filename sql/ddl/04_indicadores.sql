-- Censo 2022 por bairro (IBGE), no formato longo: uma linha por bairro e variável
-- (decisoes.md, 2026-10-18). As views transformam as variáveis em colunas.
BEGIN;

CREATE TABLE variavel_censo (
    cod_variavel varchar(10) PRIMARY KEY CHECK (cod_variavel = upper(cod_variavel)),  -- V01023, FCU_V0001
    tema         varchar(40) NOT NULL,  -- o arquivo de origem: demografia, renda_responsavel...
    descricao    text NOT NULL          -- dicionário do IBGE
);

CREATE TABLE censo_bairro (
    id_bairro    smallint NOT NULL REFERENCES bairro CHECK (id_bairro <> 0),  -- o "Não informado" não tem Censo
    cod_variavel varchar(10) NOT NULL REFERENCES variavel_censo,
    valor        numeric,  -- NULL quando o IBGE marca o valor (X ou .), nunca zero
    PRIMARY KEY (id_bairro, cod_variavel)
);

-- as views buscam uma variável para todos os bairros, e a chave primária começa pelo bairro
CREATE INDEX censo_bairro_variavel_idx ON censo_bairro (cod_variavel);

COMMIT;
