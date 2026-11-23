# Dados

O que existe em `data/`, em que formato e o que já se sabe de cada arquivo. A origem dos arquivos (URL, data do download) fica em `FONTES.md`.

## Organização das pastas

```
data/raw/sinasc/DNRS{ano}.dbc                    # bruto, imutável (2017–2024)
data/raw/sinasc/doc/Estrutura_SINASC_para_CD.pdf # dicionário oficial
data/raw/sinasc/doc/Arq_Para_Tabulacao_A_Partir_1996.zip  # tabelas .cnv do TabNet
data/raw/observapoa/bairros_vigentes.zip         # shapefile dos bairros, lido de dentro do zip
data/raw/observapoa/rop.zip                      # shapefile das regiões do OP, lido de dentro do zip
data/raw/observapoa/Pop_Bairro_Censo_2022.csv    # população por bairro
data/raw/ibge_censo2022/dicionario_de_dados_agregados_por_setores_censitarios_20260520.xlsx
data/raw/ibge_censo2022/Agregados_por_bairros_{tema}_BR*.zip   # 13 temas, um CSV por zip, lido sem extrair
data/raw/ibge_censo2022/dicionario_de_dados_renda_responsavel_20260508.xlsx
data/raw/ibge_censo2022/Agregados_por_bairros_renda_responsavel_BR_20260508_csv.zip
data/raw/ibge_censo2022/RS_bairros_CD2022.gpkg   # desenho dos bairros usado pelo IBGE
data/raw/ibge_censo2022/dicionarios_de_dados_entorno.zip
data/raw/ibge_censo2022/Agregados_por_bairros_entorno_{domicílios,faces,moradores}_BR.zip  # entorno por bairro
data/raw/ibge_censo2022/Agregados_por_setores_basico_BR_20260520.zip  # setores, só para somar as favelas
data/raw/ibge_censo2022/Agregados_por_municipios_{tema}_BR*.zip  # os mesmos 17 temas, por município (opção F)
data/raw/ibge_censo2022/RS_Municipios_2022.zip   # malha municipal do RS, lida de dentro do zip
data/raw/ibge_censo2022/RS_RG_Imediatas_2022.zip # regiões geográficas imediatas do RS
data/raw/ibge_censo2022/dicionario_de_dados_agregados_por_setores_censitarios_20261113.xlsx  # versão republicada
data/raw/ibge_censo2022/Agregados_por_bairros_caracteristicas_domicilio1_BR_20261021.zip     # versão republicada
data/raw/cnes/BASE_DE_DADOS_CNES_202609.ZIP     # base completa do CNES, Brasil inteiro; a carga lê só o tbEstabelecimento
data/processed/sinasc/DNRS{ano}.dbf              # descompactado; gerado por etl.sinasc.ler_ano
```

## Território (ObservaPOA)

Conferido em 2026-10-18 com `etl/validacao/explorar_territorio.py`.

### Bairros oficiais — `bairros_vigentes.zip`

- **Leitura:** `gpd.read_file("data/raw/observapoa/bairros_vigentes.zip!bairros_vigentes/bairros_vigentes.shp")`, sem extrair.
- **Conteúdo:** 128 polígonos que formam **94 bairros**. `CODIGO` (inteiro) e `NOME` são únicos por bairro e não têm nulos.
- **Bairros com mais de um polígono:** Arquipélago (código 104, 34 ilhas) e Boa Vista do Sul (código 203, 2 partes). Para ter uma linha por bairro, os polígonos precisam ser unidos (`dissolve("CODIGO")`).
- **Outras colunas:**
  - `OBJECTID`, `EDITOR` (vazio) e `DATA_EDICA` (2016-10-20 nos polígonos olhados, coerente com a Lei dos Bairros de 2016);
  - `SHAPE_AREA` e `SHAPE_LEN`, que vêm zeradas, então a área precisa ser calculada da geometria.
- **Nomes:** em maiúsculas, a maioria com acento (34 dos 94). Há irregularidades: `CEL. APARICIO BORGES` vem abreviado e sem acento, e `VILA  ASSUNÇÃO` tem espaço duplo.
- **Coordenadas:** `EPSG:10665` (TM-POA, a projeção local da prefeitura, sobre o SIRGAS 2000), em metros. A área total é de 472,28 km². As 128 geometrias são válidas.
- **No PostGIS:** o PostGIS do projeto (3.6.4) não traz o `EPSG:10665` na tabela `spatial_ref_sys`, que tem 8.500 sistemas (conferido em 2026-10-18). Uma coluna `geometry(MultiPolygon, 10665)` aceita os dados, mas `ST_Transform` para outro sistema falha com `Cannot find SRID (10665) in spatial_ref_sys`. Por isso as geometrias são convertidas na carga para `EPSG:31982` (decisão de 2026-10-19, regra em `tratamento.md`).

