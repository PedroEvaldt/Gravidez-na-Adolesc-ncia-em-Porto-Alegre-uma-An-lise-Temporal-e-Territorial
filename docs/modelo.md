# Modelo de dados

Entidades, atributos e relacionamentos do banco: a lista da etapa 16, o DER conceitual (etapa 17) e o modelo lógico (etapa 18). As decisões citadas estão em `decisoes.md`.

**Situação:**
- **Modelo original:** a lista da etapa 16, proposta pelo Claude em 2026-10-18, e o modelo lógico (etapa 18) foram aprovados pelo Pedro em 2026-10-19. O esquema está em `sql/ddl/` desde então, testado em `tests/test_ddl.py`.
- **Opção F (2026-11-23):** a SMS não vai fornecer o bairro dos nascimentos, e o território mudou (`decisoes.md`, "Porto Alegre no centro, municípios do RS como comparação"). O município passou a ser o nível de integração entre as fontes, e o banco passou a guardar os nascimentos do RS inteiro.
- **Aprovação do modelo novo:** o Pedro autorizou implementar as etapas 41 a 45 direto, em 2026-11-23. O modelo desta página **aguarda a revisão dele**.

## Visão geral

```
regiao_imediata 1──N municipio N──0..1 concentracao_urbana
                      │
                      ├──N nascimento N──1 domínios (escolaridade, raça/cor, parto)
                      │        └──N..0..1 estabelecimento N──0..1 municipio
                      ├──N censo_municipio N──1 variavel_censo
                      └──N bairro (só POA) N──1 regiao_op
                               └──N censo_bairro N──1 variavel_censo
```

| Entidade                                     | O que é                                                        | Linhas         | Fonte                                                  |
| -------------------------------------------- | -------------------------------------------------------------- | -------------- | ------------------------------------------------------ |
| `regiao_imediata`                            | Região geográfica imediata do IBGE, que agrupa os municípios   | 43             | malha e Censo 2022 (IBGE)                              |
| `concentracao_urbana`                        | Concentração urbana do IBGE; a de POA é a "Grande POA"          | 14             | Censo 2022 (IBGE)                                      |
| `municipio`                                  | Município do RS                                                | 497            | malha municipal e Censo 2022 (IBGE)                    |
| `regiao_op`                                  | Região do Orçamento Participativo de POA                       | 17             | ObservaPOA (`rop.zip`)                                 |
| `bairro`                                     | Bairro oficial de POA                                          | 94             | ObservaPOA (`bairros_vigentes.zip`) e código do IBGE   |
| `nascimento`                                 | Um nascido vivo de mãe residente no RS, de 2017 a 2024         | 1.025.303      | SINASC                                                 |
| `escolaridade_mae`, `raca_cor`, `tipo_parto` | Domínios: o significado de cada código do SINASC               | de 2 a 6 cada  | dicionário do SINASC                                   |
| `faixa_etaria`, `faixa_consultas`            | Faixas usadas nas views: idade da mãe e consultas              | 4 cada         | decisão do grupo; dicionário do SINASC                 |
| `variavel_censo`                             | Uma variável do Censo, com tema e descrição                    | 3.512          | dicionários do IBGE                                    |
| `censo_municipio`                            | O valor de uma variável num município                          | 1.745.464      | Censo 2022 por município                               |
| `censo_bairro`                               | O valor de uma variável num bairro de POA                      | 330.128        | Censo 2022 por bairro                                  |
| `estabelecimento`                            | Estabelecimento de saúde citado pelos nascimentos              | 711            | CNES                                                   |

São 15 tabelas e 14 chaves estrangeiras.

## Entidades e atributos

### `regiao_imediata`

| Atributo                   | Tipo           | Nulo | Origem                                              |
| -------------------------- | -------------- | ---- | --------------------------------------------------- |
| `cod_regiao_imediata` (PK) | texto de 6     | não  | `CD_RGI` do IBGE                                    |
| `nome`                     | texto          | não  | `NM_RGI`, único                                     |
| `geom`                     | multipolígono  | não  | `RS_RG_Imediatas_2022.zip`, sem as duas lagoas      |

### `concentracao_urbana`

| Atributo                       | Tipo       | Nulo | Origem                                              |
| ------------------------------ | ---------- | ---- | --------------------------------------------------- |
| `cod_concentracao_urbana` (PK) | texto de 7 | não  | `CD_CONCURB`: o código do município-sede            |
| `nome`                         | texto      | não  | `NM_CONCURB`, único                                 |

Não tem geometria: o desenho de uma concentração é a união dos seus municípios.

### `municipio`

| Atributo                       | Tipo          | Nulo | Origem                                                   |
| ------------------------------ | ------------- | ---- | -------------------------------------------------------- |
| `cod_municipio` (PK)           | texto de 7    | não  | `CD_MUN` do IBGE                                         |
| `nome`                         | texto         | não  | `NM_MUN` do Censo, único no RS                           |
| `cod_regiao_imediata` (FK)     | texto de 6    | não  | `CD_RGI` do tema básico por município                    |
| `cod_concentracao_urbana` (FK) | texto de 7    | sim  | `CD_CONCURB`; `NULL` quando o município não está em nenhuma (430) |
| `geom`                         | multipolígono | não  | `RS_Municipios_2022.zip`, sem as lagoas                  |

- **Seis dígitos:** o SINASC e o CNES usam só os 6 primeiros dígitos do código, porque o 7º é verificador. A carga liga por eles, e um índice único sobre `left(cod_municipio, 6)` garante que dois municípios nunca dividam os mesmos 6 dígitos.
- **Por que o código do IBGE é a chave:** é o mesmo em todas as fontes, e dispensa o casamento por nome que os bairros exigiam.

