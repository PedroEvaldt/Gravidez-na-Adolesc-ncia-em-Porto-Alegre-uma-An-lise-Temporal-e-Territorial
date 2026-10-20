# Tratamento dos dados

Registro de cada decisão de limpeza ou transformação, com o motivo. Este arquivo vira a seção de tratamento de dados do artigo.

## SINASC

### Códigos de ignorado viram ausente

- **Regra:** cada valor abaixo vira `NULL` na carga:

  | Variável | Vira `NULL` |
  |---|---|
  | `ESCMAE2010`, `PARTO` | 9 e vazio |
  | `ESCMAEAGR1` | 09 e vazio |
  | `RACACORMAE` | 9 e vazio |
  | `IDADEMAE` | 00, acima de 65 e vazio |
  | `CONSPRENAT` | 99 (o vazio vira 0, ver abaixo) |
  | `SEMAGESTAC` | 99 e vazio |
  | `PESO` | 0000, 9000 ou mais, e vazio |
  | `SERIESCMAE` | vazio |

- **Motivo:** a decisão fechada manda tratar o código de ignorado como ausente, conferindo com o dicionário. Os códigos vêm de duas fontes:
  - do dicionário oficial, para as variáveis categóricas;
  - dos `.cnv` do TabNet, para as numéricas, que o dicionário só descreve como "números".

  O `RACACORMAE` não tem código de ignorado no dicionário, mas o TabNet conta o 9 como "em branco". O 9 não aparece nos dados de POA e fica na regra por segurança.
- **`CONSPRENAT` vazio vira 0:** os 252 registros com ele vazio têm `CONSULTAS = 1` (nenhuma consulta). A faixa `CONSULTAS` não é carregada, porque é calculada a partir do número (`decisoes.md`, 2026-10-19).
- **`SERIESCMAE` vazia:** nos níveis sem série (sem escolaridade e superior) ela significa "não se aplica", e não falta de dado. A diferença importa para o atraso escolar, cuja regra é decidida na etapa 25.
- **Situação:** definida na etapa 14 (2026-10-18), a partir do dicionário, e escrita em `etl/sinasc.py` na etapa 25 (2026-10-19). Aplicada aos 122.621 nascimentos, carregados na etapa 26, deu os mesmos números de ausentes do `dados.md`.

### Código de estabelecimento inexistente vira ausente

- **Regra:** o `CODESTAB` que não está na tabela `estabelecimento` vira `NULL` na carga do SINASC.
- **Motivo:** 3 códigos citados (`0000296`, `2227886` e `8007209`, em 98 nascimentos) não existem em nenhuma base do CNES consultada (`decisoes.md`, 2026-10-20). Os 98 nascimentos foram em hospital, então o mais provável é erro de digitação.
- **Efeito:** 918 nascimentos ficam sem estabelecimento: 820 com o campo vazio e 98 com código inexistente.
- **Proteção:** a carga para com erro se a tabela `estabelecimento` estiver vazia, para não anular todos os códigos quando o CNES não foi carregado antes.
- **Situação:** aplicada na etapa 37, em 2026-10-20.

### Atraso escolar das mães adolescentes

- **Regra:** calculada na view `vw_nascimento`, em dois passos:
  1. **séries concluídas da educação básica**, de 0 a 11, na escala da Declaração de Nascido Vivo, que divide o fundamental em 8 séries:

     | Nível (`ESCMAE2010`) | Série (`SERIESCMAE`) | Séries concluídas |
     |---|---|---|
     | 0 Sem escolaridade | — | 0 |
     | 1 Fundamental I | 1 a 4 | a série |
     | 2 Fundamental II | 5 a 8 | a série |
     | 3 Médio | 1 a 3 | 8 + a série |
     | 4 e 5 Superior | — | 11 |

  2. **atraso:** para mães de 10 a 19 anos, quando as séries concluídas ficam 2 ou mais abaixo do esperado para a idade (idade − 7), ou seja, quando `séries concluídas ≤ idade − 9`.