### Regiões do OP — `rop.zip`

- **Conteúdo:** 50 polígonos que formam **17 regiões**, com `NUM` de 1 a 17 e `NOME`. A região Ilhas (17) tem 34 partes.
- **`NUM_RP`:** número da Região de Planejamento, com 8 valores distintos. Não faz parte do recorte do projeto.
- **Coordenadas:** o mesmo sistema dos bairros (`EPSG:10665`), cobrindo a mesma área total.
- **Relação com os bairros:**
  - 69 bairros caem inteiros numa só região;
  - 25 tocam uma segunda região, quase sempre com menos de 0,1% da área, o que é diferença de traçado entre os dois mapas;
  - a única sobreposição relevante é a do Sarandi: 97,8% na Norte e 2,2% na Noroeste;
  - todas as 17 regiões têm pelo menos um bairro.

  A regra adotada está em `tratamento.md`.

### População por bairro — `Pop_Bairro_Censo_2022.csv`

- **Formato:** latin-1, separador `;`, quebras de linha CRLF.
- **Estrutura:**
  - a 1ª linha é um título e a 2ª é o cabeçalho (`Bairro;Número;Percentual;`);
  - em seguida vêm 94 bairros, uma linha `Total` (1.332.845) e duas linhas de rodapé (fonte e elaboração).
- **Números:** a população usa ponto como separador de milhar (`62.448`), e o percentual usa vírgula decimal (`4,69`).
- **Nomes:** escritos com maiúscula só na inicial, como `Coronel Aparício Borges` e `Mont'Serrat`. Depois de `normalizar_nome`, os **94 casam com os 94 do shapefile**.

## Censo 2022 (IBGE) — agregados por bairro

Conferido em 2026-10-18 com `etl/validacao/explorar_censo.py` (rodar com `uv run python -m etl.validacao.explorar_censo`).

### Formato e leitura

- **Um zip por tema**, cada um com um CSV do Brasil inteiro. O pandas lê o CSV direto do zip.
- **CSV:** latin-1, separador `;`, valores entre aspas, quebras de linha CRLF.
- **Identificação:** `CD_BAIRRO` (10 dígitos) e `NM_BAIRRO` em todos os temas. Os 7 primeiros dígitos são o município, e Porto Alegre sai do filtro `CD_BAIRRO` começando com `4314902`. Só o tema `basico` traz as colunas de município, distrito, região etc.
- **Nomes das variáveis:** `V` seguido de números, como `V01023`. No tema `basico` elas vêm em minúsculas (`v0001`). O significado está no dicionário: a aba "Dicionário Básico" cobre o tema básico, e "Dicionário não PCT" cobre os outros temas.
- **Números:**
  - inteiros sem separador de milhar, e decimais com vírgula (`2,5`);
  - **exceção:** na renda, 138 valores do Brasil usam ponto decimal (`3000.5`). Em Porto Alegre são dois, ambos medianas: Medianeira e Vila Jardim. Não existe separador de milhar, então trocar a vírgula por ponto converte os dois formatos.

### Valores marcados

- **Porto Alegre não tem nenhum valor marcado.** Nos 94 bairros e nos 17 temas (os 13 da pasta principal, a renda e os 3 do entorno), todas as células são números.
- **No Brasil,** o marcador que aparece é `.`, e não `X`: 102 bairros vêm com a linha inteira de pontos. São bairros sem moradores, com população `0` ou `.` no tema `basico`. Todo bairro com pelo menos 1 morador vem completo.
- O `X` de sigilo citado no `CLAUDE.md` vale para as variáveis dos setores censitários. No tema básico por setor, o único baixado, a população (`v0001`) dos 2.744 setores de Porto Alegre vem toda numérica.

### Bairros de Porto Alegre × bairros oficiais

São **94 bairros**, os mesmos dos oficiais:
- **Nome:**
  - nenhum nome é igual ao do shapefile sem normalizar. O IBGE escreve só a inicial maiúscula (`Medianeira`);
  - depois de `normalizar_nome`, os 94 casam, sem sobra dos dois lados;
  - os casos que pedem mais que maiúsculas e acentos são `Menino-Deus`, `Coronel Aparício Borges`, `Vila Assunção` (com espaço duplo no shapefile) e `MontSerrat`.