### `regiao_op`

| Atributo            | Tipo            | Nulo | Origem                                            |
| ------------------- | --------------- | ---- | ------------------------------------------------- |
| `id_regiao_op` (PK) | inteiro pequeno | não  | `NUM` do shapefile, de 1 a 17                     |
| `nome`              | texto           | não  | `NOME`, único                                     |
| `geom`              | multipolígono   | não  | polígonos unidos por região (Ilhas tem 34 partes) |

### `bairro`

Desde a opção F, o bairro é o **contexto social de POA**: guarda o Censo por bairro, mas nenhum nascimento aponta para ele.

| Atributo             | Tipo            | Nulo | Origem                                                    |
| -------------------- | --------------- | ---- | --------------------------------------------------------- |
| `id_bairro` (PK)     | inteiro pequeno | não  | `CODIGO` do shapefile oficial (101 a 213)                 |
| `codigo_ibge`        | texto de 10     | não  | `CD_BAIRRO` do Censo, ligado pelo nome normalizado; único |
| `cod_municipio` (FK) | texto de 7      | não  | **gerado** a partir dos 7 primeiros dígitos do `codigo_ibge` |
| `nome`               | texto           | não  | `NOME` do shapefile, único                                |
| `id_regiao_op` (FK)  | inteiro pequeno | não  | região com a maior parte da área (`tratamento.md`)        |
| `geom`               | multipolígono   | não  | polígonos unidos por bairro (Arquipélago tem 34 partes)   |

- **O registro "Não informado" saiu** com a opção F: sem nascimentos ligados ao bairro, ele perdeu a função. Por isso todas as colunas passaram a ser obrigatórias.
- **O município é coluna gerada:** ele sai do próprio código do IBGE (`4314902...`), então nunca discorda dele, e a FK liga o bairro a Porto Alegre no modelo.
- O código oficial serve de chave porque é estável e vem da fonte dos mapas. O nome normalizado não é guardado, porque é derivado do nome e só serve para casar as fontes na carga.

### `nascimento`

Uma linha por nascido vivo de mãe residente no RS. Porto Alegre é o foco, e os outros municípios servem de comparação. A mãe não é entidade: os dados dela são atributos do nascimento.

| Atributo                   | Tipo            | Nulo | Origem (SINASC)                      |
| -------------------------- | --------------- | ---- | ------------------------------------ |
| `id_nascimento` (PK)       | inteiro         | não  | gerado pelo banco                    |
| `ano`                      | inteiro pequeno | não  | gerado a partir de `data_nascimento` |
| `contador`                 | inteiro         | não  | `CONTADOR`, único dentro de cada ano |
| `data_nascimento`          | data            | não  | `DTNASC`                             |
| `cod_municipio` (FK)       | texto de 7      | não  | `CODMUNRES`, ligado pelos 6 dígitos  |
| `idade_mae`                | inteiro pequeno | sim  | `IDADEMAE`                           |
| `cod_escolaridade` (FK)    | inteiro pequeno | sim  | `ESCMAE2010`                         |
| `serie_escolar_mae`        | inteiro pequeno | sim  | `SERIESCMAE`                         |
| `cod_raca_cor` (FK)        | inteiro pequeno | sim  | `RACACORMAE`                         |
| `consultas_prenatal`       | inteiro pequeno | sim  | `CONSPRENAT` (vazio vira 0)          |
| `semanas_gestacao`         | inteiro pequeno | sim  | `SEMAGESTAC`                         |
| `peso_g`                   | inteiro pequeno | sim  | `PESO`                               |
| `cod_tipo_parto` (FK)      | inteiro pequeno | sim  | `PARTO`                              |
| `cnes_estabelecimento`     | texto de 7      | sim  | `CODESTAB`                           |

- **Chave natural:** `(ano, contador)` é única. Recarregar não duplica nascimentos.
- **Índice:** `(cod_municipio, ano)`, o filtro de todas as análises: POA, os grupos de comparação e cada município.
- **Nulos:** os códigos de ignorado viram `NULL` na carga (`tratamento.md`).
- **`ano` gerado:** ele repete a informação de `data_nascimento`. Por isso é uma coluna gerada pelo próprio Postgres (`GENERATED ALWAYS AS ... STORED`), que nunca fica diferente da data.
- **Só o número de consultas:** `CONSULTAS` é a faixa de `CONSPRENAT` em todos os registros, então não é guardada (decisão de 2026-10-19). O `CONSPRENAT` vazio vira 0, porque esses registros têm `CONSULTAS` = nenhuma.
- **Calculados nas views, não gravados:** faixa etária, faixa de consultas e atraso escolar (decisões de 2026-10-18 e 2026-10-19).
- **Colunas do SINASC que ficam de fora** (50 das 61):
  - `CODMUNNASC`: o município do parto. O território é o da residência, e o local do parto já está no estabelecimento;
  - `CONSULTAS`: é a faixa de `CONSPRENAT`;
  - `ESCMAEAGR1`: é calculada a partir de `ESCMAE2010` e `SERIESCMAE`. A antiga `ESCMAE` também fica de fora;
  - `DTNASCMAE`: a idade já está em `IDADEMAE`, que bate com a data em 99,98%, e a data de nascimento da mãe identifica mais do que o projeto precisa;
  - dados do recém-nascido (sexo, Apgar, anomalias), administrativos (lote, versão, datas de cadastro e recebimento) e da mãe que nenhum indicador usa (estado civil, ocupação, naturalidade, filhos anteriores);
  - qualquer uma pode entrar depois como coluna nova, sem mudar o resto do modelo.

