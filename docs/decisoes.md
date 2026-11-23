# Decisões

Registro das decisões do grupo. Uma decisão só entra como **decidida** depois de confirmada. Propostas e problemas ainda sem resposta ficam em **Em aberto**. As decisões de limpeza e transformação dos dados ficam em `tratamento.md`.

## Em aberto

### Fonte do bairro de residência

- **Aberta em:** 2026-10-17
- **Problema:** os arquivos públicos do SINASC (`DNRS2017` a `DNRS2024`) não têm `CODBAIRES` nem nenhum campo de endereço, e o único dado territorial é `CODMUNRES` (ver `dados.md`). Sem bairro no nascimento, não dá para fazer as análises por bairro nem por região do OP.
- **Decisões afetadas:**
  - "Território" (o bairro como nível de integração);
  - "Nascimentos sem bairro válido";
  - os dois recortes de análise;
  - o índice `nascimento(id_bairro, ano)`.
- **Opções levantadas:**
  - **A. Pedir à SMS os microdados com bairro, pelo GAT05.** O GAT05 é o grupo de Indicadores do PET-Saúde Digital (MS/MEC), atividade de extensão feita junto com este trabalho. Mantém o modelo como está, mas depende do prazo de resposta.
  - **B. Usar dado já agregado por bairro**, de um TabNet municipal ou do ObservaPOA, caso exista. Ainda não foi confirmado que algum dos dois publique nascidos vivos por bairro. Muda o modelo: o bairro deixa de ser atributo de cada nascimento.
  - As duas opções não se excluem: B pode ser o plano de contingência de A.
- **O que se apurou em 2026-10-17:**
  - **Opção A:** num recurso de LAI de 2025 (Decisão CMRI 01/2025, sobre o SIM), a SMS informou que só libera banco de dados para análise mediante projeto de pesquisa tramitado no Comitê de Ética em Pesquisa (CEP) da Prefeitura, por se tratar de dados sensíveis. O pedido de tabulação foi negado com base no art. 13, III, do Decreto 7.724/2012, que dispensa o órgão de atender pedidos que exijam "trabalhos adicionais de consolidação". Se valer o mesmo para o SINASC, o microdado com bairro depende do CEP.
  - **Opção B:**
    - a SMS publica um painel de Nascidos Vivos em Power BI (`indicadores.procempa.com.br/nascidosvivos`). Ainda não se sabe se ele tem recorte por bairro, idade da mãe e ano, nem se permite exportar os dados;
    - a planilha VITAIS da SMS tinha uma variável de bairro (manual de 2015), mas não aparece mais na página de Eventos Vitais;
    - o boletim de nascidos vivos de set/2025 só traz recorte por distrito sanitário.
- **Pedido à SMS:** enviado pelo GAT05. O Pedro informou o envio em 2026-10-17.
- **2026-11-23:** o Pedro informou que os dados da SMS não virão. A opção A está descartada.
- **O que se apurou em 2026-11-23:**
  - **Boletim de set/2025:** o texto foi lido. O único recorte territorial é a Tabela 4, de consultas de pré-natal por distrito sanitário, só em 2023 e sem a idade da mãe. Não serve para a opção B.
  - **Porto Alegre em Análise** (`portoalegreemanalise.procempa.com.br`): tem páginas por bairro com o indicador "mães com 19 anos ou menos", mas o site respondeu HTTP 503 e não foi lido. A busca indica dados de 2012, com a divisão antiga de bairros. **Não verificado.**
  - **Painel de Nascidos Vivos da SMS** (Power BI): continua sem verificação, porque só abre num navegador.
  - **SINASC do RS:** os `DNRS{ano}` que já temos trazem os 497 municípios do RS. No triênio 2021–2023 são 366.362 nascimentos, com 8,92% de mães de 10–19. Entre os 166 municípios com 300 ou mais nascimentos no triênio, a proporção vai de 4,1% a 23,5% (mediana de 10,0%), e Porto Alegre tem 7,09%.