- **Código:** o `CD_BAIRRO` do IBGE numera os bairros de 001 a 098, sem os números 017, 020, 053 e 064, e em outra ordem (corrigido em 2026-10-18; antes dizia "de 001 a 094"). O final dele **não** é o `CODIGO` do shapefile em nenhum dos 94 casos, então a ligação tem que ser pelo nome.
- **População:** igual à do `Pop_Bairro_Censo_2022.csv` do ObservaPOA nos 94 bairros, com total de 1.332.845.
- **Desenho:** pela malha `RS_bairros_CD2022.gpkg` (`EPSG:4674`, 99 polígonos em Porto Alegre), reprojetada para `EPSG:10665`:
  - a sobreposição mediana com o bairro oficial de mesmo nome é de 99,6%;
  - o pior caso, medido pela área oficial, é o Jardim Floresta: 89% dele cai no Jardim Floresta do IBGE;
  - a área total do IBGE é de 495,39 km², contra 472,28 km² dos oficiais. A diferença vem quase toda do Arquipélago (66,1 contra 43,5 km²), onde o IBGE inclui a água entre as ilhas;
  - o resto são diferenças de traçado: o IBGE monta os bairros juntando setores censitários.

### Variáveis que interessam ao projeto

| Uso | Tema | Variável | Valor em POA |
|---|---|---|---|
| Denominador da taxa de fecundidade | demografia | `V01023`: mulheres de 15 a 19 anos | 37.105 na cidade |
| População total | basico | `v0001`: total de pessoas | 1.332.845 |
| Alfabetização | alfabetizacao | `V00644`–`V00656`: pessoas por faixa de idade de 15+; `V00748`–`V00760`: as alfabetizadas nas mesmas faixas | 98,26% na cidade; de 93,26% a 99,83% entre os bairros |
| Renda | renda_responsavel | `V06004`: rendimento médio do responsável; `V06006`: rendimento **mediano** do responsável | mediana de R$ 1.212 a R$ 15.000 entre os bairros |
| Favelas | setores, tema básico | `v0001` somado nos setores com `CD_FCU` (ver abaixo) | 175.519 pessoas, 13,17% da cidade; até 70,3% num bairro |
| Entorno | entorno_moradores | `V05200`: moradores pesquisados; `V05207`, `V05210`, `V05213` e `V05222`: moradores em face sem pavimentação, sem bueiro, sem iluminação e sem calçada | sem pavimentação: 10,93% na cidade, de 0% a 92,86% entre os bairros |

- **Faixas de idade:**
  - o tema demografia traz faixas de 5 anos até 29 anos (incluindo 10–14 e 15–19) e de 10 anos depois disso, por sexo;
  - o tema cor ou raça usa faixas largas (como 12–17 e 15–29) que não isolam os 15–19.
- **Renda:** só considera os responsáveis **com** rendimento, em domicílios particulares permanentes ocupados. Também há variâncias (`V06003`, `V06005`).
- **Outros temas:**
  - características do domicílio, parte 1: espécie do domicílio, número de moradores, crianças de 0 a 9 anos;
  - características do domicílio, partes 2 e 3: banheiros, abastecimento de água e destino do esgoto;
  - cor ou raça, parentesco, óbitos, indígenas e quilombolas.
- **O que não existe por bairro:**
  - **nível de instrução**: vem só da amostra, por área de ponderação (`Microdados_e_Areas_de_Ponderacao/` no FTP). Por isso a escolaridade do bairro é medida pela alfabetização (`decisoes.md`);
  - **favela ou comunidade urbana**: nenhuma variável nos agregados por bairro. A população em favelas sai da soma dos setores (ver "Setores e favelas" abaixo);
  - **rendimento por sexo**: o tema de renda só traz `V06001` a `V06006`, todas sobre o responsável pelo domicílio, sem separar homens e mulheres. Por isso a razão de rendimento entre homens e mulheres saiu do escopo (`decisoes.md`).

### Entorno dos domicílios

Conferido em 2026-10-18 com `explorar_censo.py`. São as características da face de quadra onde fica o domicílio, levantadas pelo recenseador. Elas saem numa pasta própria do FTP (ver `FONTES.md`), com um dicionário para cada tema.

- **Temas:**
  - `entorno_domicílios`: domicílios, `V05000` a `V05034`;
  - `entorno_moradores`: moradores, `V05200` a `V05234`;
  - `entorno_faces`: faces de quadra, `V05400` a `V05434`.
- **Itens:** circulação da via, pavimentação, bueiro, iluminação pública, ponto de ônibus, ciclovia, calçada, obstáculo na calçada, rampa para cadeirante e arborização. Cada item vem como "sim", "não" e "não declarado".
- **Mesmo formato dos outros temas:** `CD_BAIRRO`, `NM_BAIRRO` e variáveis `V`. Os 94 bairros de POA vêm completos, sem marcador.
- **Moradores:**
  - `V05200` soma 1.319.647, os moradores de domicílios particulares permanentes ocupados nos setores onde o entorno foi pesquisado;
  - em cada item, "sim", "não" e "não declarado" somam exatamente o `V05200` nos 94 bairros. O percentual sem o item é "não" ÷ `V05200`.