### Domínios

| Tabela             | Atributos                                                  | Valores                                                                                                    |
| ------------------ | ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| `escolaridade_mae` | `cod_escolaridade` (PK), `descricao`                       | 0 Sem escolaridade, 1 Fundamental I, 2 Fundamental II, 3 Médio, 4 Superior incompleto, 5 Superior completo |
| `raca_cor`         | `cod_raca_cor` (PK), `descricao`                           | 1 Branca, 2 Preta, 3 Amarela, 4 Parda, 5 Indígena                                                          |
| `faixa_consultas`  | `cod_faixa_consultas` (PK), `descricao`, `consultas_min`, `consultas_max` | 1 Nenhuma (0), 2 De 1 a 3, 3 De 4 a 6, 4 Sete ou mais (`consultas_max` nulo)                     |
| `tipo_parto`       | `cod_tipo_parto` (PK), `descricao`                         | 1 Vaginal, 2 Cesário                                                                                       |
| `faixa_etaria`     | `id_faixa_etaria` (PK), `rotulo`, `idade_min`, `idade_max` | 10–14, 15–19, 20–34, 35+ (`idade_max` nulo)                                                                |

- Os códigos são os do dicionário do SINASC (`dados.md`), e o código de ignorado não entra: ele vira `NULL` no nascimento.
- `faixa_etaria` e `faixa_consultas` não têm FK. As views ligam cada nascimento pela idade (`idade_mae::int <@ int4range(idade_min, idade_max, '[]')`) e pelo número de consultas. O `int4range` trata o máximo nulo como sem limite; um `BETWEEN` deixaria a faixa 35+ vazia. O `::int` é obrigatório, porque o `<@` não aceita `smallint`. Assim as faixas ficam num lugar só, e mudar uma faixa não exige recarregar nada. Os códigos de `faixa_consultas` são os do `CONSULTAS` do SINASC, para bater com as tabulações do DATASUS.

### `variavel_censo`, `censo_municipio` e `censo_bairro`

Formato longo (decisão de 2026-10-18): uma linha por território e variável. O IBGE publica as mesmas variáveis por município e por bairro, então as duas tabelas de valores dividem a mesma `variavel_censo`.

| Tabela           | Atributo                | Tipo            | Nulo | Origem                                                                      |
| ---------------- | ----------------------- | --------------- | ---- | --------------------------------------------------------------------------- |
| `variavel_censo` | `cod_variavel` (PK)     | texto de até 10 | não  | código do IBGE, em maiúsculas (`V01023`, `V0001`)                           |
|                  | `tema`                  | texto           | não  | nome do arquivo (`demografia`, `renda_responsavel`, `entorno_moradores`...) |
|                  | `descricao`             | texto           | não  | dicionário do IBGE                                                          |
| `censo_municipio` | `cod_municipio` (PK, FK) | texto de 7      | não  | `CD_MUN` do Censo por município                                            |
|                  | `cod_variavel` (PK, FK) | texto de até 10 | não  |                                                                             |
|                  | `valor`                 | numérico        | sim  | `NULL` quando o IBGE marca o valor, nunca zero (no RS, nenhum vem marcado)  |
| `censo_bairro`   | `id_bairro` (PK, FK)    | inteiro pequeno | não  | bairro oficial correspondente ao `CD_BAIRRO`                                |
|                  | `cod_variavel` (PK, FK) | texto de até 10 | não  |                                                                             |
|                  | `valor`                 | numérico        | sim  | `NULL` quando o IBGE marca o valor (`X` ou `.`), nunca zero                 |

- **O que entra:** os 17 temas (os 13 da pasta principal, a renda e os 3 do entorno), por município e por bairro. Os 3.511 códigos não se repetem entre temas, e são os mesmos nos dois níveis.
- **A população em favelas** entra como uma variável a mais, calculada na carga: `FCU_V0001`, de tema `favelas`, com a soma do `v0001` dos setores de favela, por município e por bairro (`tratamento.md`).
- **As medianas** são as publicadas pelo IBGE em cada nível, nunca calculadas de outro.

### `estabelecimento`

| Atributo             | Tipo       | Nulo | Origem                                                        |
| -------------------- | ---------- | ---- | ------------------------------------------------------------- |
| `cnes` (PK)          | texto de 7 | não  | código CNES                                                   |
| `nome`               | texto      | não  | `NO_FANTASIA` do CNES                                         |
| `cod_municipio` (FK) | texto de 7 | sim  | `CO_MUNICIPIO_GESTOR`, pelos 6 dígitos; `NULL` fora do RS     |

A tabela tem os 711 estabelecimentos citados pelos nascimentos que existem no CNES, inclusive os 251 de outros estados, onde nasceram filhos de mães gaúchas. Os 29 códigos citados que não existem viram `NULL` no nascimento (`decisoes.md`, 2026-10-20, e o ponto em aberto de 2026-11-23). Por isso a FK de `nascimento.cnes_estabelecimento` existe. Até a opção F, o estabelecimento tinha bairro; a regra saiu em 2026-11-23.

## DER conceitual (etapa 17, refeito na etapa 41)

![DER conceitual](figuras/der_conceitual.png)

A figura é gerada por `figuras/gerar_der.py` (comando no início do script). Para mudar o desenho, edite o script e gere de novo; não edite o SVG à mão.