- **Opções levantadas em 2026-11-23** (nenhuma decidida):
  - **C. Município como território:** os municípios do RS, agrupados numa região (por exemplo, as Regiões de Saúde), com o Censo 2022 por município. Usa só dado que já temos ou que é público. Muda o recorte do SINASC, o território, os recortes de análise e o título. Ainda falta confirmar a fonte da renda mediana por município, que não pode ser somada dos setores.
  - **D. Porto Alegre sem território de residência:** fica a série da cidade, e o cruzamento por bairro dá lugar ao perfil das mães adolescentes contra as adultas (raça/cor, escolaridade, pré-natal, prematuridade, peso e hospital do parto). O modelo quase não muda, mas o trabalho perde a análise territorial.
  - **E. Pedir só a tabulação agregada**, por LAI (bairro × faixa etária × ano, sem microdado). Corre o risco de ser negada pelo mesmo art. 13, III, de 2025, e o prazo é de 20 a 30 dias.
  - **F. Porto Alegre no centro, RS como comparação** (levantada em 2026-11-23, porque com a C o trabalho deixaria de ser sobre Porto Alegre): junta a D (série e perfil das mães de POA) com uma C mais leve, em que os municípios do RS servem para comparar POA e para a correlação com os eixos sociais. O modelo muda como na C, mas o título e as perguntas continuam centrados em POA.
  - **Em qualquer opção** sem dado da SMS, a análise por bairro dos nascimentos de Porto Alegre deixa de existir, porque nenhuma fonte pública traz o bairro de residência.
- **Resolvido em 2026-11-23:** opção F, com os quatro detalhes fechados. Ver "Porto Alegre no centro, municípios do RS como comparação" em "Decididas em 2026-11-23". O histórico acima fica como registro do que foi tentado.

### Estabelecimentos inexistentes no CNES, no RS inteiro

- **Aberta em:** 2026-11-23 (etapa 43).
- **Problema:** a regra de 2026-10-20 (código que não existe no CNES vira `NULL`) foi decidida com 98 nascimentos de POA, como provável erro de digitação. No RS inteiro, 29 dos 740 códigos citados não estão na base de 2026-09, e eles somam 10.567 nascimentos (1,03%). Só o `2227886` tem 8.107, o que já não parece erro de digitação.
- **Situação:** a regra foi aplicada como está, porque o estabelecimento não entra em nenhum indicador da opção F.
- **Alternativa a avaliar:** procurar os 26 códigos novos nos arquivos mensais `STRS` dos anos em que aparecem.
- **Aguardando:** revisão do Pedro.

### Limites do período

- **Aberta em:** 2026-10-17
- **Situação:**
  - **fim em 2024:** confirmado. Em 2026-10-17, `DNRS2024` estava na pasta de dados consolidados do DATASUS, e só 2025 e 2026 estavam em `PRELIM`;
  - **início em 2017:** ainda depende da fonte do bairro. A justificativa era ser o primeiro ano com a codificação nova de bairros, o que só vale se a fonte do bairro usar essa codificação.
  - **2026-11-23:** com a opção F, o início não depende mais da fonte do bairro, e a Lei dos Bairros deixa de justificá-lo. O período continua 2017–2024; falta registrar a nova justificativa.

## Decididas

Estas decisões foram fechadas pelo grupo antes de 2026-10-17 e registradas aqui nessa data. Os motivos são os que constavam no registro original.

