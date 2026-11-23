-- Território (modelo.md). Desde a opção F (decisoes.md, 2026-11-23), o município é o nível
-- de integração entre as fontes: o nascimento, o Censo e o estabelecimento apontam para ele.
-- As regiões do OP e os bairros ficam como contexto social de Porto Alegre.
-- Todas as geometrias são convertidas para EPSG:31982 na carga (decisoes.md, 2026-10-19).
BEGIN;

-- Regiões geográficas imediatas do IBGE: o agrupamento dos municípios do RS
CREATE TABLE regiao_imediata (
    cod_regiao_imediata char(6) PRIMARY KEY CHECK (cod_regiao_imediata ~ '^43[0-9]{4}$'),  -- CD_RGI
    nome                varchar(60) NOT NULL UNIQUE,                                           -- NM_RGI
    geom                geometry(MultiPolygon, 31982) NOT NULL CHECK (ST_IsValid(geom))
);

-- Concentrações urbanas do IBGE. A de Porto Alegre é o grupo de comparação "Grande POA".
-- O código é o do município-sede.
CREATE TABLE concentracao_urbana (
    cod_concentracao_urbana char(7) PRIMARY KEY CHECK (cod_concentracao_urbana ~ '^[0-9]{7}$'),  -- CD_CONCURB
    nome                    varchar(80) NOT NULL UNIQUE                                           -- NM_CONCURB
);

CREATE TABLE municipio (
    cod_municipio           char(7) PRIMARY KEY CHECK (cod_municipio ~ '^43[0-9]{5}$'),  -- CD_MUN do IBGE
    nome                    varchar(60) NOT NULL UNIQUE,
    cod_regiao_imediata     char(6) NOT NULL REFERENCES regiao_imediata,
    cod_concentracao_urbana char(7) REFERENCES concentracao_urbana,  -- NULL: fora de qualquer concentração
    geom                    geometry(MultiPolygon, 31982) NOT NULL CHECK (ST_IsValid(geom))
);

-- O SINASC e o CNES usam só os 6 primeiros dígitos (o 7º é verificador). A carga liga pelos
-- 6 dígitos, e este índice garante que eles nunca apontem para dois municípios.
CREATE UNIQUE INDEX municipio_codigo_6_digitos_idx ON municipio (left(cod_municipio, 6));
CREATE INDEX municipio_concentracao_urbana_idx ON municipio (cod_concentracao_urbana);

CREATE TABLE regiao_op (
    id_regiao_op smallint PRIMARY KEY,  -- NUM do shapefile, de 1 a 17
    nome         varchar(40) NOT NULL UNIQUE,
    geom         geometry(MultiPolygon, 31982) NOT NULL CHECK (ST_IsValid(geom))
);

CREATE TABLE bairro (
    id_bairro     smallint PRIMARY KEY,  -- CODIGO do shapefile oficial
    codigo_ibge   char(10) NOT NULL UNIQUE CHECK (codigo_ibge ~ '^4314902[0-9]{3}$'),  -- CD_BAIRRO do Censo, outra numeração
    -- o município sai do próprio código do IBGE, sem poder discordar dele
    cod_municipio char(7) NOT NULL GENERATED ALWAYS AS (left(codigo_ibge, 7)::char(7)) STORED
                  REFERENCES municipio,
    nome          varchar(60) NOT NULL UNIQUE,
    id_regiao_op  smallint NOT NULL REFERENCES regiao_op,
    geom          geometry(MultiPolygon, 31982) NOT NULL CHECK (ST_IsValid(geom))
);

COMMIT;