| Item (moradores em face sem…) | Cidade | Entre os bairros |
|---|---|---|
| pavimentação (`V05207`) | 10,93% | de 0% a 92,86% |
| bueiro (`V05210`) | 21,56% | de 0% a 96,39% |
| iluminação pública (`V05213`) | 5,70% | de 0% a 25,73% |
| calçada (`V05222`) | 18,08% | de 0% a 89,14% |

### Setores e favelas

Os agregados por bairro não marcam favelas, mas o tema básico por setor marca. Só ele foi baixado, e a tabela de setores continua fora do modelo.

- **Arquivo:** `Agregados_por_setores_basico_BR_20260520.zip`, com o mesmo formato dos temas por bairro e um setor por linha. Porto Alegre tem 2.744 setores.
- **Colunas usadas:**
  - `CD_BAIRRO`, preenchido em todos os setores de POA;
  - `CD_FCU` e `NM_FCU`, código e nome da favela ou comunidade urbana (`.` quando o setor não é de favela);
  - `CD_TIPO`, que vale `1` nos setores de favela;
  - as divisões territoriais do IBGE para cada setor (conferido em 2026-11-23): `CD_MUN`, `CD_RGI` e `NM_RGI` (região geográfica imediata), `CD_RGINT` e `NM_RGINT` (intermediária) e `CD_CONCURB` e `NM_CONCURB` (concentração urbana). No RS, os setores somam 498 municípios. Porto Alegre está na região imediata e na intermediária "Porto Alegre", e a concentração urbana de Porto Alegre (`4314902`) tem 29 municípios;
  - `v0001`, a população.
- **Em POA:**
  - 323 setores em 125 favelas, todos com `CD_TIPO = 1`;
  - os mesmos 323 setores e 125 favelas da lista oficial do IBGE (`FavelaseComunidadesUrbanas2022Setores_20250417.xlsx`, conferida em 2026-10-18 e não guardada).
- **Soma por bairro:**
  - a soma de `v0001` dos setores de cada bairro é igual à população publicada por bairro nos 94 casos;
  - somando só os setores de favela, são 175.519 pessoas (13,17% da cidade), em 38 bairros;
  - os maiores percentuais são Serraria (70,3%), Cascata (63,4%), Coronel Aparício Borges (62,9%), Bom Jesus (60,8%) e Anchieta (59,2%);
  - 10 favelas têm setores em mais de um bairro. Isso não atrapalha a soma, porque cada setor fica num só bairro.

## Censo 2022 (IBGE) — agregados por município (opção F)

Conferido em 2026-11-23 com `etl/validacao/explorar_municipios.py` (etapa 40).

### Formato

- **Mesmo formato dos bairros.** O IBGE publica os mesmos 17 temas (13 gerais, a renda e 3 de entorno) agregados por município. Só a identificação muda: `CD_MUN` (7 dígitos) e `NM_MUN` no lugar de `CD_BAIRRO` e `NM_BAIRRO`. As 3.511 variáveis são as mesmas dos bairros, com os mesmos códigos, e o mesmo `etl.censo.valor` lê os valores.
- **RS:** 497 municípios, os mesmos do SINASC.
- **Valores marcados:** nenhum. São 0 `X` ou `.` em 1.744.967 valores do RS.
- **Regionalização:** o tema básico traz `CD_RGI` e `NM_RGI` (região geográfica imediata), `CD_RGINT` e `NM_RGINT` (intermediária) e `CD_CONCURB` e `NM_CONCURB` (concentração urbana). No RS são 43 regiões imediatas, com 3 a 30 municípios cada (mediana de 9), e 8 intermediárias. Todo município tem região.
- **Porto Alegre:** está na região imediata "Porto Alegre", que tem 23 municípios. A concentração urbana de Porto Alegre tem 29 municípios, espalhados por três regiões imediatas (Porto Alegre, Novo Hamburgo–São Leopoldo e Caxias do Sul):
  - Alvorada, Araricá, Cachoeirinha, Campo Bom, Canoas, Capela de Santana, Dois Irmãos, Eldorado do Sul, Esteio, Estância Velha;
  - Glorinha, Gravataí, Guaíba, Ivoti, Lindolfo Collor, Morro Reuter, Nova Hartz, Nova Santa Rita, Novo Hamburgo, Picada Café;
  - Porto Alegre, Portão, Presidente Lucena, Sapiranga, Sapucaia do Sul, São José do Hortêncio, São Leopoldo, São Sebastião do Caí e Viamão.

  Há outras 13 concentrações urbanas no RS.

### Porto Alegre por município × somada dos bairros

Os valores de POA no arquivo por município são **idênticos** aos que já estão no banco, somados dos 94 bairros:

| Variável | Por município | Pelos bairros |
|---|---|---|
| População (`V0001`) | 1.332.845 | 1.332.845 |
| Mulheres de 15–19 (`V01023`) | 37.105 | 37.105 |
| Pessoas em favelas (soma dos setores) | 175.519 | 175.519 |
| Alfabetizados de 15+ | 98,26% | 98,26% |
| Moradores em face sem pavimentação | 10,93% | 10,93% |

