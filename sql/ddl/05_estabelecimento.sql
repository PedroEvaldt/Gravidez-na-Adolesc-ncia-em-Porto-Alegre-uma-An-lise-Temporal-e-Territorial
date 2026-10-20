-- Estabelecimentos de saúde do CNES citados pelos nascimentos (etapa 37, modelo.md).
-- O bairro só existe para os de POA (decisoes.md, 2026-10-20).
BEGIN;

CREATE TABLE estabelecimento (
    cnes      char(7) PRIMARY KEY CHECK (cnes ~ '^[0-9]{7}$'),
    nome      varchar(120) NOT NULL,  -- NO_FANTASIA
    id_bairro smallint REFERENCES bairro CHECK (id_bairro <> 0)  -- NULL: fora de POA, ou bairro desconhecido
);

-- A tabela tem todos os estabelecimentos citados, inclusive os de fora de POA, então a FK do
-- nascimento pode existir (modelo.md). Por isso o CNES é carregado antes do SINASC.
ALTER TABLE nascimento
    ADD CONSTRAINT nascimento_cnes_estabelecimento_fkey
    FOREIGN KEY (cnes_estabelecimento) REFERENCES estabelecimento;

COMMIT;
