-- Território: regiões do Orçamento Participativo e bairros oficiais (modelo.md, etapa 18).
-- As geometrias vêm dos mapas do ObservaPOA, convertidas para EPSG:31982 na carga.
BEGIN;

CREATE TABLE regiao_op (
    id_regiao_op smallint PRIMARY KEY,  -- NUM do shapefile, de 1 a 17
    nome         varchar(40) NOT NULL UNIQUE,
    geom         geometry(MultiPolygon, 31982) NOT NULL CHECK (ST_IsValid(geom))
);

CREATE TABLE bairro (
    id_bairro    smallint PRIMARY KEY,  -- CODIGO do shapefile oficial; 0 é o "Não informado"
    codigo_ibge  char(10) UNIQUE CHECK (codigo_ibge ~ '^4314902[0-9]{3}$'),  -- CD_BAIRRO do Censo, outra numeração
    nome         varchar(60) NOT NULL UNIQUE,
    id_regiao_op smallint REFERENCES regiao_op,
    geom         geometry(MultiPolygon, 31982) CHECK (ST_IsValid(geom)),
    -- só o "Não informado" pode ficar sem código do IBGE, região e geometria
    CONSTRAINT bairro_completo_check CHECK (
        id_bairro = 0
        OR (codigo_ibge IS NOT NULL AND id_regiao_op IS NOT NULL AND geom IS NOT NULL)
    )
);

-- Valor fixo (decisoes.md, 2026-10-19): os nascimentos sem bairro válido apontam para cá.
INSERT INTO bairro (id_bairro, nome) VALUES (0, 'Não informado');

COMMIT;