| Tema | Decisão | Motivo |
|---|---|---|
| Período | 2017–2024 (limites ainda em validação, ver acima) | Lei dos Bairros de 2016 no início; último ano consolidado do SINASC no fim |
| Recorte do SINASC | Todos os nascimentos de mães residentes em POA (`CODMUNRES = '431490'`), não só os de adolescentes; a faixa etária é filtro de consulta, não corte do ETL | — |
| Faixas etárias da mãe | 10–14, 15–19, 20–34, 35+ | — |
| Indicador principal | Proporção: nascidos vivos de mães de 10–19 ÷ total de nascidos vivos × 100, na série inteira | — |
| Indicador secundário | Taxa de fecundidade: nascidos vivos de mães de 15–19 ÷ mulheres de 15–19 × 1000, só no triênio 2021–2023 | O denominador vem do Censo 2022 |
| Recorte temporal | Série por região do OP (17 regiões) | — |
| Recorte territorial | Bairro (94 oficiais), triênio 2021–2023 somado | Números pequenos por bairro em cada ano |
| Território | `regiao_op` ← `bairro`; o bairro integra as fontes. Os setores saíram em 2026-10-18; o arquivo de setores só é lido na carga, para somar a população em favelas (ver abaixo) | Os setores podiam sair se os agregados do Censo por bairro batessem com os 94 bairros (etapa 11 do roteiro) |
| Sem bairro válido | Registro "Não informado": entra nos totais da cidade, fica fora das análises territoriais | — |
| Mãe | Não é entidade; os dados dela são atributos do nascimento | O SINASC não identifica a mãe |
| Medianas | Não são agregadas de setor para bairro; usa-se o valor publicado por bairro (pelo IBGE, desde 2026-10-18) | Mediana não se soma |
| Fontes | SINASC, Censo 2022, ObservaPOA, CNES. INEP fora. Desde 2026-10-18, os dados por bairro vêm do IBGE (inclusive favelas e entorno) e o ObservaPOA fornece os mapas (ver abaixo) | — |
| Escolaridade | Atraso escolar das mães adolescentes (SINASC) e escolaridade da população do bairro (Censo 2022), medida pela alfabetização de 15 anos ou mais desde 2026-10-18 (ver abaixo) | — |
| Visualização | Power BI consumindo views SQL; a lógica dos indicadores fica no Postgres, nunca em DAX | — |

## Decididas em 2026-10-18

### Sem a tabela `setor_censitario`

- **Decisão:** a tabela de setores censitários sai do modelo. O território fica `regiao_op` ← `bairro`, e o Censo 2022 é carregado direto por bairro.
- **Confirmada por:** Pedro, em 2026-10-18.
- **Motivo:** a decisão "Território" previa a saída caso os agregados do Censo por bairro batessem com os 94 bairros oficiais. Na etapa 11 eles bateram em três critérios (ver `dados.md`):
  - **nome:** os 94 casam depois de `normalizar_nome`;
  - **população:** igual à do ObservaPOA nos 94 bairros;
  - **desenho:** 99,6% de sobreposição mediana.
- **Alternativa descartada:** manter a tabela de setores sem uso imediato, o que daria trabalho de carga sem ganho para as análises.
- **Consequências:**
  - a etapa 12 do roteiro não é feita;
  - a tabela `bairro` precisa guardar o código do IBGE (`CD_BAIRRO`) além do código oficial (`CODIGO`), porque os dois são diferentes.

### Escolaridade do bairro pela alfabetização

- **Decisão:** a escolaridade da população do bairro é medida pela **taxa de alfabetização das pessoas de 15 anos ou mais** (Censo 2022, universo). A **renda do responsável** é o principal indicador social do bairro, e a alfabetização entra como complemento.
- **Confirmada por:** Pedro, em 2026-10-18.
- **Motivo:** o Censo 2022 só publica a alfabetização por bairro. O nível de instrução vem da amostra, por área de ponderação, que não coincide com os bairros. A alfabetização varia pouco entre os bairros (de 93,26% a 99,83%), e a renda varia muito mais (mediana de R$ 1.212 a R$ 15.000).
- **Alternativas descartadas:**
  - nível de instrução por área de ponderação redistribuído para os bairros: daria uma estimativa, e não uma medida direta do bairro, e exigiria baixar os microdados da amostra;
  - tirar a escolaridade do bairro do escopo, ficando só com o atraso escolar das mães.

### Dados por bairro do IBGE, mapas do ObservaPOA

- **Decisão:** os dados do Censo 2022 por bairro vêm do **IBGE**:
  - população;
  - mulheres de 15 a 19 anos;
  - alfabetização;
  - renda média e mediana do responsável.

  O **ObservaPOA** fornece os mapas: os bairros oficiais e as regiões do OP.
- **Confirmada por:** Pedro, em 2026-10-18.
- **Motivo:**
  - o IBGE publica por bairro tudo o que o projeto usa, inclusive a renda mediana, que não pode ser calculada a partir de outros recortes;
  - a população por bairro do ObservaPOA é o próprio número do IBGE, idêntico nos 94 bairros;
  - o ObservaPOA não publica renda por bairro do Censo 2022.
