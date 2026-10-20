# Modelo de dados

Entidades, atributos e relacionamentos do banco: a lista da etapa 16, o DER conceitual (etapa 17) e o modelo lógico (etapa 18). As decisões citadas estão em `decisoes.md`.

**Situação:** lista da etapa 16, proposta pelo Claude em 2026-10-18 e aprovada pelo Pedro em 2026-10-19. No mesmo dia, a faixa de consultas deixou de ser gravada (`decisoes.md`), e o Pedro aprovou o modelo lógico (etapa 18). O esquema está em `sql/ddl/` desde 2026-10-19 (etapas 19 a 22), testado em `tests/test_ddl.py`.

## Visão geral

```
regiao_op 1──N bairro 1──N nascimento N──1 domínios (escolaridade, raça/cor, parto)
                      1──N censo_bairro N──1 variavel_censo
                      1──N estabelecimento 1──N nascimento   (etapa 37)
```

| Entidade                                                        | O que é                                                 | Linhas           | Fonte                                                |
| --------------------------------------------------------------- | ------------------------------------------------------- | ---------------- | ---------------------------------------------------- |
| `regiao_op`                                                     | Região do Orçamento Participativo                       | 17               | ObservaPOA (`rop.zip`)                               |
| `bairro`                                                        | Bairro oficial, mais o registro "Não informado"         | 95               | ObservaPOA (`bairros_vigentes.zip`) e código do IBGE |
| `nascimento`                                                    | Um nascido vivo de mãe residente em POA, de 2017 a 2024 | 122.621          | SINASC                                               |
| `escolaridade_mae`, `raca_cor`, `tipo_parto`                    | Domínios: o significado de cada código do SINASC        | de 2 a 6 cada    | dicionário do SINASC                                 |
| `faixa_etaria`, `faixa_consultas`                               | Faixas usadas nas views: idade da mãe e consultas       | 4 cada           | decisão do grupo; dicionário do SINASC               |
| `variavel_censo`                                                | Uma variável do Censo por bairro, com tema e descrição  | 3.512            | dicionários do IBGE                                  |
| `censo_bairro`                                                  | O valor de uma variável num bairro                      | 330.128          | Censo 2022 por bairro                                |
| `estabelecimento`                                               | Estabelecimento de saúde citado pelos nascimentos       | 157              | CNES                                                 |

## Entidades e atributos

### `regiao_op`

| Atributo            | Tipo            | Nulo | Origem                                            |
| ------------------- | --------------- | ---- | ------------------------------------------------- |
| `id_regiao_op` (PK) | inteiro pequeno | não  | `NUM` do shapefile, de 1 a 17                     |
| `nome`              | texto           | não  | `NOME`, único                                     |
| `geom`              | multipolígono   | não  | polígonos unidos por região (Ilhas tem 34 partes) |

### `bairro`

| Atributo            | Tipo            | Nulo | Origem                                                             |
| ------------------- | --------------- | ---- | ------------------------------------------------------------------ |
| `id_bairro` (PK)    | inteiro pequeno | não  | `CODIGO` do shapefile oficial (101 a 213); **0 = "Não informado"** |
| `codigo_ibge`       | texto de 10     | sim  | `CD_BAIRRO` do Censo, ligado pelo nome normalizado; único          |
| `nome`              | texto           | não  | `NOME` do shapefile, único                                         |
| `id_regiao_op` (FK) | inteiro pequeno | sim  | região com a maior parte da área (`tratamento.md`)                 |
| `geom`              | multipolígono   | sim  | polígonos unidos por bairro (Arquipélago tem 34 partes)            |

- O registro "Não informado" é o único sem código do IBGE, sem região e sem geometria. Uma restrição `CHECK` garante isso: se `id_bairro <> 0`, os três são obrigatórios.
- O código oficial serve de chave porque é estável, vem da fonte dos mapas e não usa o 0. O nome normalizado não é guardado, porque é derivado do nome e só serve para casar as fontes na carga.

### `nascimento`

Uma linha por nascido vivo. A mãe não é entidade: os dados dela são atributos do nascimento.