**Notação:** a de Heuser (*Projeto de Banco de Dados*), usada na disciplina:
- retângulo é entidade, losango é relacionamento;
- círculo é atributo, e o círculo cheio marca o identificador;
- a cardinalidade `(mín,máx)` fica junto da entidade e diz quantas ocorrências dela se ligam a uma ocorrência da outra ponta. Por exemplo, o `(1,1)` junto de Município, em "mãe reside em", quer dizer que cada nascimento tem exatamente um município de residência.

**O que o conceitual mostra diferente do banco.** O DER descreve o problema; o modelo lógico decide como gravar. As diferenças são:
- **Identificador do nascimento:** no DER é `(ano, contador)`, que é o que identifica um nascimento no SINASC. No banco, `id_nascimento` é a chave primária, e `(ano, contador)` fica como chave única. O ano sai da data de nascimento;
- **Domínios:** cada relacionamento com Escolaridade, Raça/cor e Tipo de parto vira uma FK em `nascimento`;
- **Censo 2022:** são dois relacionamentos N:N, de Município e de Bairro com Variável do Censo, com o atributo `valor`. No banco, eles viram `censo_municipio` e `censo_bairro`;
- **Faixa etária e faixa de consultas:** não têm relacionamento. A linha pontilhada indica que as views ligam cada nascimento a uma faixa pela idade da mãe ou pelo número de consultas;
- **Bairro "está em" Município:** no banco, é a coluna gerada `bairro.cod_municipio`, tirada do código do IBGE do bairro. O `(0,n)` junto de Bairro diz que só Porto Alegre tem bairros no banco;
- **Estabelecimento:** o `(0,1)` junto do Estabelecimento, em "nasce em", cobre os nascimentos sem estabelecimento (o `CODESTAB` vazio ou inexistente no CNES), e o `(0,1)` junto de Município, em "fica em", cobre os estabelecimentos de outros estados.

## Modelo lógico (etapa 18, refeito na etapa 42)

São as tabelas do PostgreSQL, em 3FN. É o que os arquivos de `sql/ddl/` criam. As construções menos comuns (faixas sem sobreposição, colunas geradas, índice único sobre expressão e as restrições de geometria) são testadas em `tests/test_ddl.py`.

**Valores fixos:** os domínios e as faixas são gravados pelo próprio `02_dominios.sql` (`decisoes.md`, 2026-10-19). O "Não informado" saiu em 2026-11-23.

### Território (`01_territorio.sql`)

| Tabela | Coluna | Tipo | Nulo | Restrição |
|---|---|---|---|---|
| `regiao_imediata` | `cod_regiao_imediata` | `char(6)` | não | PK; `CHECK (~ '^43[0-9]{4}$')` |
| | `nome` | `varchar(60)` | não | `UNIQUE` |
| | `geom` | `geometry(MultiPolygon, 31982)` | não | `CHECK (ST_IsValid(geom))` |
| `concentracao_urbana` | `cod_concentracao_urbana` | `char(7)` | não | PK; `CHECK (~ '^[0-9]{7}$')` |
| | `nome` | `varchar(80)` | não | `UNIQUE` |
| `municipio` | `cod_municipio` | `char(7)` | não | PK; `CHECK (~ '^43[0-9]{5}$')` |
| | `nome` | `varchar(60)` | não | `UNIQUE` |
| | `cod_regiao_imediata` | `char(6)` | não | FK → `regiao_imediata` |
| | `cod_concentracao_urbana` | `char(7)` | sim | FK → `concentracao_urbana` |
| | `geom` | `geometry(MultiPolygon, 31982)` | não | `CHECK (ST_IsValid(geom))` |
| `regiao_op` | `id_regiao_op` | `smallint` | não | PK |
| | `nome` | `varchar(40)` | não | `UNIQUE` |
| | `geom` | `geometry(MultiPolygon, 31982)` | não | `CHECK (ST_IsValid(geom))` |
| `bairro` | `id_bairro` | `smallint` | não | PK |
| | `codigo_ibge` | `char(10)` | não | `UNIQUE`; `CHECK (~ '^4314902[0-9]{3}$')` |
| | `cod_municipio` | `char(7)` | não | `GENERATED ALWAYS AS (left(codigo_ibge, 7)) STORED`; FK → `municipio` |
| | `nome` | `varchar(60)` | não | `UNIQUE` |
| | `id_regiao_op` | `smallint` | não | FK → `regiao_op` |
| | `geom` | `geometry(MultiPolygon, 31982)` | não | `CHECK (ST_IsValid(geom))` |

- **Índice único dos 6 dígitos:** `municipio (left(cod_municipio, 6))`. É o que garante a ligação do SINASC e do CNES.
- **Tamanhos:** o maior nome de município tem 26 caracteres, o de região imediata, 36, e o de concentração urbana, 63.
- **Geometria:** o tipo da coluna já recusa outro SRID e outro tipo de geometria. Os municípios do oeste do RS ficam fora do fuso 22 da UTM, e a área deles sai até cerca de 1% maior. Isso não afeta nenhum indicador, porque nenhum usa área (`tratamento.md`).

### Domínios e faixas (`02_dominios.sql`)

| Tabela | Colunas | Restrições |
|---|---|---|
| `escolaridade_mae`, `raca_cor`, `tipo_parto` | `cod_...` `smallint` PK; `descricao` `varchar(40)` não nulo | `descricao` é `UNIQUE` |
| `faixa_etaria` | `id_faixa_etaria` `smallint` PK; `rotulo` `varchar(10)` não nulo; `idade_min` `smallint` não nulo; `idade_max` `smallint` | ver abaixo |
| `faixa_consultas` | `cod_faixa_consultas` `smallint` PK; `descricao` `varchar(20)` não nulo; `consultas_min` `smallint` não nulo; `consultas_max` `smallint` | ver abaixo |