- **Esperado para a idade:** o fundamental completo aos 15 anos e o médio completo aos 18, como no ensino fundamental de 9 anos, em que a criança entra no 1º ano aos 6.
- **Motivo:** é o critério da distorção idade-série do INEP (2 anos ou mais acima da idade recomendada para a série), adaptado para a série concluída (`decisoes.md`, 2026-10-19). A folga de 2 anos absorve a diferença entre a idade no parto e a idade na data de corte da escola.
- **Ausente (`NULL`):** mãe fora de 10–19 anos, nível ignorado, ou nível com série vazia ou fora do nível. Nas mães de 10–19 de 2017–2024, são 27 de 10.760.
- **Efeito:** 64,4% das mães de 10–19 estão em atraso (19,9% nas de 10–14 e 66,0% nas de 15–19), na conta feita em Python antes da view.
- **Situação:** decidida em 2026-10-19 e escrita na view no mesmo dia (etapa 25).

### Pesos implausíveis mantidos

- **Regra:** o peso é gravado como vem, depois de trocar os códigos de ignorado por `NULL`. Os 7 valores implausíveis (`dados.md`) ficam.
- **Motivo:** o peso não entra em nenhum indicador do projeto, e anular os 7 exigiria uma regra criada só para eles (`decisoes.md`, 2026-10-19).

## Censo 2022

### População em favelas por bairro

- **Regra:** para cada bairro, soma-se a população (`v0001`) dos setores censitários do tema básico com `CD_FCU` diferente de `.`, agrupando pelo `CD_BAIRRO` do setor. O total do bairro é a mesma soma sem o filtro, que tem que dar a população publicada por bairro.
- **Motivo:** os agregados por bairro não marcam favelas, mas os setores sim. Contagens de pessoas podem ser somadas de setor para bairro, ao contrário de medianas. Cada setor fica num só bairro, então as favelas que cruzam a divisa de bairros (10 em POA) são divididas corretamente.
- **Conferência:** a soma de todos os setores bate com a população publicada nos 94 bairros. Os 323 setores de favela de POA são os da lista oficial do IBGE.
- **Situação:** decidida em 2026-10-18 (`decisoes.md`) e aplicada na etapa 27 (2026-10-19), como a variável `FCU_V0001`. Os bairros sem setor de favela ficam com 0, que é zero de verdade, e não valor ausente.

### Valores do Censo

- **Valores marcados:** `X` (sigilo) e `.` (bairro sem moradores) viram `NULL`, nunca zero. Em Porto Alegre não aparece nenhum, e os 330.128 valores gravados são números.
- **Decimais:** a vírgula decimal vira ponto. A renda às vezes já vem com ponto (em POA, as medianas de Medianeira e Vila Jardim), e nenhum arquivo usa separador de milhar, então a troca serve para os dois formatos.
- **Precisão:** o valor vai como texto até o Postgres, que o grava como `numeric`. Assim nenhum decimal passa por `float`, e 3000.5 fica 3000.5.
- **Formato desconhecido:** qualquer valor que não seja número, `X` ou `.` faz a carga parar, em vez de virar `NULL` calado.
- **Códigos e temas:** os códigos das variáveis são gravados em maiúsculas (o tema básico usa `v0001`). O tema é o nome do arquivo, sem acento (`entorno_domicílios` vira `entorno_domicilios`).
- **Situação:** aplicada na etapa 27, em 2026-10-19.

## Território

### Região do OP de cada bairro

- **Regra:** cada bairro pertence à região do OP onde está a **maior parte da sua área**, calculada pela interseção dos shapefiles de bairros e de regiões.
- **Motivo:** o modelo liga cada bairro a uma única região (`regiao_op` ← `bairro`). Os dois mapas foram desenhados em épocas diferentes: as regiões do OP são anteriores à Lei dos Bairros de 2016. Por isso as bordas não coincidem perfeitamente:
  - 25 dos 94 bairros tocam uma segunda região, quase sempre com menos de 0,1% da área, o que é só diferença de traçado;
  - o único caso relevante é o Sarandi: 97,8% na Norte e 2,2% na Noroeste. Ele fica na Norte.
- **Efeito:** a menor fatia na região atribuída é de 97,8%. Na prática, nenhum bairro tem população relevante fora da sua região.
- **Situação:** aplicada e confirmada pelo Pedro em 2026-10-18.

### Sistema de coordenadas dos mapas

