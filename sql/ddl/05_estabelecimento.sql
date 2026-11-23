-- Estabelecimentos de saúde do CNES citados pelos nascimentos (modelo.md).
-- O município sai do CO_MUNICIPIO_GESTOR (decisoes.md, 2026-11-23).
BEGIN;

CREATE TABLE estabelecimento (
    cnes          char(7) PRIMARY KEY CHECK (cnes ~ '^[0-9]{7}$'),
    nome          varchar(120) NOT NULL,                -- NO_FANTASIA
    cod_municipio char(7) REFERENCES municipio  -- NULL: fora do RS (mães gaúchas que tiveram o filho em outro estado)
);

-- A tabela tem todos os estabelecimentos citados, inclusive os de fora do RS, então a FK do
-- nascimento pode existir (modelo.md). Por isso o CNES é carregado antes do SINASC.
ALTER TABLE nascimento
    ADD CONSTRAINT nascimento_cnes_estabelecimento_fkey
    FOREIGN KEY (cnes_estabelecimento) REFERENCES estabelecimento;

COMMIT;