As duas tabelas de faixas têm:
- **o rótulo ou a descrição** como `UNIQUE`;
- **o máximo maior ou igual ao mínimo:** `CHECK (idade_max IS NULL OR idade_max >= idade_min)`. O máximo nulo quer dizer sem limite;
- **faixas sem sobreposição:** `EXCLUDE USING gist (int4range(idade_min, idade_max, '[]') WITH &&)`. Assim cada idade, ou cada número de consultas, cai em uma faixa no máximo, e a view nunca conta um nascimento duas vezes.

### Nascimentos (`03_nascimento.sql`)

| Coluna | Tipo | Nulo | Restrição |
|---|---|---|---|
| `id_nascimento` | `integer` | não | PK, `GENERATED ALWAYS AS IDENTITY` |
| `data_nascimento` | `date` | não | |
| `ano` | `smallint` | não | `GENERATED ALWAYS AS (extract(year FROM data_nascimento)::smallint) STORED` |
| `contador` | `integer` | não | `CHECK (contador > 0)`; `UNIQUE (ano, contador)` |
| `cod_municipio` | `char(7)` | não | FK → `municipio` |
| `idade_mae` | `smallint` | sim | `CHECK (idade_mae BETWEEN 1 AND 65)` |
| `cod_escolaridade` | `smallint` | sim | FK → `escolaridade_mae` |
| `serie_escolar_mae` | `smallint` | sim | `CHECK (serie_escolar_mae BETWEEN 1 AND 8)` |
| `cod_raca_cor` | `smallint` | sim | FK → `raca_cor` |
| `consultas_prenatal` | `smallint` | sim | `CHECK (consultas_prenatal BETWEEN 0 AND 98)` |
| `semanas_gestacao` | `smallint` | sim | `CHECK (semanas_gestacao BETWEEN 1 AND 98)` |
| `peso_g` | `smallint` | sim | `CHECK (peso_g BETWEEN 1 AND 8999)` |
| `cod_tipo_parto` | `smallint` | sim | FK → `tipo_parto` |
| `cnes_estabelecimento` | `char(7)` | sim | `CHECK (cnes_estabelecimento ~ '^[0-9]{7}$')` |

- **Os `CHECK` repetem as regras do `tratamento.md`.** Os limites são os que sobram depois de trocar o código de ignorado por `NULL`: idade 00 e acima de 65, consultas 99, semanas 99, peso 0000 e de 9000 para cima. Se a carga esquecer uma regra, o `INSERT` falha em vez de gravar o código como número. Os dados do RS ficam bem dentro dos limites (idade de 11 a 59 anos, de 19 a 45 semanas, peso de 100 a 6.672 g e até 72 consultas).
- **`ano` gerado:** o Postgres calcula a coluna a partir da data, e ninguém consegue gravar um ano diferente.
- **Sem `CHECK` no período:** a justificativa do início ainda está em aberto (`decisoes.md`).

### Censo 2022 (`04_indicadores.sql`)

| Tabela | Coluna | Tipo | Nulo | Restrição |
|---|---|---|---|---|
| `variavel_censo` | `cod_variavel` | `varchar(10)` | não | PK; `CHECK (cod_variavel = upper(cod_variavel))` |
| | `tema` | `varchar(40)` | não | |
| | `descricao` | `text` | não | |
| `censo_municipio` | `cod_municipio` | `char(7)` | não | PK; FK → `municipio` |
| | `cod_variavel` | `varchar(10)` | não | PK; FK → `variavel_censo` |
| | `valor` | `numeric` | sim | |
| `censo_bairro` | `id_bairro` | `smallint` | não | PK; FK → `bairro` |
| | `cod_variavel` | `varchar(10)` | não | PK; FK → `variavel_censo` |
| | `valor` | `numeric` | sim | |

### CNES (`05_estabelecimento.sql`)

`estabelecimento`:
- **colunas:** `cnes` `char(7)` PK, com o mesmo `CHECK` de sete dígitos; `nome` `varchar(120)` não nulo; `cod_municipio` `char(7)`, FK → `municipio`;
- **município nulo:** quando o estabelecimento fica fora do RS;
- **FK do nascimento:** o arquivo também cria a de `nascimento.cnes_estabelecimento`, com `ALTER TABLE`, porque `nascimento` vem antes no `sql/ddl`.

### Chaves estrangeiras

| De | Para |
|---|---|
| `municipio.cod_regiao_imediata` | `regiao_imediata` |
| `municipio.cod_concentracao_urbana` | `concentracao_urbana` |
| `bairro.cod_municipio` (coluna gerada) | `municipio` |
| `bairro.id_regiao_op` | `regiao_op` |
| `nascimento.cod_municipio` | `municipio` |
| `nascimento.cod_escolaridade`, `cod_raca_cor`, `cod_tipo_parto` | os domínios |
| `nascimento.cnes_estabelecimento` | `estabelecimento` |
| `censo_municipio.cod_municipio` | `municipio` |
| `censo_municipio.cod_variavel` | `variavel_censo` |
| `censo_bairro.id_bairro` | `bairro` |
| `censo_bairro.cod_variavel` | `variavel_censo` |
| `estabelecimento.cod_municipio` | `municipio` |

