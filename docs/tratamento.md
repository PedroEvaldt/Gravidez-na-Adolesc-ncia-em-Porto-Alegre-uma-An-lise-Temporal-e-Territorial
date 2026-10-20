# Tratamento dos dados

Registro de cada decisão de limpeza ou transformação, com o motivo. Este arquivo vira a seção de tratamento de dados do artigo. As decisões citadas estão em `decisoes.md`, e o que se sabe de cada arquivo, em `dados.md`.

As linhas **Situação** registram quando cada regra foi decidida e aplicada. No artigo, elas saem.

## Visão geral

O banco é montado do zero por um comando só (`uv run python -m etl.reconstruir`), sempre a partir dos arquivos brutos, que nunca são editados. A carga segue esta ordem:

1. **território:** regiões do OP e bairros oficiais, com os mapas;
2. **estabelecimentos de saúde** citados pelos nascimentos (CNES);
3. **nascimentos** (SINASC);
4. **Censo 2022** por bairro.

Os valores que dependem de outros (faixa etária, faixa de consultas, atraso escolar) não são gravados: são calculados nas views, junto com os indicadores. Rodar a reconstrução duas vezes dá exatamente o mesmo banco.

## SINASC

### Seleção dos registros

- **Regra:** entram todos os nascidos vivos de mães residentes em Porto Alegre (`CODMUNRES = '431490'`) de 2017 a 2024, de qualquer idade. São 122.621 nascimentos, de 12.850 (2024) a 18.490 (2017) por ano.
- **Fonte:** os arquivos `DNRS2017` a `DNRS2024` do DATASUS, por residência da mãe, com o RS inteiro. Em 2026-10-17, 2024 já estava entre os dados consolidados.
- **Motivo:** a faixa etária é filtro das análises, e não corte da carga (`decisoes.md`). O total de nascimentos é o denominador do indicador principal.
- **O código é texto:** `CODMUNRES` e os outros códigos são comparados como texto (`'431490'`), como vêm do arquivo.

### Variáveis carregadas

- **Carregadas (11 de 61):** data de nascimento, `CONTADOR`, idade, escolaridade e série da mãe, raça/cor da mãe, número de consultas de pré-natal, semanas de gestação, peso, tipo de parto e código do estabelecimento.
- **Fora, por repetir outra variável:**
  - `CONSULTAS` é a faixa de `CONSPRENAT` em todos os registros (`decisoes.md`, 2026-10-19);
  - `ESCMAEAGR1` é calculada a partir de `ESCMAE2010` e `SERIESCMAE`, sem exceção;
  - a idade calculada por `DTNASCMAE` é igual a `IDADEMAE` em 99,98% dos registros, e a data de nascimento da mãe identifica mais do que o projeto precisa.
- **Fora, por não entrar em nenhum indicador:** dados do recém-nascido (sexo, Apgar, anomalias), administrativos (lote, versão, datas de cadastro) e da mãe (estado civil, ocupação, naturalidade, filhos anteriores).
- **`CODMUNRES`:** fica de fora porque é sempre 431490, o próprio recorte.

### Data e identificação

- **Data:** `DTNASC` vem como `DDMMAAAA` e é convertida para data. Uma data inválida faz a carga parar. O ano de cada nascimento é sempre o do arquivo.
- **Ano:** é calculado pelo próprio banco a partir da data, e não pode ser gravado à mão.
- **Identificação:** o par (ano, `CONTADOR`) é único e serve de chave natural. Recarregar um ano atualiza os nascimentos que já existem, em vez de duplicá-los.

### Códigos de ignorado viram ausente

- **Regra:** cada valor abaixo vira `NULL` na carga:

  | Variável | Vira `NULL` | Nascimentos afetados |
  |---|---|---|
  | `ESCMAE2010` | 9 e vazio | 42 |
  | `RACACORMAE` | 9 e vazio | 21 |
  | `PARTO` | 9 e vazio | 1 |
  | `IDADEMAE` | 00, acima de 65 e vazio | 1 |
  | `CONSPRENAT` | 99 (o vazio vira 0, ver abaixo) | 130 |
  | `SEMAGESTAC` | 99 e vazio | 17 |
  | `PESO` | 0000, 9000 ou mais, e vazio | 3 |
  | `SERIESCMAE` | vazio | 42.821 |

