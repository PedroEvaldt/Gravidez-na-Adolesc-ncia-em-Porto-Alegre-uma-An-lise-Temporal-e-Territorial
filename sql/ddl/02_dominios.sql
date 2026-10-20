-- Domínios dos códigos do SINASC e faixas usadas nas views (modelo.md, etapa 18).
-- Os valores são fixos e gravados aqui mesmo (decisoes.md, 2026-10-19). O código de
-- ignorado não entra: ele vira NULL no nascimento.
BEGIN;

CREATE TABLE escolaridade_mae (
    cod_escolaridade smallint PRIMARY KEY,  -- ESCMAE2010
    descricao        varchar(40) NOT NULL UNIQUE
);

CREATE TABLE raca_cor (
    cod_raca_cor smallint PRIMARY KEY,  -- RACACORMAE
    descricao    varchar(40) NOT NULL UNIQUE
);

CREATE TABLE tipo_parto (
    cod_tipo_parto smallint PRIMARY KEY,  -- PARTO
    descricao      varchar(40) NOT NULL UNIQUE
);

-- As faixas não têm FK: as views ligam cada nascimento pelo valor, com
-- idade_mae::int <@ int4range(idade_min, idade_max, '[]'). O máximo nulo quer dizer sem limite,
-- e o EXCLUDE impede que um valor caia em duas faixas.
CREATE TABLE faixa_etaria (
    id_faixa_etaria smallint PRIMARY KEY,
    rotulo          varchar(10) NOT NULL UNIQUE,
    idade_min       smallint NOT NULL,
    idade_max       smallint,
    CONSTRAINT faixa_etaria_limites_check CHECK (idade_max IS NULL OR idade_max >= idade_min),
    CONSTRAINT faixa_etaria_sem_sobreposicao
        EXCLUDE USING gist (int4range(idade_min, idade_max, '[]') WITH &&)
);

CREATE TABLE faixa_consultas (
    cod_faixa_consultas smallint PRIMARY KEY,  -- os códigos do CONSULTAS do SINASC
    descricao           varchar(20) NOT NULL UNIQUE,
    consultas_min       smallint NOT NULL,
    consultas_max       smallint,
    CONSTRAINT faixa_consultas_limites_check
        CHECK (consultas_max IS NULL OR consultas_max >= consultas_min),
    CONSTRAINT faixa_consultas_sem_sobreposicao
        EXCLUDE USING gist (int4range(consultas_min, consultas_max, '[]') WITH &&)
);

INSERT INTO escolaridade_mae VALUES
    (0, 'Sem escolaridade'),
    (1, 'Fundamental I'),
    (2, 'Fundamental II'),
    (3, 'Médio'),
    (4, 'Superior incompleto'),
    (5, 'Superior completo');

INSERT INTO raca_cor VALUES
    (1, 'Branca'),
    (2, 'Preta'),
    (3, 'Amarela'),
    (4, 'Parda'),
    (5, 'Indígena');

INSERT INTO tipo_parto VALUES
    (1, 'Vaginal'),
    (2, 'Cesário');

-- decisão do grupo (decisoes.md)
INSERT INTO faixa_etaria VALUES
    (1, '10–14', 10, 14),
    (2, '15–19', 15, 19),
    (3, '20–34', 20, 34),
    (4, '35+', 35, NULL);

INSERT INTO faixa_consultas VALUES
    (1, 'Nenhuma', 0, 0),
    (2, 'De 1 a 3', 1, 3),
    (3, 'De 4 a 6', 4, 6),
    (4, 'Sete ou mais', 7, NULL);

COMMIT;