- **São 14 ao todo,** contando as três dos domínios.
- **Ação ao apagar ou mudar:** todas usam a padrão (`NO ACTION`). Apagar ou mudar um código que está em uso dá erro.
- **Sem cascata:** a carga recria tudo do zero, na ordem abaixo, e nunca precisa apagar um município que tem nascimentos.

### Índices

As chaves primárias e as restrições `UNIQUE` já criam índices. O de `(ano, contador)` também atende às consultas filtradas só pelo ano. Os índices a mais são:

| Índice | Para quê |
|---|---|
| `nascimento (cod_municipio, ano)` | o filtro de todas as análises: POA, os grupos e cada município, por ano |
| `municipio (left(cod_municipio, 6))`, único | a ligação pelos 6 dígitos do SINASC e do CNES |
| `municipio (cod_concentracao_urbana)` | o grupo de comparação "Grande POA" |
| `censo_municipio (cod_variavel)`, `censo_bairro (cod_variavel)` | as views buscam uma variável para todos os territórios, e a chave primária começa pelo território |

Ficam sem índice:
- **as geometrias:** nenhuma view faz junção espacial; a ligação de território é feita na carga;
- **as FKs de domínio em `nascimento`:** os domínios nunca são apagados, e as consultas partem do nascimento;
- **`idade_mae`:** as views agregam por município e ano, e o índice `(cod_municipio, ano)` já recorta POA.

### Normalização

- **1FN:** todo atributo guarda um valor só. A geometria é um valor do tipo do PostGIS. O formato longo do Censo evita uma tabela com 3.511 colunas, que mudaria a cada variável nova.
- **2FN:** as chaves primárias compostas são as de `censo_municipio` e `censo_bairro`, e o `valor` depende do território e da variável juntos. Em `nascimento`, a chave candidata `(ano, contador)` também é composta, e nenhum atributo depende só de uma das partes: o contador se repete de um ano para outro, e o ano sozinho não identifica nada.
- **3FN:** nenhum atributo que não é chave depende de outro que também não é:
  - o nome da região imediata e o da concentração urbana ficam nas suas tabelas, e não em `municipio`; o nome da região do OP fica em `regiao_op`, e não em `bairro`. O tema e a descrição de cada variável ficam em `variavel_censo`, e não nas tabelas de valores. A descrição de cada código fica no domínio;
  - o município do bairro também depende do `codigo_ibge`, mas é coluna gerada, como o `ano`: o banco a calcula e ela nunca discorda do código;
  - os valores derivados não são gravados. A faixa etária, a faixa de consultas e o atraso escolar são calculados nas views, e `CONSULTAS`, `ESCMAEAGR1` e `DTNASCMAE` ficam de fora;
  - o único caso a explicar é o `ano`, que depende de `data_nascimento`. Ele faz parte da chave candidata `(ano, contador)`, e a 3FN aceita dependência quando o atributo dependente faz parte de uma chave. Por isso o modelo está em 3FN, mas não na forma normal de Boyce-Codd, que a disciplina não exige. Como coluna gerada, o `ano` nunca discorda da data.

### Ordem de carga

1. domínios e faixas, gravados pelo `sql/ddl`;
2. `regiao_imediata`, `concentracao_urbana` e `municipio`;
3. `regiao_op` e `bairro`, que precisa de Porto Alegre em `municipio`;
4. `estabelecimento`, que precisa dos municípios e vem antes do nascimento, pela FK;
5. `nascimento`;
6. `variavel_censo`, `censo_municipio` e `censo_bairro`.

O `etl.reconstruir` faz os passos 2 a 6 nessa ordem, em cerca de 2 minutos.

## Views (`sql/views/`)

São a interface do banco com as análises e o Power BI: toda a lógica dos indicadores fica nelas, nunca no DAX. Os arquivos são numerados porque uma view pode usar outra, e são aplicados por `uv run python -m etl.banco` (ou pelo `etl.reconstruir`), porque o Docker só roda o `sql/ddl` ao subir.

| View | Uma linha por | O que traz |
|---|---|---|
| `vw_nascimento` | nascimento (RS) | as colunas de `nascimento` mais a faixa etária, a faixa de consultas, as séries concluídas e o atraso escolar, calculados (`tratamento.md`) |
| `vw_proporcao_cidade` | ano | em POA: nascidos vivos, nascidos de mães de 10–19, 10–14 e 15–19, e as proporções de cada faixa, em % |
| `vw_taxa_fecundidade_cidade` | triênio (uma linha só) | em POA: nascidos de mães de 15–19 em 2021–2023, a média anual, as mulheres de 15–19 do Censo 2022 e a taxa por mil |
| `vw_indicadores_bairro` | bairro de POA (94) | a região do OP, a população, as mulheres de 15–19 e os eixos sociais do Censo: renda média e mediana do responsável, alfabetização de 15+, população em favelas e moradores em face sem pavimentação, bueiro, iluminação e calçada, em contagem e em % |
| `vw_atraso_escolar_cidade` | ano | em POA: mães de 10–19, as sem informação de escolaridade e, para 10–19, 10–14 e 15–19, as com informação, as em atraso e a proporção em atraso |
| `vw_indicadores_municipio` | município do RS (497) | os mesmos eixos de `vw_indicadores_bairro`, com a região imediata e a concentração urbana |
| `vw_proporcao_grupo` | ano e grupo | o indicador principal em três grupos que somam o RS: Porto Alegre, o resto da concentração urbana de POA e o resto do RS |
| `vw_municipio_trienio` | município do RS (497) | no triênio 2021–2023: nascidos, proporção de 10–19, taxa de 15–19, a marca `analisavel` (300 ou mais nascimentos) e os eixos sociais |
| `vw_correlacao_municipio` | eixo social (7) | correlação de Pearson e de Spearman da proporção e da taxa com cada eixo, nos municípios analisáveis. As favelas ficam de fora (`decisoes.md`, 2026-11-23) |
| `vw_perfil_maes_poa` | grupo de idade, dimensão e categoria | em POA, 2017–2024: raça/cor, escolaridade, consultas de pré-natal, tipo de parto, prematuridade e baixo peso das mães de 10–19 e das de 20 ou mais, em contagem e em % |