- **Busca no ObservaPOA** (feita em 2026-10-18, a pedido do Pedro):
  - **página de mapas** (`prefeitura.poa.br/smpg/observapoa/mapas`): o único arquivo por bairro com dados de pessoas é a população do Censo 2022. "Áreas de Vulnerabilidade" é só um mapa do Google My Maps, sem tabela;
  - **página do Censo 2022** (`/smpg/observapoa/censo-2022`): não tem arquivo para baixar;
  - **Porto Alegre em Análise** (`portoalegreemanalise.procempa.com.br`), o painel de indicadores do ObservaPOA: os indicadores de renda vêm dos Censos até 2010, do Atlas de 2013, da PNAD Contínua e do CadÚnico. Nenhum é renda por bairro do Censo 2022.
- **Alternativa descartada:** a renda por bairro do Censo 2010 (Porto Alegre em Análise), que é de antes da Lei dos Bairros de 2016 e de doze anos antes do denominador da taxa.
- **Consequências:**
  - a etapa 28 do roteiro deixa de carregar indicadores do ObservaPOA;
  - o CSV de população do ObservaPOA fica só como conferência na etapa 30.

### Eixo "Favelas e comunidades urbanas" por bairro

- **Decisão:** o eixo da proposta entra com dois indicadores por bairro, ambos do Censo 2022:
  - **população em favelas:** a soma da população dos setores censitários marcados como favela (`CD_FCU`), feita na carga (regra em `tratamento.md`);
  - **entorno dos domicílios:** o percentual de moradores em face de quadra sem pavimentação, sem bueiro, sem iluminação pública e sem calçada, publicado por bairro pelo IBGE.
- **Confirmada por:** Pedro, em 2026-10-18.
- **Motivo:**
  - a validação tinha concluído que não havia dado de favela por bairro. O tema básico por setor marca os setores de favela e o bairro de cada setor, e somar pessoas é válido, ao contrário de somar medianas;
  - a soma dos setores bate com a população publicada nos 94 bairros, e os setores de favela de POA são os mesmos da lista oficial do IBGE (ver `dados.md`);
  - o entorno era citado na proposta ("características do entorno") e sai pronto por bairro.
- **Alternativas descartadas:**
  - só o entorno, sem a população em favelas;
  - tirar o eixo do escopo.
- **Consequências:**
  - a tabela de setores continua fora do modelo. O arquivo de setores é lido só na carga, e o resultado entra por bairro;
  - a etapa 27 do roteiro carrega também o entorno e a população em favelas.

### Sem a razão de rendimento entre homens e mulheres

- **Decisão:** o indicador "razão de rendimento entre homens e mulheres", do eixo de renda da proposta, sai do escopo.
- **Confirmada por:** Pedro, em 2026-10-18.
- **Motivo:** o Censo 2022 não publica rendimento por sexo por bairro. O tema de renda só traz o rendimento do responsável pelo domicílio (`V06001` a `V06006`). A renda média e a mediana já mostram a desigualdade entre os bairros, que é o foco do trabalho.
- **Alternativa descartada:** trocar pela razão entre a renda média e a mediana do bairro, que mede a desigualdade dentro dele (de 1,17 a 2,43 em POA), mas é um indicador pouco usual.

### Censo no formato longo

- **Decisão:** os dados do Censo por bairro ficam numa tabela com uma linha por bairro e variável (`censo_bairro`: bairro, código da variável, valor), descrita por uma tabela de variáveis (`variavel_censo`: código, tema, descrição).
- **Confirmada por:** Pedro, em 2026-10-18.
- **Motivo:**
  - aceita qualquer variável nova sem mudar a estrutura, e o dicionário do IBGE vira dado do banco;
  - os 3.511 códigos de variável dos 17 temas por bairro não se repetem entre temas (conferido em 2026-10-18), então a chave bairro + código é única.

  As views transformam as linhas em colunas para o Power BI.
- **Alternativa descartada:** uma coluna por indicador, mais simples de consultar, mas que muda a tabela a cada indicador novo.

### Valores derivados calculados nas views

- **Decisão:** a faixa etária da mãe e o atraso escolar são calculados nas views, e não gravados na tabela `nascimento`. A tabela guarda só o dado do SINASC, já com os códigos de ignorado trocados por `NULL`.
- **Confirmada por:** Pedro, em 2026-10-18.
- **Motivo:**
  - gravar um valor que depende de outras colunas repete informação e fere a 3ª forma normal;
  - a regra "a lógica dos indicadores fica no Postgres" já valia para o Power BI.