| Atributo                   | Tipo            | Nulo | Origem (SINASC)                      |
| -------------------------- | --------------- | ---- | ------------------------------------ |
| `id_nascimento` (PK)       | inteiro         | não  | gerado pelo banco                    |
| `ano`                      | inteiro pequeno | não  | gerado a partir de `data_nascimento` |
| `contador`                 | inteiro         | não  | `CONTADOR`, único dentro de cada ano |
| `data_nascimento`          | data            | não  | `DTNASC`                             |
| `id_bairro` (FK)           | inteiro pequeno | não  | 0 até a resposta da SMS              |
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
- **Índice:** `(id_bairro, ano)`, o filtro das análises territoriais.
- **Nulos:** os códigos de ignorado viram `NULL` na carga (`tratamento.md`).
- **`ano` gerado:** ele repete a informação de `data_nascimento`. Por isso é uma coluna gerada pelo próprio Postgres (`GENERATED ALWAYS AS ... STORED`), que nunca fica diferente da data.
- **Só o número de consultas:** `CONSULTAS` é a faixa de `CONSPRENAT` em todos os registros, então não é guardada (decisão de 2026-10-19). O `CONSPRENAT` vazio vira 0, porque esses registros têm `CONSULTAS` = nenhuma.
- **Calculados nas views, não gravados:** faixa etária, faixa de consultas e atraso escolar (decisões de 2026-10-18 e 2026-10-19).
- **Colunas do SINASC que ficam de fora** (50 das 61):
  - `CODMUNRES`: é sempre 431490, o recorte;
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

### `variavel_censo` e `censo_bairro`

Formato longo (decisão de 2026-10-18): uma linha por bairro e variável.

| Tabela           | Atributo                | Tipo            | Nulo | Origem                                                                      |
| ---------------- | ----------------------- | --------------- | ---- | --------------------------------------------------------------------------- |
| `variavel_censo` | `cod_variavel` (PK)     | texto de até 10 | não  | código do IBGE, em maiúsculas (`V01023`, `V0001`)                           |
|                  | `tema`                  | texto           | não  | nome do arquivo (`demografia`, `renda_responsavel`, `entorno_moradores`...) |
|                  | `descricao`             | texto           | não  | dicionário do IBGE                                                          |
| `censo_bairro`   | `id_bairro` (PK, FK)    | inteiro pequeno | não  | bairro oficial correspondente ao `CD_BAIRRO`                                |
|                  | `cod_variavel` (PK, FK) | texto de até 10 | não  |                                                                             |
|                  | `valor`                 | numérico        | sim  | `NULL` quando o IBGE marca o valor (`X` ou `.`), nunca zero                 |

- **O que entra:** os 17 temas por bairro (os 13 da pasta principal, a renda e os 3 do entorno). Os 3.511 códigos não se repetem entre temas.
- **A população em favelas** entra como uma variável a mais, calculada na carga: `FCU_V0001`, de tema `favelas`, com a soma do `v0001` dos setores de favela (`tratamento.md`).
- **O "Não informado"** não tem linhas no Censo.

### `estabelecimento` (etapa 37)

| Atributo         | Tipo            | Nulo | Origem           |
| ---------------- | --------------- | ---- | ---------------- |
| `cnes` (PK)      | texto de 7      | não  | código CNES      |
| `nome`           | texto           | não  | `NO_FANTASIA` do CNES |
| `id_bairro` (FK) | inteiro pequeno | sim  | texto ou coordenadas do CNES (`decisoes.md`, 2026-10-20) |

A tabela tem os 157 estabelecimentos citados pelos nascimentos que existem no CNES, inclusive os de fora de POA. Os outros 3 códigos citados não existem e viram `NULL` no nascimento (`decisoes.md`, 2026-10-20). Por isso a FK de `nascimento.cnes_estabelecimento` existe.

## DER conceitual (etapa 17)

![DER conceitual](figuras/der_conceitual.png)

A figura é gerada por `figuras/gerar_der.py` (comando no início do script). Para mudar o desenho, edite o script e gere de novo; não edite o SVG à mão.

**Notação:** a de Heuser (*Projeto de Banco de Dados*), usada na disciplina:
- retângulo é entidade, losango é relacionamento;
- círculo é atributo, e o círculo cheio marca o identificador;
- a cardinalidade `(mín,máx)` fica junto da entidade e diz quantas ocorrências dela se ligam a uma ocorrência da outra ponta. Por exemplo, o `(0,1)` junto de Bairro, em "mãe reside em", quer dizer que cada nascimento tem no máximo um bairro, e pode não ter nenhum.