- **Motivo:** a decisão fechada manda tratar o código de ignorado como ausente, conferindo com o dicionário. Os códigos vêm de duas fontes:
  - do dicionário oficial, para as variáveis categóricas;
  - dos `.cnv` do TabNet, para as numéricas, que o dicionário só descreve como "números".

  O `RACACORMAE` não tem código de ignorado no dicionário, mas o TabNet conta o 9 como "em branco". O 9 não aparece nos dados de POA e fica na regra por segurança.
- **`CONSPRENAT` vazio vira 0:** os 252 registros com ele vazio têm `CONSULTAS = 1` (nenhuma consulta) (`decisoes.md`, 2026-10-19).
- **`SERIESCMAE` vazia:** nos níveis sem série (sem escolaridade e superior), ela quer dizer "não se aplica", e não falta de dado. Por isso a maioria dos 42.821 vazios não é perda de informação. A diferença importa para o atraso escolar (ver abaixo).
- **Proteção:** o banco tem um limite para cada coluna (por exemplo, idade de 1 a 65 e peso de 1 a 8.999 g). Se a carga esquecer de trocar um código de ignorado, o banco recusa o registro em vez de gravar o código como número. Um valor que não é número faz a carga parar.
- **Situação:** definida na etapa 14 (2026-10-18), a partir do dicionário, e aplicada na etapa 26 (2026-10-19). Os números de ausentes são os mesmos do `dados.md`.

### Código de estabelecimento inexistente vira ausente

- **Regra:** o `CODESTAB` que não está na tabela de estabelecimentos vira `NULL`.
- **Motivo:** 3 códigos citados (`0000296`, `2227886` e `8007209`, em 98 nascimentos) não existem em nenhuma base do CNES consultada (`decisoes.md`, 2026-10-20). Os 98 nascimentos foram em hospital, então o mais provável é erro de digitação.
- **Efeito:** 918 nascimentos ficam sem estabelecimento: 820 com o campo vazio e 98 com código inexistente.
- **Proteção:** a carga para com erro se a tabela de estabelecimentos estiver vazia, para não anular todos os códigos quando o CNES não foi carregado antes.
- **Situação:** aplicada na etapa 37, em 2026-10-20.

### Pesos implausíveis mantidos

- **Regra:** o peso é gravado como vem, depois de trocar os códigos de ignorado por `NULL`. Os 7 valores implausíveis (o de 100 g sem idade gestacional e 6 abaixo de 500 g com 30 semanas ou mais) ficam.
- **Motivo:** o peso não entra em nenhum indicador do projeto, e anular os 7 exigiria uma regra criada só para eles (`decisoes.md`, 2026-10-19).

### Nascimentos sem bairro

- **Regra:** o nascimento sem bairro válido aponta para o registro "Não informado" (`id_bairro = 0`). Ele entra nos totais da cidade e fica fora das análises por bairro e por região.
- **Hoje:** os arquivos públicos do SINASC não têm o bairro de residência, então os 122.621 nascimentos estão no "Não informado". O bairro depende do pedido feito à SMS (`decisoes.md`, "Fonte do bairro de residência").
- **Situação:** em aberto até a resposta da SMS (Fase 8 do roteiro).

## Censo 2022

### Valores do Censo

- **Valores marcados:** `X` (sigilo) e `.` (bairro sem moradores) viram `NULL`, nunca zero. Em Porto Alegre não aparece nenhum, e os 330.128 valores gravados são números.
- **Decimais:** a vírgula decimal vira ponto. A renda às vezes já vem com ponto (em POA, as medianas de Medianeira e Vila Jardim), e nenhum arquivo usa separador de milhar, então a troca serve para os dois formatos.
- **Precisão:** o valor vai como texto até o Postgres, que o grava como `numeric`. Assim nenhum decimal passa por `float`, e 3000.5 fica 3000.5.
- **Formato desconhecido:** qualquer valor que não seja número, `X` ou `.` faz a carga parar, em vez de virar `NULL` calado.
- **Medianas:** a renda mediana é a publicada pelo IBGE para cada bairro. Ela nunca é calculada a partir dos setores, nem somada ou tirada a média entre bairros.
- **Códigos e temas:** os 17 temas por bairro entram inteiros, com 3.511 variáveis, todas descritas pelos dicionários do IBGE. Os códigos são gravados em maiúsculas (o tema básico usa `v0001`), e o tema é o nome do arquivo, sem acento (`entorno_domicílios` vira `entorno_domicilios`).
- **Situação:** aplicada na etapa 27, em 2026-10-19.