- **Alternativa descartada:** calcular na carga, em Python, como o roteiro previa na etapa 25.
- **Consequências:**
  - a etapa 25 continua definindo a regra do atraso escolar, mas a escreve em SQL;
  - os testes dessas regras passam a ser testes de view, comparados com casos calculados à mão.

## Decididas em 2026-10-19

### Geometrias em SIRGAS 2000 / UTM 22S (`EPSG:31982`)

- **Decisão:** os mapas do ObservaPOA, que vêm no TM-POA (`EPSG:10665`), são convertidos na carga para `EPSG:31982`. As colunas de geometria são `geometry(MultiPolygon, 31982)`.
- **Confirmada por:** Pedro, em 2026-10-19.
- **Motivo:**
  - o PostGIS do projeto não conhece o `EPSG:10665`, e `ST_Transform` falha com ele (`dados.md`);
  - o `EPSG:31982` já está na `spatial_ref_sys`, mede em metros e é a zona UTM de Porto Alegre;
  - a conversão é feita pelo geopandas, que conhece o `EPSG:10665`.
- **Conferência (2026-10-19):**
  - a área total passa de 472,28 para 471,91 km². A diferença é de no máximo 0,079% por bairro, que é a deformação de escala da UTM;
  - nenhuma geometria fica inválida;
  - converter de volta para `EPSG:10665` devolve as coordenadas originais (desvio menor que 1 nanômetro).
- **Alternativas descartadas:**
  - registrar o `EPSG:10665` na `spatial_ref_sys`: os mapas ficariam como vieram, mas a definição do sistema teria que ser mantida à mão no banco;
  - converter para `EPSG:4674` (latitude e longitude): medir área exigiria converter de novo a cada consulta.
- **Consequências:**
  - áreas calculadas no banco diferem em até 0,08% das do ObservaPOA;
  - se o Power BI precisar de latitude e longitude, as views convertem com `ST_Transform(geom, 4326)`.

### Só o número de consultas de pré-natal

- **Decisão:** a tabela `nascimento` guarda só o número de consultas (`CONSPRENAT`). A faixa (`CONSULTAS`) não é carregada, e é calculada nas views pela tabela `faixa_consultas`, do mesmo jeito que a faixa etária. O `CONSPRENAT` vazio vira 0.
- **Confirmada por:** Pedro, em 2026-10-19.
- **Motivo:**
  - `CONSULTAS` é a faixa de `CONSPRENAT` em todos os 122.621 nascimentos (conferido em 2026-10-19). Ela bate nos 122.239 com número, os 252 com `CONSPRENAT` vazio têm `CONSULTAS = 1` (nenhuma) e os 130 com `CONSPRENAT = 99` têm `CONSULTAS = 9` (ignorado);
  - guardar as duas seria uma dependência transitiva (número → faixa), que fere a 3ª forma normal;
  - com o vazio virando 0, a faixa não traz nenhuma informação a mais.
- **Alternativa descartada:** manter as duas colunas, como previa a lista da etapa 16, e justificar a redundância como fidelidade à fonte.
- **Consequências:**
  - sai a FK `cod_faixa_consultas` de `nascimento`, e `faixa_consultas` ganha o mínimo e o máximo de cada faixa;
  - o tratamento do `CONSPRENAT` vazio, que estava em aberto para a etapa 25, fica resolvido;
  - o indicador de pré-natal insuficiente (menos de 7 consultas) usa o número.

### Valores fixos gravados pelo `sql/ddl`

- **Decisão:** os valores que não vêm de nenhum arquivo são gravados com `INSERT` nos próprios arquivos de `sql/ddl/`, e o banco já sobe com eles:
  - o bairro "Não informado" (`id_bairro = 0`), em `01_territorio.sql`;
  - os domínios (escolaridade, raça/cor e tipo de parto) e as faixas (etária e de consultas), em `02_dominios.sql`.