**O que o conceitual mostra diferente do banco.** O DER descreve o problema; o modelo lógico (etapa 18) decide como gravar. As diferenças são:
- **Bairro desconhecido:** no DER, o nascimento tem `(0,1)` bairro. No banco, isso vira o registro "Não informado", e a FK fica `NOT NULL`;
- **Identificador do nascimento:** no DER é `(ano, contador)`, que é o que identifica um nascimento no SINASC. No banco, `id_nascimento` é a chave primária, e `(ano, contador)` fica como chave única. O ano sai da data de nascimento;
- **Domínios:** cada relacionamento com Escolaridade, Raça/cor e Tipo de parto vira uma FK em `nascimento`;
- **Censo 2022:** é um relacionamento N:N entre Bairro e Variável do Censo, com o atributo `valor`. No banco, ele vira a tabela `censo_bairro`;
- **Faixa etária e faixa de consultas:** não têm relacionamento. A linha pontilhada indica que as views ligam cada nascimento a uma faixa pela idade da mãe ou pelo número de consultas;
- **Estabelecimento:** era opcional e aparecia tracejado. Entrou no banco na etapa 37 (2026-10-20), com a FK do nascimento, e a figura foi refeita com traço contínuo. No DER, o `(0,1)` junto do Estabelecimento cobre os nascimentos sem estabelecimento: os com `CODESTAB` vazio e os com código inexistente no CNES.

## Modelo lógico (etapa 18)

São as tabelas do PostgreSQL, em 3FN. É o que os arquivos de `sql/ddl/` criam nas etapas 19 a 22. As construções menos comuns (faixas sem sobreposição, `ano` gerado e as restrições de geometria) foram testadas no banco do projeto em 2026-10-19.

**Valores fixos:** o "Não informado", os domínios e as faixas são gravados pelos próprios arquivos de `sql/ddl/` (`decisoes.md`, 2026-10-19). O "Não informado" fica em `01_territorio.sql`, e os domínios e as faixas em `02_dominios.sql`.

### Território (`01_territorio.sql`)

**`regiao_op`**

| Coluna | Tipo | Nulo | Restrição |
|---|---|---|---|
| `id_regiao_op` | `smallint` | não | PK |
| `nome` | `varchar(40)` | não | `UNIQUE` |
| `geom` | `geometry(MultiPolygon, 31982)` | não | `CHECK (ST_IsValid(geom))` |

**`bairro`**

| Coluna | Tipo | Nulo | Restrição |
|---|---|---|---|
| `id_bairro` | `smallint` | não | PK; 0 é o "Não informado" |
| `codigo_ibge` | `char(10)` | sim | `UNIQUE`; `CHECK (codigo_ibge ~ '^4314902[0-9]{3}$')` |
| `nome` | `varchar(60)` | não | `UNIQUE` |
| `id_regiao_op` | `smallint` | sim | FK → `regiao_op` |
| `geom` | `geometry(MultiPolygon, 31982)` | sim | `CHECK (ST_IsValid(geom))` |

- **Restrição da tabela:** `CHECK (id_bairro = 0 OR (codigo_ibge IS NOT NULL AND id_regiao_op IS NOT NULL AND geom IS NOT NULL))`. Só o "Não informado" pode ficar sem código do IBGE, região e geometria.
- **Tamanhos:** o maior nome de bairro tem 20 caracteres e o de região, 18.
- **Geometria:** o tipo da coluna já recusa outro SRID e outro tipo de geometria. Um `Polygon` simples é convertido sozinho para `MultiPolygon` pelo PostGIS 3.6 ao gravar.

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
| `id_bairro` | `smallint` | não | FK → `bairro`; `DEFAULT 0` |
| `idade_mae` | `smallint` | sim | `CHECK (idade_mae BETWEEN 1 AND 65)` |
| `cod_escolaridade` | `smallint` | sim | FK → `escolaridade_mae` |
| `serie_escolar_mae` | `smallint` | sim | `CHECK (serie_escolar_mae BETWEEN 1 AND 8)` |
| `cod_raca_cor` | `smallint` | sim | FK → `raca_cor` |
| `consultas_prenatal` | `smallint` | sim | `CHECK (consultas_prenatal BETWEEN 0 AND 98)` |
| `semanas_gestacao` | `smallint` | sim | `CHECK (semanas_gestacao BETWEEN 1 AND 98)` |
| `peso_g` | `smallint` | sim | `CHECK (peso_g BETWEEN 1 AND 8999)` |
| `cod_tipo_parto` | `smallint` | sim | FK → `tipo_parto` |
| `cnes_estabelecimento` | `char(7)` | sim | `CHECK (cnes_estabelecimento ~ '^[0-9]{7}$')` |