- **Renda de POA** publicada por município: média de R$ 5.383,55 e mediana de R$ 3.000, a maior mediana do RS.
- **População dos setores:** a soma do `v0001` dos setores é igual à população publicada nos 497 municípios. Isso permite somar as favelas por município, como já se faz por bairro.
- **Setores sem município:** o arquivo de setores tem linhas com `CD_MUN = "."` no RS. Por isso uma contagem direta dá 498 "municípios".

### Distribuição no RS

| Indicador | Mínimo | Mediana | Máximo |
|---|---|---|---|
| Renda mediana do responsável (R$) | 1.212 | 1.800 | 3.000 |
| Renda média do responsável (R$) | 1.607,55 | 2.725,48 | 16.439,56 |
| Alfabetizados de 15+ (%) | 83,42 | 95,71 | 98,95 |
| População em favelas (%) | 0 | 0 | 15,32 |
| Moradores em face sem pavimentação (%) | 0 | 13,71 | 88,69 |

- **Renda mediana comprimida:** vai de um salário mínimo (R$ 1.212) a R$ 3.000, com muitos empates.
- **Favelas:** só 53 municípios têm população em favela.

### Malha municipal — `RS_Municipios_2022.zip` e `RS_RG_Imediatas_2022.zip`

- **Municípios:**
  - 499 polígonos, em `EPSG:4674`, com as colunas `CD_MUN`, `NM_MUN`, `SIGLA_UF` e `AREA_KM2`;
  - nenhuma geometria inválida, e 3 multipartes;
  - os 497 municípios do Censo estão todos na malha.
- **Lagoas:** dois polígonos não são municípios, a Lagoa Mirim (`4300001`) e a Lagoa dos Patos (`4300002`). Precisam ficar de fora da carga.
- **Regiões imediatas:** 45 polígonos, com as colunas `CD_RGI`, `NM_RGI`, `SIGLA_UF` e `AREA_KM2`. São as 43 do Censo mais as duas lagoas (`437777` e `438888`).
- **Município × região:** cada município cai 100% dentro da região que o Censo indica para ele.

### Versões republicadas pelo IBGE

Dois arquivos do download de 2026-10-18 foram republicados com outro nome, e o nome antigo sumiu do FTP:

- **Dicionário** (`_20260520` → `_20261113`): mesmo conteúdo. As 3.400 variáveis das quatro abas são as mesmas, com as mesmas descrições.
- **`caracteristicas_domicilio1` por bairro** (sem data → `_20261021`): só a `V00003` ("Unidades de Habitação em Domicílios Coletivos Com Morador") mudou.
  - No Brasil, mudou em 402 bairros; em POA, em 16.
  - A soma de POA passou de 6.152 para 6.570.
  - Nenhuma view usa essa variável.

## SINASC — `DNRS{ano}`

Conferido em 2026-10-17 com `etl/validacao/explorar_sinasc.py`.

### Formato e leitura

- `.dbc` é um DBF compactado. O `pyreaddbc.dbc2dbf` gera o `.dbf`, e o `dbfread` lê o resultado com `encoding="latin-1"`.
- Todas as colunas são lidas como **texto**. A largura dos campos muda entre anos, então os valores precisam de `strip()`.
- Em 2017, a coluna `contador` vem em minúsculas, e nos outros anos vem como `CONTADOR`. O leitor converte todos os nomes para maiúsculas.
- `DTNASC` vem como `DDMMAAAA`. Em todos os anos, 100% dos registros têm o ano de `DTNASC` igual ao ano do arquivo.

### Cobertura e volume

Cada arquivo traz o RS inteiro. Porto Alegre sai do filtro `CODMUNRES == '431490'`.

- **Organização por residência** (conferido em 2026-11-23, no arquivo de 2023): os 120.974 registros têm `CODMUNRES` do RS, e 208 deles nasceram fora do estado (`CODMUNNASC` de outra UF). Então o arquivo traz todos os nascimentos de mães residentes no RS, e a contagem por município de residência fica completa.
- **Residência ≠ local do parto:** em 2023, 41.694 nascimentos (34%) ocorreram fora do município de residência da mãe.
- **Código do município:** o SINASC usa 6 dígitos (`431490`), e o IBGE, 7 (`4314902`). O 7º é um dígito verificador, então a ligação é pelos 6 primeiros.
- **Ligação com o IBGE** (conferida em 2026-11-23, nos 8 anos):
  - os 1.025.303 nascimentos de 2017–2024 têm `CODMUNRES` que casa, pelos 6 primeiros dígitos, com um dos 497 municípios do Censo;
  - nenhum código do IBGE repete os 6 primeiros dígitos;
  - todos os 497 municípios têm nascimentos no triênio 2021–2023;
  - a idade da mãe vem ignorada em 11 nascimentos.