- **Confirmada por:** Pedro, em 2026-10-19.
- **Motivo:**
  - são constantes do dicionário do SINASC e de decisões do grupo, e não dados de uma fonte;
  - com eles no esquema, a FK `nascimento.id_bairro`, que tem 0 como padrão, funciona desde o primeiro `INSERT`;
  - os testes do esquema conferem os valores junto com as tabelas.
- **Alternativa descartada:** gravá-los pelo ETL, com as listas num módulo Python (a etapa 24 original, "Carregar os domínios").
- **Consequências:**
  - a etapa 24 vira só uma conferência;
  - mudar um domínio ou uma faixa é mudar o arquivo `.sql` e recriar o banco, como qualquer outra mudança de esquema.

### Atraso escolar pela distorção idade-série do INEP

- **Decisão:** a mãe de 10 a 19 anos está em atraso escolar quando as séries que ela concluiu ficam **2 anos ou mais** abaixo do esperado para a idade. A regra está em `tratamento.md` e é calculada na view `vw_nascimento`.
- **Confirmada por:** Pedro, em 2026-10-19.
- **Motivo:**
  - é o critério da taxa de distorção idade-série do INEP, que pode ser citado no artigo;
  - a folga de 2 anos absorve a diferença entre a idade no parto e a idade no ano letivo;
  - classifica também as mães de 10 a 14 anos.
- **Alternativas descartadas:**
  - atraso de 1 ano ou mais: contaria como atrasada quem só fez aniversário antes do fim do ano letivo (85% das mães de 10–19, contra 64% na regra escolhida);
  - marcos por idade (15–17 sem fundamental completo, 18–19 sem médio completo): mais simples, mas não diz nada das mães de 10–14.
- **Consequência:** o atraso só existe para mães de 10 a 19 anos. Para as outras, ele fica `NULL`.

### Pesos implausíveis mantidos

- **Decisão:** os 7 pesos implausíveis (`dados.md`) são gravados como vieram.
- **Confirmada por:** Pedro, em 2026-10-19.
- **Motivo:** o peso não entra em nenhum indicador do projeto, e anular esses valores exigiria uma regra criada só para 7 registros.
- **Alternativa descartada:** anular na carga os pesos abaixo de 500 g com 30 semanas ou mais, ou sem idade gestacional.

### Taxa do triênio pela média anual dos nascimentos

- **Decisão:** a taxa de fecundidade de 15–19 anos no triênio 2021–2023 é a **média anual** dos nascidos vivos de mães de 15–19 anos nos três anos ÷ mulheres de 15–19 anos do Censo 2022 × 1000. A mesma regra vale para a cidade e para os bairros.
- **Confirmada por:** Pedro, em 2026-10-19.
- **Motivo:**
  - continua sendo uma taxa anual, comparável com outras cidades e com o Brasil;
  - somar três anos reduz a oscilação dos números pequenos por bairro, que é o motivo do triênio;
  - o Censo de 2022 fica no meio do triênio.
- **Alternativas descartadas:**
  - só 2022: numerador e denominador do mesmo ano, mas com números pequenos e instáveis por bairro (24,50 por mil na cidade);
  - soma do triênio sem dividir por 3: não é uma taxa anual e não se compara com nenhuma referência (76,76 por mil).
- **Resultado na cidade:** 25,59 nascidos vivos por mil mulheres de 15–19 anos (média de 949,33 nascimentos por ano sobre 37.105 mulheres).

### Bairro do estabelecimento pelo texto do CNES, com as coordenadas de reserva

> **Substituída em 2026-11-23** por "Estabelecimento ligado ao município, sem bairro" (opção F).

- **Decisão:** o estabelecimento de saúde fica em POA quando o CEP do endereço começa com 90 ou 91. O bairro dele é o bairro escrito no CNES (`NO_BAIRRO`), quando o nome normalizado casa com um bairro oficial. Se não casar, é o bairro onde caem as coordenadas, a não ser que elas sejam a coordenada padrão `-30.033, -51.23`. Os de fora de POA ficam sem bairro.
- **Confirmada por:** Pedro, em 2026-10-20.
- **Motivo:**
  - nenhuma das duas fontes é confiável sozinha. Nos 26 estabelecimentos de POA citados pelos nascimentos, o texto e as coordenadas divergem em 9 (`dados.md`);
  - as coordenadas do Hospital Moinhos de Vento (17.727 nascimentos) caem no Centro Histórico, e 26 estabelecimentos de POA têm a mesma coordenada padrão, um ponto no centro;
  - o texto às vezes usa nomes antigos ("CENTRO", "SANTA TERESA"), que as coordenadas resolvem;
  - a regra dá bairro a 25 dos 26, que recebem 120.915 dos 120.916 nascimentos em estabelecimentos de POA.