- **Os `CHECK` repetem as regras do `tratamento.md`.** Os limites são os que sobram depois de trocar o código de ignorado por `NULL`: idade 00 e acima de 65, consultas 99, semanas 99, peso 0000 e de 9000 para cima. Se a carga esquecer uma regra, o `INSERT` falha em vez de gravar o código como número. Os dados de POA ficam bem dentro dos limites (idade de 12 a 56 anos, de 19 a 45 semanas, peso de 100 a 6.035 g e até 41 consultas).
- **`ano` gerado:** o Postgres calcula a coluna a partir da data, e ninguém consegue gravar um ano diferente.
- **Sem `CHECK` no período:** o início do período ainda depende da SMS (`decisoes.md`).

### Censo 2022 (`04_indicadores.sql`)

| Tabela | Coluna | Tipo | Nulo | Restrição |
|---|---|---|---|---|
| `variavel_censo` | `cod_variavel` | `varchar(10)` | não | PK; `CHECK (cod_variavel = upper(cod_variavel))` |
| | `tema` | `varchar(40)` | não | |
| | `descricao` | `text` | não | |
| `censo_bairro` | `id_bairro` | `smallint` | não | PK; FK → `bairro`; `CHECK (id_bairro <> 0)` |
| | `cod_variavel` | `varchar(10)` | não | PK; FK → `variavel_censo` |
| | `valor` | `numeric` | sim | |

### CNES (`05_estabelecimento.sql`, etapa 37)

`estabelecimento`:
- **colunas:** `cnes` `char(7)` PK, com o mesmo `CHECK` de sete dígitos; `nome` `varchar(120)` não nulo; `id_bairro` `smallint`, FK → `bairro`, com `CHECK (id_bairro <> 0)`;
- **bairro nulo:** quando o estabelecimento fica fora de POA, ou quando nem o texto nem as coordenadas do CNES dão um bairro (1 caso, o PA Saúde Restinga);
- **FK do nascimento:** o arquivo também cria a de `nascimento.cnes_estabelecimento`, com `ALTER TABLE`, porque `nascimento` vem antes no `sql/ddl`.

### Chaves estrangeiras

| De | Para |
|---|---|
| `bairro.id_regiao_op` | `regiao_op` |
| `nascimento.id_bairro` | `bairro` |
| `nascimento.cod_escolaridade`, `cod_raca_cor`, `cod_tipo_parto` | os domínios |
| `censo_bairro.id_bairro` | `bairro` |
| `censo_bairro.cod_variavel` | `variavel_censo` |
| `nascimento.cnes_estabelecimento` | `estabelecimento` |
| `estabelecimento.id_bairro` | `bairro` |

- **Ação ao apagar ou mudar:** todas usam a padrão (`NO ACTION`). Apagar ou mudar um código que está em uso dá erro.
- **Sem cascata:** a carga recria tudo do zero, na ordem abaixo, e nunca precisa apagar um bairro que tem nascimentos.

### Índices

As chaves primárias e as restrições `UNIQUE` já criam índices. O de `(ano, contador)` também atende às consultas filtradas só pelo ano. Os índices a mais são:

| Índice | Para quê |
|---|---|
| `nascimento (id_bairro, ano)` | séries por bairro e por região, o filtro das análises territoriais |
| `censo_bairro (cod_variavel)` | as views buscam uma variável para todos os bairros, e a chave primária começa pelo bairro |

Ficam sem índice:
- **as geometrias:** com 17 e 95 linhas, ler a tabela inteira é mais rápido que usar um índice espacial;
- **as FKs de domínio em `nascimento`:** os domínios nunca são apagados, e as consultas partem do nascimento;
- **`idade_mae`:** as views percorrem os 122 mil nascimentos de qualquer jeito.