| Ano | Linhas (RS) | Mães residentes em POA |
|---|---|---|
| 2017 | 141.568 | 18.490 |
| 2018 | 140.047 | 17.579 |
| 2019 | 134.596 | 16.520 |
| 2020 | 130.742 | 15.687 |
| 2021 | 124.446 | 14.153 |
| 2022 | 120.942 | 13.679 |
| 2023 | 120.974 | 13.663 |
| 2024 | 111.988 | 12.850 |

**Checagens de referência:**
- **2021:** o arquivo tem 14.153 nascimentos, contra 14.149 da SMS. A diferença é de 4 registros, ou 0,03%.
- **2023:** o arquivo tem 13.663 nascimentos e 6,41% de mães de 10–19 anos. Os dois números são iguais aos do boletim epidemiológico da SMS "Nascidos Vivos de Porto Alegre, 2014 a 2023" (set/2025, Tabela 1), que usa dados do SINASC extraídos em 2025-09-08.

### Colunas

São 61 colunas, **as mesmas nos 8 anos**:

`CONTADOR` `ORIGEM` `CODESTAB` `CODMUNNASC` `LOCNASC` `IDADEMAE` `ESTCIVMAE` `ESCMAE` `CODOCUPMAE` `QTDFILVIVO` `QTDFILMORT` `CODMUNRES` `GESTACAO` `GRAVIDEZ` `PARTO` `CONSULTAS` `DTNASC` `HORANASC` `SEXO` `APGAR1` `APGAR5` `RACACOR` `PESO` `IDANOMAL` `DTCADASTRO` `CODANOMAL` `NUMEROLOTE` `VERSAOSIST` `DTRECEBIM` `DIFDATA` `DTRECORIGA` `NATURALMAE` `CODMUNNATU` `CODUFNATU` `ESCMAE2010` `SERIESCMAE` `DTNASCMAE` `RACACORMAE` `QTDGESTANT` `QTDPARTNOR` `QTDPARTCES` `IDADEPAI` `DTULTMENST` `SEMAGESTAC` `TPMETESTIM` `CONSPRENAT` `MESPRENAT` `TPAPRESENT` `STTRABPART` `STCESPARTO` `TPNASCASSI` `TPFUNCRESP` `TPDOCRESP` `DTDECLARAC` `ESCMAEAGR1` `STDNEPIDEM` `STDNNOVA` `CODPAISRES` `TPROBSON` `PARIDADE` `KOTELCHUCK`

**Não existe `CODBAIRES` nem nenhum outro campo de endereço** (bairro, CEP, logradouro). O único dado territorial da residência é `CODMUNRES`. Isso está em aberto em `decisoes.md`.

Conferido em 2026-10-18:
- **`CONTADOR`** é único dentro de cada arquivo anual, no RS inteiro, nos 8 anos. Junto com o ano, identifica cada nascimento.
- **`CODESTAB`** é o código CNES do estabelecimento onde a criança nasceu. Em Porto Alegre vem vazio em 0,55% a 0,85% dos nascimentos, conforme o ano, e cita de 39 a 78 estabelecimentos distintos por ano.

### Completude das variáveis principais

Calculada sobre os nascimentos de POA. A tabela mostra o maior valor entre os 8 anos.

| Variável | % vazio (máx.) | % só noves (máx.) |
|---|---|---|
| `IDADEMAE` | 0,00 | 0,01 (2018) |
| `ESCMAE2010` | 0,03 | 0,08 (2021) |
| `RACACORMAE` | 0,06 | 0,00 |
| `CONSULTAS` | 0,00 | 0,44 (2024) |
| `CONSPRENAT` | 0,35 | 0,44 (2024) |
| `SEMAGESTAC` | 0,03 | 0,00 |
| `PESO` | 0,01 | 0,00 |

Todas as variáveis principais passam de 99% de preenchimento em todos os anos.

### Dicionário e códigos

Conferido em 2026-10-18 com `etl/validacao/explorar_dicionario_sinasc.py`, contra duas fontes do DATASUS (ver `FONTES.md`):
- o dicionário oficial, `Estrutura_SINASC_para_CD.pdf` (atualizado em 12/2019);
- os arquivos de conversão do TabNet (`.cnv`), que dizem como cada código é tabulado.

Os números abaixo somam os 122.621 nascimentos de POA de 2017 a 2024.