- **Alternativas descartadas:**
  - só as coordenadas: o Moinhos de Vento ficaria no Centro Histórico;
  - só onde as duas concordam: 9 estabelecimentos, entre eles Moinhos, Santa Casa e Divina Providência, ficariam sem bairro;
  - tirar o bairro do estabelecimento: mudaria o modelo lógico aprovado.
- **Consequências:**
  - erro conhecido: o Hospital Restinga e Extremo Sul (24 nascimentos) fica na Lomba do Pinheiro, como diz o texto do CNES, embora o endereço e as coordenadas sejam da Restinga;
  - a Divina Providência e o Instituto de Cardiologia ficam com o bairro do texto (Cascata e Azenha), e as coordenadas dão bairros vizinhos (Glória e Santana);
  - o bairro do estabelecimento não entra em nenhum indicador: ele diz onde a criança nasceu, e não onde a mãe mora.

### Código de estabelecimento que não existe no CNES vira `NULL`

- **Decisão:** na carga do SINASC, o `CODESTAB` que não existe no CNES é tratado como código inválido e vira `NULL`. A FK de `nascimento` para `estabelecimento` é mantida.
- **Confirmada por:** Pedro, em 2026-10-20.
- **Motivo:**
  - 3 dos 160 códigos citados (`0000296`, `2227886` e `8007209`, com 98 nascimentos, 0,08%) não estão em nenhuma das bases consultadas: as bases completas de 2018-06 e 2026-09 e os arquivos mensais do RS (`STRS`) de junho de 2017, 2018, 2019, 2021 e 2023 (`dados.md`);
  - os 98 nascimentos foram em hospital, segundo o próprio SINASC, então o mais provável é erro de digitação do código;
  - com a FK, o banco recusa qualquer código desconhecido que apareça no futuro.
- **Alternativas descartadas:**
  - tirar a FK e deixar os códigos como vieram: mais fiel à fonte, mas o banco deixaria de garantir a ligação;
  - procurar em mais bases completas (cerca de 500 MB cada): os arquivos mensais do RS indicam que os códigos nunca existiram.
- **Consequências:**
  - 918 nascimentos ficam sem estabelecimento: os 820 com `CODESTAB` vazio e os 98 com código inexistente;
  - o CNES tem que ser carregado antes do SINASC, e a carga do SINASC para com erro se a tabela `estabelecimento` estiver vazia.

## Decididas em 2026-11-23

### Porto Alegre no centro, municípios do RS como comparação (opção F)

- **Decisão:** o trabalho continua sendo sobre Porto Alegre. O banco passa a guardar os nascimentos de mães residentes no RS inteiro, para comparar POA com os outros municípios, e o município vira o nível de integração entre as fontes. O trabalho responde a três perguntas:
  - como a gravidez na adolescência evoluiu em POA (série de 2017 a 2024);
  - quem são as mães de 10–19 de POA, comparadas às de 20 anos ou mais;
  - como POA se compara aos outros municípios, e como a proporção se relaciona com os eixos sociais entre eles.
- **Confirmada por:** Pedro, em 2026-11-23.
- **Detalhes fechados na mesma data:**
  - **Agrupamento:** as divisões do IBGE que já vêm no arquivo de setores do Censo. A região geográfica imediata é a hierarquia dos municípios, e a concentração urbana de Porto Alegre (29 municípios) é o grupo de comparação "Grande POA".
  - **Bairros:** `bairro`, `regiao_op` e `censo_bairro` ficam como contexto social de POA, sem ligação com os nascimentos. O registro "Não informado" sai.
  - **Números pequenos:** a série anual é feita por grupo (POA, concentração urbana e resto do RS). A correlação entre municípios usa o triênio 2021–2023 somado e só os municípios com 300 ou mais nascimentos no triênio (166).
  - **Título:** continua "Gravidez na Adolescência em Porto Alegre: uma Análise Temporal e Territorial".