### Normalização

- **1FN:** todo atributo guarda um valor só. A geometria é um valor do tipo do PostGIS. O formato longo do Censo evita uma tabela com 3.511 colunas, que mudaria a cada variável nova.
- **2FN:** a única chave primária composta é a de `censo_bairro`, e o `valor` depende do bairro e da variável juntos. Em `nascimento`, a chave candidata `(ano, contador)` também é composta, e nenhum atributo depende só de uma das partes: o contador se repete de um ano para outro, e o ano sozinho não identifica nada.
- **3FN:** nenhum atributo que não é chave depende de outro que também não é:
  - o nome da região fica em `regiao_op`, e não em `bairro`. O tema e a descrição de cada variável ficam em `variavel_censo`, e não em `censo_bairro`. A descrição de cada código fica no domínio;
  - os valores derivados não são gravados. A faixa etária, a faixa de consultas e o atraso escolar são calculados nas views, e `CONSULTAS`, `ESCMAEAGR1` e `DTNASCMAE` ficam de fora;
  - o único caso a explicar é o `ano`, que depende de `data_nascimento`. Ele faz parte da chave candidata `(ano, contador)`, e a 3FN aceita dependência quando o atributo dependente faz parte de uma chave. Por isso o modelo está em 3FN, mas não na forma normal de Boyce-Codd, que a disciplina não exige. Como coluna gerada, o `ano` nunca discorda da data.

### Ordem de carga

1. `regiao_op`;
2. `bairro`, com o "Não informado";
3. domínios e faixas;
4. `estabelecimento`, que precisa dos bairros e vem antes do nascimento, pela FK;
5. `nascimento`;
6. `variavel_censo`;
7. `censo_bairro`.

Os passos 2 e 3 já vêm do `sql/ddl`, e o `etl.reconstruir` faz o resto nessa ordem.

## Views (`sql/views/`)

São a interface do banco com as análises e o Power BI: toda a lógica dos indicadores fica nelas, nunca no DAX. Os arquivos são numerados porque uma view pode usar outra, e são aplicados por `uv run python -m etl.banco` (ou pelo `etl.reconstruir`), porque o Docker só roda o `sql/ddl` ao subir.

| View | Uma linha por | O que traz |
|---|---|---|
| `vw_nascimento` | nascimento | as colunas de `nascimento` mais a faixa etária, a faixa de consultas, as séries concluídas e o atraso escolar, calculados (`tratamento.md`) |
| `vw_proporcao_cidade` | ano | nascidos vivos, nascidos de mães de 10–19, 10–14 e 15–19, e as proporções de cada faixa, em % |
| `vw_indicadores_bairro` | bairro oficial (94) | a região, a população, as mulheres de 15–19 e os eixos sociais do Censo: renda média e mediana do responsável, alfabetização de 15+, população em favelas e moradores em face sem pavimentação, bueiro, iluminação e calçada, em contagem e em % |
| `vw_atraso_escolar_cidade` | ano | mães de 10–19, as sem informação de escolaridade e, para 10–19, 10–14 e 15–19, as com informação, as em atraso e a proporção em atraso |
| `vw_taxa_fecundidade_cidade` | triênio (uma linha só) | nascidos de mães de 15–19 em 2021–2023, a média anual, as mulheres de 15–19 do Censo 2022 e a taxa por mil |

- **Contagens junto das proporções:** uma proporção não pode ser somada nem tirada a média entre anos ou territórios. Quem quiser agregar recalcula a partir das contagens.
- **Arredondamento:** as proporções saem com 2 casas, como nos boletins da SMS.

## Em aberto

- **Pesos implausíveis:** o tratamento é decidido na etapa 25. Não muda o modelo.

## Diagrama (dbdiagram.io)