- **POA nas views da cidade:** o banco tem o RS inteiro, então as views "da cidade" filtram `cod_municipio = '4314902'`. Um teste de cada uma grava um nascimento de outro município e confere que ele fica de fora.
- **Contagens junto das proporções:** uma proporção não pode ser somada nem tirada a média entre anos ou territórios. Quem quiser agregar recalcula a partir das contagens.
- **Arredondamento:** as proporções saem com 2 casas, como nos boletins da SMS.

## Em aberto

- **Revisão do modelo da opção F:** o Pedro autorizou a implementação direta em 2026-11-23; o modelo aguarda a revisão dele.
- **Estabelecimentos inexistentes no CNES, no RS inteiro:** em aberto em `decisoes.md`. Não muda o modelo.

## Diagrama (dbdiagram.io)

Para ver o diagrama, cole o código em [dbdiagram.io](https://dbdiagram.io). O tipo das geometrias aparece entre aspas só porque o dbdiagram não conhece o PostGIS.

```dbml
Project gravidez_adolescencia_poa {
  database_type: 'PostgreSQL'
  Note: 'Modelo lógico da opção F (2026-11-23): Porto Alegre no centro, municípios do RS como comparação. Restrições CHECK e EXCLUDE estão no modelo.md.'
}

// ---------- Território do RS (IBGE) ----------

Table regiao_imediata {
  cod_regiao_imediata char(6) [pk, note: 'CD_RGI do IBGE']
  nome varchar(60) [not null, unique]
  geom "geometry(MultiPolygon, 31982)" [not null]
  Note: '43 regiões geográficas imediatas do RS'
}

Table concentracao_urbana {
  cod_concentracao_urbana char(7) [pk, note: 'CD_CONCURB: código do município-sede']
  nome varchar(80) [not null, unique]
  Note: '14 concentrações urbanas do RS; a de Porto Alegre (4314902) é a Grande POA'
}

Table municipio {
  cod_municipio char(7) [pk, note: 'CD_MUN do IBGE; o SINASC e o CNES usam os 6 primeiros dígitos']
  nome varchar(60) [not null, unique]
  cod_regiao_imediata char(6) [not null, ref: > regiao_imediata.cod_regiao_imediata]
  cod_concentracao_urbana char(7) [ref: > concentracao_urbana.cod_concentracao_urbana, note: 'NULL: fora de qualquer concentração']
  geom "geometry(MultiPolygon, 31982)" [not null]
  indexes {
    "left(cod_municipio, 6)" [unique, note: 'a ligação pelos 6 dígitos']
    cod_concentracao_urbana
  }
  Note: '497 municípios do RS'
}

// ---------- Contexto de POA (mapas do ObservaPOA, código do IBGE) ----------

Table regiao_op {
  id_regiao_op smallint [pk, note: 'NUM do shapefile rop.zip, de 1 a 17']
  nome varchar(40) [not null, unique]
  geom "geometry(MultiPolygon, 31982)" [not null]
  Note: '17 regiões do Orçamento Participativo'
}

Table bairro {
  id_bairro smallint [pk, note: 'CODIGO do shapefile oficial (101 a 213)']
  codigo_ibge char(10) [not null, unique, note: 'CD_BAIRRO do Censo 2022, que usa outra numeração']
  cod_municipio char(7) [not null, ref: > municipio.cod_municipio, note: 'coluna gerada: left(codigo_ibge, 7)']
  nome varchar(60) [not null, unique, note: 'nome oficial, do shapefile']
  id_regiao_op smallint [not null, ref: > regiao_op.id_regiao_op, note: 'região com a maior parte da área']
  geom "geometry(MultiPolygon, 31982)" [not null]
  Note: '94 bairros oficiais de POA (Lei dos Bairros de 2016): contexto social, sem ligação com os nascimentos'
}

// ---------- Domínios (códigos do dicionário do SINASC) ----------

Table escolaridade_mae {
  cod_escolaridade smallint [pk]
  descricao varchar(40) [not null, unique]
  Note: 'ESCMAE2010: 0 Sem escolaridade, 1 Fundamental I, 2 Fundamental II, 3 Médio, 4 Superior incompleto, 5 Superior completo'
}

Table raca_cor {
  cod_raca_cor smallint [pk]
  descricao varchar(40) [not null, unique]
  Note: 'RACACORMAE: 1 Branca, 2 Preta, 3 Amarela, 4 Parda, 5 Indígena'
}

Table faixa_consultas {
  cod_faixa_consultas smallint [pk, note: 'código do CONSULTAS no SINASC']
  descricao varchar(20) [not null, unique]
  consultas_min smallint [not null]
  consultas_max smallint [note: 'NULL = sem limite (7 ou mais)']
  Note: 'Sem FK: as views ligam pelo número. 1 Nenhuma, 2 De 1 a 3, 3 De 4 a 6, 4 Sete ou mais'
}

Table tipo_parto {
  cod_tipo_parto smallint [pk]
  descricao varchar(40) [not null, unique]
  Note: 'PARTO: 1 Vaginal, 2 Cesário'
}

Table faixa_etaria {
  id_faixa_etaria smallint [pk]
  rotulo varchar(10) [not null, unique, note: '10–14, 15–19, 20–34, 35+']
  idade_min smallint [not null]
  idade_max smallint [note: 'NULL = sem limite (35+)']
  Note: 'Sem FK: as views ligam pela idade'
}

// ---------- Nascimentos (SINASC) ----------

Table nascimento {
  id_nascimento integer [pk, increment, note: 'GENERATED ALWAYS AS IDENTITY']
  data_nascimento date [not null, note: 'DTNASC']
  ano smallint [not null, note: 'coluna gerada a partir de data_nascimento']
  contador integer [not null, note: 'CONTADOR do DATASUS, único dentro de cada ano no RS']
  cod_municipio char(7) [not null, ref: > municipio.cod_municipio, note: 'CODMUNRES: município de residência da mãe']
  idade_mae smallint [note: 'IDADEMAE; NULL = ignorado']
  cod_escolaridade smallint [ref: > escolaridade_mae.cod_escolaridade, note: 'ESCMAE2010']
  serie_escolar_mae smallint [note: 'SERIESCMAE; NULL também quando não se aplica']
  cod_raca_cor smallint [ref: > raca_cor.cod_raca_cor, note: 'RACACORMAE']
  consultas_prenatal smallint [note: 'CONSPRENAT; vazio vira 0, 99 vira NULL']
  semanas_gestacao smallint [note: 'SEMAGESTAC']
  peso_g smallint [note: 'PESO, em gramas']
  cod_tipo_parto smallint [ref: > tipo_parto.cod_tipo_parto, note: 'PARTO']
  cnes_estabelecimento char(7) [ref: > estabelecimento.cnes, note: 'CODESTAB: onde a criança nasceu; código fora do CNES vira NULL']
  indexes {
    (ano, contador) [unique, note: 'chave natural: recarregar não duplica']
    (cod_municipio, ano)
  }
  Note: 'Todos os nascimentos de mães residentes no RS, 2017–2024. A mãe não é entidade. Faixas e atraso escolar são calculados nas views.'
}

// ---------- Censo 2022 (IBGE) ----------

Table variavel_censo {
  cod_variavel varchar(10) [pk, note: 'código do IBGE (V01023, V06006...) ou FCU_V0001 (população em favelas)']
  tema varchar(40) [not null, note: 'demografia, renda_responsavel, entorno_moradores, favelas etc.']
  descricao text [not null]
}

Table censo_municipio {
  cod_municipio char(7) [not null, ref: > municipio.cod_municipio]
  cod_variavel varchar(10) [not null, ref: > variavel_censo.cod_variavel]
  valor numeric [note: 'NULL quando o IBGE marca o valor, nunca zero']
  indexes {
    (cod_municipio, cod_variavel) [pk]
    cod_variavel
  }
  Note: 'Uma linha por município e variável (formato longo).'
}

Table censo_bairro {
  id_bairro smallint [not null, ref: > bairro.id_bairro]
  cod_variavel varchar(10) [not null, ref: > variavel_censo.cod_variavel]
  valor numeric [note: 'NULL quando o IBGE marca o valor (X ou ponto), nunca zero']
  indexes {
    (id_bairro, cod_variavel) [pk]
    cod_variavel
  }
  Note: 'Uma linha por bairro de POA e variável (formato longo).'
}

// ---------- CNES ----------

Table estabelecimento {
  cnes char(7) [pk]
  nome varchar(120) [not null, note: 'NO_FANTASIA']
  cod_municipio char(7) [ref: > municipio.cod_municipio, note: 'CO_MUNICIPIO_GESTOR; NULL fora do RS']
  Note: 'Os 711 estabelecimentos citados que existem no CNES, inclusive os 251 de outros estados.'
}

// ---------- Views (sql/views) ----------

Note views {
'''
As views não aparecem como tabelas no dbdiagram. São elas que o Power BI consome:
- vw_nascimento: nascimento com faixa etária, faixa de consultas e atraso escolar
- vw_proporcao_cidade: proporção de nascidos de mães de 10–19 em POA, por ano (indicador principal)
- vw_taxa_fecundidade_cidade: taxa de fecundidade de 15–19 de POA no triênio 2021–2023
- vw_indicadores_bairro: eixos sociais do Censo, uma linha por bairro de POA
- vw_atraso_escolar_cidade: atraso escolar das mães de 10–19 de POA, por ano
- vw_indicadores_municipio: eixos sociais do Censo, uma linha por município do RS
- vw_proporcao_grupo: proporção por ano em POA, no resto da Grande POA e no resto do RS
- vw_municipio_trienio: proporção, taxa e eixos sociais por município, no triênio
- vw_correlacao_municipio: correlação dos indicadores com cada eixo social
- vw_perfil_maes_poa: perfil das mães de 10–19 de POA contra as de 20 ou mais
'''
}

TableGroup territorio {
  regiao_imediata
  concentracao_urbana
  municipio
}

TableGroup contexto_poa {
  regiao_op
  bairro
  censo_bairro
}

TableGroup dominios {
  escolaridade_mae
  raca_cor
  faixa_consultas
  tipo_parto
  faixa_etaria
}

TableGroup sinasc {
  nascimento
}

TableGroup censo {
  variavel_censo
  censo_municipio
}

TableGroup cnes {
  estabelecimento
}
```