- **Motivo:**
  - a SMS não vai fornecer o bairro de residência, e nenhuma fonte pública o traz (ver "Fonte do bairro de residência", acima);
  - os `DNRS` que já temos trazem os 497 municípios do RS por residência, e a proporção varia de 4,1% a 23,5% entre os municípios maiores;
  - mantém POA como tema e mantém uma análise territorial, agora entre municípios;
  - as divisões do IBGE não exigem fonte nova, e o código do município é comum a todas as fontes, sem casamento por nome.
- **Alternativas descartadas:**
  - **C, o RS como tema:** o trabalho deixaria de ser sobre Porto Alegre;
  - **D, só POA:** o trabalho perderia a análise territorial e boa parte da integração entre fontes;
  - **E, tabulação agregada por LAI:** a SMS já negou um pedido parecido em 2025, e o prazo não cabe no semestre;
  - **Regiões de Saúde da SES-RS** como agrupamento: combinariam com o tema, mas exigiriam buscar e validar outra fonte.
- **Consequências:**
  - o modelo ganha `municipio`, `regiao` e `censo_municipio`. O `nascimento` e o `estabelecimento` passam a apontar para o município, e não mais para o bairro. O modelo lógico novo ainda passa pela aprovação do Pedro;
  - as views da cidade passam a filtrar POA, e os números de POA têm de continuar idênticos (122.621 nascimentos, 6,41% em 2023, 25,59 por mil, atraso de 67,39% para 51,11%);
  - a Fase 8 do roteiro deixa de existir, e o artigo e o pitch precisam ser atualizados.

### Versões republicadas do Censo 2022

- **Decisão:** a carga passa a usar o dicionário de 2026-11-13 e o `caracteristicas_domicilio1` de 2026-10-21, por bairro e por município. Os arquivos antigos continuam em `data/raw`, que é imutável, mas saem do `baixar_censo.py` e da carga.
- **Confirmada por:** Pedro, em 2026-11-23.
- **Motivo:**
  - os nomes antigos sumiram do FTP, e sem a troca os colegas não conseguiriam reconstruir o banco;
  - o dicionário tem o mesmo conteúdo, e no outro arquivo só a `V00003` mudou, uma variável que nenhuma view usa (`dados.md`);
  - o tema por município só existe na versão nova.
- **Alternativa descartada:** manter as versões antigas, que só existem na máquina de quem já baixou.

### Favelas como dado descritivo entre municípios

- **Decisão:** a população em favelas continua no banco e na view por município, mas fica fora da correlação entre municípios. A correlação usa renda, alfabetização e entorno. Por bairro, em POA, o eixo continua como antes.
- **Confirmada por:** Pedro, em 2026-11-23.
- **Motivo:** só 53 dos 497 municípios têm favela, e a correlação com a proporção de mães de 10–19 é quase nula (−0,04). Entre municípios, o indicador mede o porte urbano, e não a vulnerabilidade (`validacao.md`, etapa 40).
- **Alternativa descartada:** manter as favelas na correlação e comentar o resultado nulo.

### Estabelecimento ligado ao município, sem bairro

- **Decisão:** o estabelecimento passa a guardar o município, tirado do `CO_MUNICIPIO_GESTOR` do CNES pelos 6 primeiros dígitos. O município fica `NULL` quando o estabelecimento está fora do RS, porque a tabela `municipio` só tem o RS. A regra do bairro do estabelecimento, de 2026-10-20, deixa de valer.
- **Confirmada por:** Pedro, em 2026-11-23, no plano da opção F ("Estabelecimento: troca `id_bairro` por `cod_municipio`").
- **Motivo:**
  - com o RS inteiro, os estabelecimentos citados passam de 157 para 711, e 251 deles ficam em outros estados;
  - o CNES já traz o município, sem precisar casar texto nem coordenadas;
  - o bairro do estabelecimento não entrava em nenhum indicador.
- **Limitação:** o município é o do gestor do estabelecimento. Nenhum dos 711 tem gestão estadual (`0000` no fim do código), e em POA o gestor bate com o CEP (`dados.md`).