| Variável | Códigos (dicionário) | Ignorado | Encontrado em POA |
|---|---|---|---|
| `ESCMAE2010` | 0 Sem escolaridade; 1 Fundamental I (1ª a 4ª série); 2 Fundamental II (5ª a 8ª); 3 Médio; 4 Superior incompleto; 5 Superior completo | 9 | todos os códigos são válidos; 28 com 9 e 14 vazios |
| `SERIESCMAE` | 1 a 8: a última série concluída dentro do nível de `ESCMAE2010` | — | ver abaixo |
| `ESCMAEAGR1` | 00 a 12: nível e série juntos (por exemplo, 03 Fundamental II incompleto, 04 Fundamental II completo) | 09 | ver abaixo |
| `CONSULTAS` | 1 Nenhuma; 2 de 1 a 3; 3 de 4 a 6; 4 sete ou mais | 9 | 130 com 9, sendo 57 em 2024 |
| `CONSPRENAT` | número de consultas | 99 (o TabNet só tabula de 01 a 50) | 130 com 99, 252 vazios; 1.272 com zero |
| `RACACORMAE` | 1 Branca; 2 Preta; 3 Amarela; 4 Parda; 5 Indígena | **sem código**; no TabNet, o 9 conta como "em branco" | nenhum 9; 21 vazios |
| `PARTO` | 1 Vaginal; 2 Cesário | 9 | nenhum 9; 1 vazio (2023) |
| `IDADEMAE` | idade em anos | 00 e acima de 65 (TabNet) | um 99; de 12 a 56 anos no resto |
| `SEMAGESTAC` | semanas de gestação | — | 17 vazios; de 19 a 45 semanas |
| `PESO` | gramas | 0000 e de 9000 para cima (TabNet) | 3 vazios; de 100 a 6.035 g |

- **`CONSULTAS` é `CONSPRENAT` agrupada:** a faixa bate em 100% dos registros que têm as duas, e todo `CONSPRENAT = 99` tem `CONSULTAS = 9`.
- **`CONSPRENAT` vazio quer dizer nenhuma consulta:** os 252 registros com ele vazio têm `CONSULTAS = 1` (nenhuma). Conferido em 2026-10-18.
- **`SERIESCMAE` vazia nem sempre é falta de dado.** Ela só existe para os níveis divididos em séries:
  - preenchida para Fundamental I (séries 1 a 4), Fundamental II (5 a 8) e Médio (1 a 3);
  - vazia, como esperado, para sem escolaridade e superior. Por isso 34–37% dos registros vêm vazios;
  - nos níveis com série, só 269 registros (0,2%) vêm sem ela.
- **`ESCMAEAGR1` é calculada a partir de `ESCMAE2010` e `SERIESCMAE`:** a combinação das duas dá sempre o mesmo código, sem exceção. Os códigos 10, 11 e 12 ("incompleto ou inespecífico") são os registros com nível e sem série.
- **`DTNASCMAE`** vem preenchida em 99,99% e sempre como data válida. A idade calculada por ela na data do parto é igual a `IDADEMAE` em 122.585 dos 122.610 registros que têm as duas (99,98%). Das 25 diferenças, 22 são de um ano.

### Valores extremos

- **`PESO`:**
  - 87 nascimentos abaixo de 500 g. A maioria tem idade gestacional compatível, com mediana de 22 semanas;
  - **implausíveis:** o registro de 100 g (2022, sem idade gestacional) e 6 registros abaixo de 500 g com 30 semanas ou mais (como 225 g com 35 semanas);
  - 69 acima de 5.000 g, sendo o maior 6.035 g com 38 semanas.
- **`CONSPRENAT`:** 584 registros de 20 a 50 consultas, até 41, sem valores entre 51 e 98. É alto, mas possível numa gestação de risco acompanhada toda semana.
- **`SEMAGESTAC`:**
  - 27 nascimentos com menos de 22 semanas, que são nascidos vivos muito prematuros e válidos;
  - 35 com 45 semanas, o máximo encontrado.
- **`IDADEMAE`:**
  - nenhuma mãe com menos de 12 anos. De 12 a 14 anos são 356 nascimentos nos 8 anos (9 com 12, 55 com 13, 292 com 14);
  - uma mãe com 56 anos.

### Em aberto

- ~~**Atraso escolar**~~: decidido em 2026-10-19, pela distorção idade-série do INEP (`decisoes.md`). A regra está em `tratamento.md`.
- ~~**Pesos implausíveis**~~: decidido em 2026-10-19. Os 7 registros são mantidos como vieram (`decisoes.md`).
- ~~**`CONSPRENAT` vazio**~~: decidido em 2026-10-19. Ele vira 0, e o `CONSULTAS` não é carregado (`decisoes.md`).

## CNES — base completa

Conferido em 2026-10-20 com `etl/validacao/explorar_cnes.py` (rodar com `uv run python -m etl.validacao.explorar_cnes`, com o banco carregado).

### Formato e leitura