Para ver o diagrama, cole o código em [dbdiagram.io](https://dbdiagram.io). O tipo das geometrias aparece entre aspas só porque o dbdiagram não conhece o PostGIS.

```dbml
Project gravidez_adolescencia_poa {
  database_type: 'PostgreSQL'
  Note: 'Modelo lógico da etapa 18, aprovado em 2026-10-19, com o CNES da etapa 37 (2026-10-20). Restrições CHECK e EXCLUDE estão no modelo.md.'
}

// ---------- Território (mapas do ObservaPOA, código do IBGE) ----------

Table regiao_op {
  id_regiao_op smallint [pk, note: 'NUM do shapefile rop.zip, de 1 a 17']
  nome varchar(40) [not null, unique]
  geom "geometry(MultiPolygon, 31982)" [not null]
  Note: '17 regiões do Orçamento Participativo'
}

Table bairro {
  id_bairro smallint [pk, note: 'CODIGO do shapefile oficial (101 a 213); 0 = Não informado']
  codigo_ibge char(10) [unique, note: 'CD_BAIRRO do Censo 2022, que usa outra numeração']
  nome varchar(60) [not null, unique, note: 'nome oficial, do shapefile']
  id_regiao_op smallint [ref: > regiao_op.id_regiao_op, note: 'região com a maior parte da área; NULL só no Não informado']
  geom "geometry(MultiPolygon, 31982)" [note: 'NULL só no Não informado']
  Note: '94 bairros oficiais (Lei dos Bairros de 2016) mais o registro Não informado'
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
  Note: 'Sem FK: as views ligam pelo número (consultas_prenatal entre consultas_min e consultas_max). 1 Nenhuma, 2 De 1 a 3, 3 De 4 a 6, 4 Sete ou mais'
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
  Note: 'Sem FK: as views ligam pela idade (idade_mae entre idade_min e idade_max)'
}

// ---------- Nascimentos (SINASC) ----------

Table nascimento {
  id_nascimento integer [pk, increment, note: 'GENERATED ALWAYS AS IDENTITY']
  data_nascimento date [not null, note: 'DTNASC']
  ano smallint [not null, note: 'coluna gerada a partir de data_nascimento']
  contador integer [not null, note: 'CONTADOR do DATASUS, único dentro de cada ano']
  id_bairro smallint [not null, default: 0, ref: > bairro.id_bairro, note: 'todos 0 (Não informado) até a resposta da SMS']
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
    (id_bairro, ano)
  }
  Note: 'Todos os nascimentos de mães residentes em POA, 2017–2024. A mãe não é entidade. Faixas e atraso escolar são calculados nas views.'
}

// ---------- Censo 2022 por bairro (IBGE) ----------

Table variavel_censo {
  cod_variavel varchar(10) [pk, note: 'código do IBGE (V01023, V06006...) ou FCU_V0001 (população em favelas)']
  tema varchar(40) [not null, note: 'demografia, renda_responsavel, entorno_moradores, favelas etc.']
  descricao text [not null]
}

Table censo_bairro {
  id_bairro smallint [not null, ref: > bairro.id_bairro]
  cod_variavel varchar(10) [not null, ref: > variavel_censo.cod_variavel]
  valor numeric [note: 'NULL quando o IBGE marca o valor (X ou ponto), nunca zero']
  indexes {
    (id_bairro, cod_variavel) [pk]
    cod_variavel [note: 'as views buscam uma variável para todos os bairros']
  }
  Note: 'Uma linha por bairro e variável (formato longo). As views viram isso em colunas.'
}

// ---------- CNES (etapa 37) ----------

Table estabelecimento {
  cnes char(7) [pk]
  nome varchar(120) [not null, note: 'NO_FANTASIA']
  id_bairro smallint [ref: > bairro.id_bairro, note: 'pelo bairro escrito, ou pelas coordenadas; NULL fora de POA ou desconhecido']
  Note: 'Os 157 estabelecimentos citados que existem no CNES, inclusive os de fora de POA; bairro só para os de POA.'
}

// ---------- Views (sql/views) ----------

Note views {
'''
As views não aparecem como tabelas no dbdiagram. São elas que o Power BI consome:
- vw_nascimento: nascimento com faixa etária, faixa de consultas e atraso escolar
- vw_proporcao_cidade: proporção de nascidos de mães de 10–19, por ano (indicador principal)
- vw_taxa_fecundidade_cidade: taxa de fecundidade de 15–19 do triênio 2021–2023
- vw_indicadores_bairro: eixos sociais do Censo, uma linha por bairro
- vw_atraso_escolar_cidade: atraso escolar das mães de 10–19, por ano
'''
}

TableGroup territorio {
  regiao_op
  bairro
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
  censo_bairro
}

TableGroup cnes {
  estabelecimento
}
```