### População em favelas por bairro

- **Regra:** para cada bairro, soma-se a população (`v0001`) dos setores censitários do tema básico com `CD_FCU` diferente de `.`, agrupando pelo `CD_BAIRRO` do setor. O resultado é a variável `FCU_V0001`. Os bairros sem setor de favela ficam com 0, que é zero de verdade, e não valor ausente.
- **Motivo:** os agregados por bairro não marcam favelas, mas os setores sim. Contagens de pessoas podem ser somadas de setor para bairro, ao contrário de medianas. Cada setor fica num só bairro, então as favelas que cruzam a divisa de bairros (10 em POA) são divididas corretamente.
- **Efeito:** 175.519 pessoas em favelas (13,17% da cidade), em 38 bairros. O maior percentual é o da Serraria (70,3%).
- **Conferência:** a soma de todos os setores de cada bairro bate com a população publicada nos 94 bairros. Os 323 setores de favela de POA são os da lista oficial do IBGE.
- **Situação:** decidida em 2026-10-18 (`decisoes.md`) e aplicada na etapa 27 (2026-10-19).

## Território

### Região do OP de cada bairro

- **Regra:** cada bairro pertence à região do OP onde está a **maior parte da sua área**, calculada pela interseção dos shapefiles de bairros e de regiões.
- **Motivo:** o modelo liga cada bairro a uma única região. Os dois mapas foram desenhados em épocas diferentes, porque as regiões do OP são anteriores à Lei dos Bairros de 2016. Por isso as bordas não coincidem perfeitamente:
  - 25 dos 94 bairros tocam uma segunda região, quase sempre com menos de 0,1% da área, o que é só diferença de traçado;
  - o único caso relevante é o Sarandi: 97,8% na Norte e 2,2% na Noroeste. Ele fica na Norte.
- **Efeito:** a menor fatia na região atribuída é de 97,8%. Na prática, nenhum bairro tem população relevante fora da sua região.
- **Situação:** aplicada e confirmada pelo Pedro em 2026-10-18.

### Sistema de coordenadas dos mapas

- **Regra:** na carga, os bairros e as regiões do OP são unidos por código (`dissolve`), convertidos de `EPSG:10665` para `EPSG:31982` e gravados como `MultiPolygon`, mesmo quando o resultado tem uma parte só.
- **Motivo:** o PostGIS não conhece o `EPSG:10665` (`decisoes.md`, 2026-10-19). Depois de unir as partes, 92 bairros e 14 regiões ficam como `Polygon`. A coluna é `MultiPolygon`, e o PostGIS 3.6 até converte um `Polygon` sozinho ao gravar, mas a carga converte de forma explícita para não depender disso.
- **Efeito:** a área de cada bairro muda no máximo 0,079%. Nenhuma geometria fica inválida, e a área total gravada é de 471,91 km².
- **Situação:** decidida em 2026-10-19 e aplicada na etapa 23, no mesmo dia.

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
- **Código do IBGE de cada bairro:** a carga do território casa os 94 nomes oficiais com os 94 bairros de POA do tema básico do Censo, e falha se sobrar algum dos dois lados.
- **Uso:** a chave serve só para casar as fontes. O nome exibido continua sendo o oficial (ver abaixo).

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
- **Motivo:** nenhuma das duas fontes é confiável sozinha. As coordenadas do Hospital Moinhos de Vento caem no Centro Histórico, e o texto às vezes usa nomes antigos ("CENTRO", "SANTA TERESA").
- **Erros conhecidos:** o Hospital Restinga e Extremo Sul (24 nascimentos) fica na Lomba do Pinheiro, como diz o texto, embora o endereço seja na Restinga. A Divina Providência e o Instituto de Cardiologia ficam com o bairro do texto (Cascata e Azenha), e as coordenadas dão bairros vizinhos. O bairro do estabelecimento não entra em nenhum indicador: ele diz onde a criança nasceu, e não onde a mãe mora.
- **Situação:** aplicada na etapa 37, em 2026-10-20.