- **Um zip por competência** (mês), com 109 CSVs do Brasil inteiro. O que interessa é o `tbEstabelecimento{aaaamm}.csv`, lido de dentro do zip.
- **CSV:** latin-1, separador `;`, valores entre aspas. O de 2026-09 tem 640.122 estabelecimentos, um por `CO_CNES`, sem repetição.
- **Colunas usadas:** `CO_CNES` (7 dígitos), `NO_FANTASIA`, `NO_BAIRRO`, `CO_CEP`, `NU_LATITUDE` e `NU_LONGITUDE` (SIRGAS 2000 geográfico, com ponto decimal). As colunas de data vêm com o nome da função que as gerou, como `TO_CHAR(DT_ATUALIZACAO,'DD/MM/YYYY')`.

### Estabelecimentos citados pelos nascimentos

- **160 códigos** aparecem no `CODESTAB` dos nascimentos de 2017–2024. Por ano, são de 38 a 77.
- **157 estão na base de 2026-09.** Todos têm nome fantasia, com no máximo 55 caracteres, e coordenadas. 5 estão desabilitados (`CO_MOTIVO_DESAB` preenchido), mas continuam na base.
- **3 não existem:** `0000296` (70 nascimentos em 2017–2018, num hospital de POA), `2227886` (25, em 2017–2023, município de parto 431840) e `8007209` (3, em 2018–2019, município 432300). Eles não estão na base de 2018-06 nem nos arquivos mensais do RS (`STRS`) de junho de 2017, 2018, 2019, 2021 e 2023. O mais provável é erro de digitação no SINASC (`decisoes.md`, 2026-10-20).
- **Em POA:** 26, pelo CEP (90 ou 91) e pelo município gestor (431490), que dão os mesmos. Eles recebem 120.916 dos 121.703 nascimentos com estabelecimento conhecido; os 131 de fora recebem só 787.
- **Concentração:** 9 hospitais de POA recebem 99,3% dos nascimentos com estabelecimento conhecido. O que mais recebe é o Conceição (21.689), seguido do Moinhos de Vento (17.727) e do Clínicas (16.216). O São Lucas da PUCRS aparece só até 2020.

### Estabelecimentos citados no RS inteiro (opção F)

Conferido em 2026-11-23, na etapa 43.

- **740 códigos** aparecem no `CODESTAB` dos 1.025.303 nascimentos do RS de 2017–2024.
- **711 estão na base de 2026-09.** O município vem do `CO_MUNICIPIO_GESTOR` (6 dígitos):
  - 460 têm o gestor no RS;
  - 251 têm o gestor em outros estados, onde nasceram filhos de mães gaúchas;
  - nenhum tem gestão estadual (código terminado em `0000`).
- **29 não existem na base,** em 10.567 nascimentos (1,03%). O `2227886` sozinho tem 8.107, e os seguintes são o `2247062` (865), o `2232138` (681), o `8007209` (299), o `2248212` (186) e o `0000296` (167). Os três de POA já tinham sido procurados em outras bases (acima). Os outros 26 não foram.
- **`CODESTAB` vazio:** 4.195 nascimentos (0,41%).

### Bairro dos estabelecimentos de POA

> Histórico: desde 2026-11-23, o estabelecimento não guarda mais o bairro (`decisoes.md`). A análise abaixo fica como registro.


O texto (`NO_BAIRRO`) e as coordenadas dão o mesmo bairro oficial em 17 dos 26. Nos 9 restantes:

| Estabelecimento | Nascimentos | Texto | Coordenadas | O que se vê |
|---|---|---|---|---|
| Hospital Moinhos de Vento | 17.727 | Moinhos de Vento | Centro Histórico | as coordenadas estão erradas: o endereço é a Ramiro Barcelos, 910 |
| Santa Casa | 14.893 | "CENTRO" | Centro Histórico | o texto usa o nome antigo do bairro |
| Hospital Divina Providência | 9.989 | Cascata | Glória | bairros vizinhos; não deu para confirmar |
| Hospital Restinga e Extremo Sul | 24 | Lomba do Pinheiro | Restinga | o texto está errado: o endereço é na Restinga |
| Instituto de Cardiologia | 22 | Azenha | Santana | bairros vizinhos; não deu para confirmar |
| PA Cruzeiro do Sul | 4 | "SANTA TERESA" | Santa Tereza | grafia diferente do nome oficial |
| UAA Hospital de Clínicas | 2 | Rio Branco | — | coordenada padrão |
| PA Saúde Restinga | 1 | "RESTINGA NOVA" | — | coordenada padrão, e o texto não é um bairro oficial |
| US Aparício Borges | 1 | Cel. Aparício Borges | Glória | bairros vizinhos |

- **Coordenada padrão:** `-30.033, -51.23` aparece em 26 dos 10.158 estabelecimentos com município gestor POA. É um ponto no centro, usado quando falta a localização, e cai no Centro Histórico.
- A regra decidida está em `tratamento.md` e em `decisoes.md` (2026-10-20).
