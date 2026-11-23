-- Nascimentos do SINASC: todos os nascidos vivos de mães residentes no RS (modelo.md). Porto Alegre
-- é o foco, e os outros municípios servem de comparação (opção F, decisoes.md, 2026-11-23).
-- A mãe não é entidade; os dados dela são atributos do nascimento.
-- Os CHECK repetem as regras do tratamento.md: o código de ignorado vira NULL na carga e,
-- se a carga esquecer de trocar, o INSERT falha em vez de gravar o código como número.
BEGIN;

CREATE TABLE nascimento (
    id_nascimento        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    data_nascimento      date NOT NULL,  -- DTNASC
    ano                  smallint NOT NULL  -- nunca discorda da data
        GENERATED ALWAYS AS (extract(year FROM data_nascimento)::smallint) STORED,
    contador             integer NOT NULL CHECK (contador > 0),  -- CONTADOR, único dentro do ano
    cod_municipio        char(7) NOT NULL REFERENCES municipio,  -- CODMUNRES: município de residência da mãe
    idade_mae            smallint CHECK (idade_mae BETWEEN 1 AND 65),           -- IDADEMAE
    cod_escolaridade     smallint REFERENCES escolaridade_mae,                  -- ESCMAE2010
    serie_escolar_mae    smallint CHECK (serie_escolar_mae BETWEEN 1 AND 8),    -- SERIESCMAE
    cod_raca_cor         smallint REFERENCES raca_cor,                          -- RACACORMAE
    consultas_prenatal   smallint CHECK (consultas_prenatal BETWEEN 0 AND 98),  -- CONSPRENAT
    semanas_gestacao     smallint CHECK (semanas_gestacao BETWEEN 1 AND 98),    -- SEMAGESTAC
    peso_g               smallint CHECK (peso_g BETWEEN 1 AND 8999),            -- PESO
    cod_tipo_parto       smallint REFERENCES tipo_parto,                        -- PARTO
    cnes_estabelecimento char(7) CHECK (cnes_estabelecimento ~ '^[0-9]{7}$'),   -- CODESTAB
    -- chave natural: recarregar não duplica nascimentos
    CONSTRAINT nascimento_ano_contador_key UNIQUE (ano, contador)
);

-- o filtro de todas as análises: POA, os grupos de comparação e cada município, por ano
CREATE INDEX nascimento_municipio_ano_idx ON nascimento (cod_municipio, ano);

COMMIT;