- **Regra:** na carga, os bairros e as regiões do OP são unidos por código (`dissolve`), convertidos de `EPSG:10665` para `EPSG:31982` e gravados como `MultiPolygon`, mesmo quando o resultado tem uma parte só.
- **Motivo:** o PostGIS não conhece o `EPSG:10665` (`decisoes.md`, 2026-10-19). Depois de unir as partes, 92 bairros e 14 regiões ficam como `Polygon`. A coluna é `MultiPolygon`, e o PostGIS 3.6 até converte um `Polygon` sozinho ao gravar, mas a carga converte de forma explícita para não depender disso.
- **Efeito:** a área de cada bairro muda no máximo 0,079%. Nenhuma geometria fica inválida.
- **Situação:** decidida em 2026-10-19 e aplicada na etapa 23 (`etl/territorio.py`), no mesmo dia. A área total gravada é de 471,91 km².

### Normalização de nomes de bairro

- **Regra:** `etl/normalizacao.py::normalizar_nome` gera uma chave de comparação, aplicando, nesta ordem:
  1. remove os acentos;
  2. passa tudo para maiúsculas;
  3. remove o apóstrofo sem separar a palavra;
  4. troca o resto da pontuação por espaço;
  5. reduz os espaços repetidos;
  6. escreve por extenso as abreviações conhecidas.
- **Abreviações:** só entram as que aparecem de fato nas fontes. Hoje é uma só: `CEL` → `CORONEL`.
- **Motivo:** cada fonte escreve o nome do bairro de um jeito. Fora maiúsculas e acentos, os casos encontrados foram:
  - **shapefile × ObservaPOA:** `CEL. APARICIO BORGES` × `Coronel Aparício Borges`, e `MONTSERRAT` × `Mont'Serrat`;
  - **shapefile × Censo 2022:** `CEL. APARICIO BORGES` × `Coronel Aparício Borges`, `MONTSERRAT` × `MontSerrat`, `MENINO DEUS` × `Menino-Deus` e `VILA  ASSUNÇÃO` (espaço duplo) × `Vila Assunção`.

  Com a normalização, os 94 nomes casam nas duas comparações.
- **Por que o nome, e não o código:** o código do IBGE (`CD_BAIRRO`) e o do shapefile oficial (`CODIGO`) numeram os bairros de jeitos diferentes, então o nome é a única chave comum.
- **Uso:** a chave serve só para casar as fontes. O nome exibido continua sendo o oficial, do shapefile (ver abaixo).
- **Código do IBGE de cada bairro:** a carga do território casa os 94 nomes oficiais com os 94 bairros de POA do tema básico do Censo, e falha se sobrar algum dos dois lados.

### Nome exibido dos bairros

- **Regra:** o nome gravado é o `NOME` do shapefile oficial, em maiúsculas e com acento, como vem. A carga só tira os espaços repetidos e os das pontas.
- **Motivo:** o único caso é `VILA  ASSUNÇÃO`, com espaço duplo, que atrapalharia filtros e buscas pelo nome. O resto do nome oficial fica como está, inclusive `CEL. APARICIO BORGES`, que vem abreviado e sem acento.
- **Situação:** aplicada na etapa 23, em 2026-10-19.

## CNES

### Estabelecimentos de saúde

- **Quais:** só os citados pelos nascimentos, inclusive os de fora de POA. Saem da base completa do CNES de 2026-09, que tem 157 dos 160 citados.
- **Nome:** o nome fantasia (`NO_FANTASIA`), que é o nome pelo qual o estabelecimento é conhecido e vem preenchido em todos.
- **Em POA:** quando o CEP do endereço começa com 90 ou 91. São 26, os mesmos do município gestor 431490.
- **Bairro:** o escrito no CNES, quando o nome normalizado casa com um bairro oficial. Se não casar, é o bairro onde caem as coordenadas, sem a coordenada padrão `-30.033, -51.23` (`decisoes.md`, 2026-10-20). Dos 26, 25 ficam com bairro.
- **Erros conhecidos:** o Hospital Restinga e Extremo Sul (24 nascimentos) fica na Lomba do Pinheiro, como diz o texto, embora o endereço seja na Restinga. A Divina Providência e o Instituto de Cardiologia ficam com o bairro do texto (Cascata e Azenha), e as coordenadas dão bairros vizinhos.
- **Situação:** aplicada na etapa 37, em 2026-10-20.