## Valores derivados e indicadores

Todos são calculados nas views (`sql/views/`), nunca gravados nas tabelas (`decisoes.md`, 2026-10-18).

### Faixas

- **Faixa etária da mãe:** 10–14, 15–19, 20–34 e 35+ (decisão do grupo). Cada idade cai em uma faixa só; abaixo de 10 anos, em nenhuma, e não há mães com menos de 12 em POA.
- **Faixa de consultas de pré-natal:** nenhuma, de 1 a 3, de 4 a 6 e sete ou mais. Ela reproduz o `CONSULTAS` do SINASC, com os mesmos códigos.

### Atraso escolar das mães adolescentes

- **Regra:** calculada em dois passos:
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
- **Efeito:** no período, 64,4% das mães de 10–19 estão em atraso (19,9% nas de 10–14 e 66,0% nas de 15–19). Por ano, o atraso cai de 67,39% em 2017 para 51,11% em 2024.
- **Situação:** decidida em 2026-10-19 e escrita na view `vw_nascimento` no mesmo dia.

### Escolhas de cálculo dos indicadores

- **Proporção de nascidos vivos de mães de 10–19 anos:** o denominador é o total de nascidos vivos, inclusive os de mãe com idade ignorada, como faz a SMS.
- **Taxa de fecundidade de 15–19 anos:** média anual dos nascimentos de 2021–2023 sobre as mulheres de 15–19 anos do Censo 2022 (`decisoes.md`, 2026-10-19). A média mantém a taxa anual e comparável, e os três anos diminuem a oscilação dos números pequenos por bairro.
- **Atraso escolar:** o denominador são as mães com o atraso conhecido. As sem informação ficam fora, mas a contagem delas vai na view.
- **Indicadores sociais do bairro:** alfabetização de 15+ (alfabetizadas ÷ pessoas, somadas nas 13 faixas de idade), população em favelas ÷ população, e moradores em face sem cada item do entorno ÷ moradores pesquisados.
- **Contagens junto das proporções:** toda view leva as contagens. Uma proporção não pode ser somada nem tirada a média entre anos ou territórios: quem agrega recalcula a partir das contagens.
- **Arredondamento:** proporções com 2 casas, como nos boletins da SMS. Por isso a soma das faixas 10–14 e 15–19 pode diferir da de 10–19 em 0,01.

## Conferências

Feitas contra referências externas e contra os próprios arquivos brutos. As que dependem do banco carregado estão em `tests/test_qualidade.py` e rodam a cada `uv run pytest`.

| O que | Resultado |
|---|---|
| Nascimentos por ano | iguais aos dos arquivos do DATASUS nos 8 anos |
| Total de 2021 | 14.153, contra 14.149 da SMS (4 a mais, 0,03%) |
| Total e proporção de 2023 | 13.663 nascimentos e 6,41% de mães de 10–19, iguais ao boletim da SMS de set/2025 |
| População do Censo por bairro | igual à do ObservaPOA nos 94 bairros, com total de 1.332.845 |
| Setores censitários × bairros | a soma dos setores dá a população publicada em cada um dos 94 bairros |
| Integridade | nenhuma chave estrangeira órfã, e as 9 estão validadas |
| Censo completo | cada um dos 94 bairros tem um valor para cada uma das 3.512 variáveis |
| Indicadores sociais | os extremos por bairro e os percentuais da cidade (98,26% de alfabetização, 10,93% sem pavimentação, 13,17% em favelas) iguais aos da exploração |
| Reconstrução | duas reconstruções seguidas deram o mesmo conteúdo em todas as tabelas |
