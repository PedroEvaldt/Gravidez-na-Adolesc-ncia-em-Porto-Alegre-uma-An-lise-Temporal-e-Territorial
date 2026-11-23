# Validação dos dados (Bloco 0)

Relatório da exploração feita antes da modelagem, entre 2026-10-16 e 2026-10-18 (etapas 0 a 14 do roteiro). O objetivo era responder se as fontes previstas permitem o projeto como foi desenhado. Os detalhes de cada arquivo estão em `dados.md`, e as origens em `FONTES.md`.

**Situação:** revisado e aprovado pelo Pedro em 2026-10-19.

## Resumo

| Pergunta                                                         | Resposta                                                                                                                                                             |
| ---------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| O SINASC tem os nascimentos de Porto Alegre de 2017 a 2024?      | Sim. São 122.621 nascimentos de mães residentes, com totais que batem com a SMS.                                                                                     |
| As variáveis do SINASC são confiáveis?                           | Sim. As principais passam de 99% de preenchimento, e os códigos seguem o dicionário.                                                                                 |
| O SINASC tem o bairro de residência?                             | **Não.** Os arquivos públicos não têm nenhum campo de endereço. O pedido à SMS está em andamento.                                                                    |
| Existe um mapa oficial dos 94 bairros e das 17 regiões do OP?    | Sim, no ObservaPOA. Cada bairro foi ligado a uma região.                                                                                                             |
| O Censo 2022 tem dados para os 94 bairros oficiais?              | Sim. Os bairros do IBGE são os mesmos em nome, população e desenho.                                                                                                  |
| O Censo 2022 tem o denominador da taxa e os indicadores sociais? | Sim para mulheres de 15–19, renda, alfabetização e entorno. A população em favelas sai da soma dos setores. Não há nível de instrução nem renda por sexo por bairro. |

## SINASC

**Arquivos.** São os `DNRS2017` a `DNRS2024` do FTP do DATASUS, com o RS inteiro. Porto Alegre sai de `CODMUNRES = '431490'`. As 61 colunas são as mesmas nos 8 anos.

**Volume e conferência com a SMS:**

- **total:** o arquivo de 2021 tem 14.153 nascimentos, contra 14.149 informados pela SMS (diferença de 0,03%). O de 2023 tem 13.663, igual ao boletim epidemiológico da SMS de set/2025;
- **proporção:** a de nascidos vivos de mães de 10–19 anos em 2023, calculada no arquivo, é de **6,41%**. O mesmo boletim (Tabela 1) informa 6,41%.

**Prévia dos indicadores na cidade.** É uma conta direta no arquivo, para conferir a ordem de grandeza. Os valores oficiais saem das views da Fase 7.

| Ano  | Nascimentos | Mães 10–14 | Mães 15–19 | Proporção 10–19 |
| ---- | ----------- | ---------- | ---------- | --------------- |
| 2017 | 18.490      | 68         | 2.120      | 11,83%          |
| 2018 | 17.579      | 67         | 1.703      | 10,07%          |
| 2019 | 16.520      | 53         | 1.576      | 9,86%           |
| 2020 | 15.687      | 46         | 1.417      | 9,33%           |
| 2021 | 14.153      | 39         | 1.087      | 7,96%           |
| 2022 | 13.679      | 33         | 909        | 6,89%           |
| 2023 | 13.663      | 24         | 852        | 6,41%           |
| 2024 | 12.850      | 26         | 740        | 5,96%           |

- **Tendência:** a proporção cai pela metade no período.
- **Taxa de fecundidade de 15–19 no triênio 2021–2023:** são 2.848 nascimentos, uma média de 949 por ano. Sobre as 37.105 mulheres de 15–19 do Censo 2022, isso dá cerca de **25,6 por 1.000**. A prévia usa a média anual do triênio. A definição final fica para a etapa 32.

**Qualidade das variáveis:**

- **preenchimento:** `IDADEMAE`, `ESCMAE2010`, `RACACORMAE`, `CONSULTAS`, `CONSPRENAT`, `SEMAGESTAC`, `PESO` e `PARTO` passam de 99% em todos os anos;
- **códigos:** todos os encontrados constam do dicionário oficial (12/2019). O que vale como "ignorado" em cada variável foi conferido no dicionário e nos arquivos do TabNet. A regra de conversão para ausente está em `tratamento.md`;
- **idade da mãe:** `IDADEMAE` bate com a idade calculada por `DTNASCMAE` em 99,98% dos registros;
- **escolaridade:** `SERIESCMAE` vem vazia em cerca de 35% dos registros. Isso é esperado, porque a série não se aplica a quem não tem escolaridade nem a quem tem curso superior. Nos níveis com série, ela falta em só 0,2%;
- **valores implausíveis:** 7 pesos ao nascer, como 100 g e 225 g com 35 semanas. O peso não entra nos indicadores;
- **`CONSPRENAT` vazio:** os 252 casos têm `CONSULTAS = 1` (nenhuma consulta), ou seja, o vazio quer dizer zero.

**O problema crítico: o bairro.** Os arquivos públicos não trazem `CODBAIRES` nem nenhum outro campo de endereço. O único dado territorial é o município. Sem o bairro não há análise por bairro nem por região do OP. Isso está em aberto em `decisoes.md` ("Fonte do bairro de residência"):

- o pedido à SMS foi enviado pelo GAT05 em 2026-10-17;
- até a resposta, os nascimentos entram no registro "Não informado".

## Território

- **Bairros oficiais:** 94 bairros (shapefile do ObservaPOA, Lei dos Bairros de 2016), no sistema TM-POA (`EPSG:10665`).
- **Regiões do OP:** 17 regiões.
- **Bairro → região:**
  - os dois mapas não têm bordas idênticas, então cada bairro foi para a região onde está a maior parte da sua área;
  - a menor fatia é a do Sarandi, com 97,8% na região Norte;
  - a regra foi confirmada pelo Pedro em 2026-10-18 (`tratamento.md`).
- **Nomes:** cada fonte escreve os nomes de um jeito. Com a normalização (`etl/normalizacao.py`), os 94 nomes casam entre o shapefile, o ObservaPOA e o Censo.

## Censo 2022

- **Correspondência com os bairros oficiais:**
  - **nome:** os 94 casam;
  - **população:** igual à do ObservaPOA bairro a bairro (1.332.845 no total);
  - **desenho:** 99,6% de sobreposição mediana.

  Por isso a tabela de setores censitários saiu do modelo (decisão de 2026-10-18).

- **Código:** o do IBGE é diferente do código oficial. A tabela `bairro` guarda os dois.
- **Variáveis por bairro:**
  - mulheres de 15–19 anos, que são o denominador da taxa;
  - alfabetização por idade;
  - renda média e mediana do responsável pelo domicílio (2022);
  - características do domicílio;
  - entorno: moradores em face de quadra sem pavimentação, bueiro, iluminação ou calçada.
- **Valores suprimidos:** nenhum nos 94 bairros de Porto Alegre.
- **Favelas:** os agregados por bairro não as marcam, mas os setores sim. Somando os setores de favela por bairro, são 175.519 pessoas (13,17% da cidade) em 38 bairros. A soma de todos os setores bate com a população publicada nos 94 bairros.
- **O que não existe por bairro:**
  - nível de instrução. A escolaridade do bairro será medida pela alfabetização de 15 anos ou mais (decisão de 2026-10-18);
  - rendimento por sexo. A razão de rendimento entre homens e mulheres saiu do escopo (decisão de 2026-10-18).

## Período

- **Fim em 2024:** confirmado. O `DNRS2024` está entre os dados consolidados do DATASUS.
- **Início em 2017:** ainda em aberto. Os dados do SINASC existem para 2017, mas a justificativa do início (primeiro ano com a codificação nova de bairros) depende da fonte do bairro.

## Pendências

1. **Fonte do bairro:** em 2026-11-23 o Pedro informou que a SMS não vai fornecer o dado. O trabalho segue pela opção F (`decisoes.md`), validada na seção abaixo.
2. **Atraso escolar:** resolvido em 2026-10-19, pela distorção idade-série do INEP (`decisoes.md`).
3. **Pesos implausíveis:** resolvido em 2026-10-19: os 7 são mantidos. O `CONSPRENAT` vazio foi resolvido no mesmo dia: vira 0 (`decisoes.md`).
4. **Taxa do triênio:** resolvido em 2026-10-19: média anual dos nascimentos de 2021–2023 sobre a população de 2022, como na prévia (`decisoes.md`).

## Opção F: validação por município (etapa 40)

Feita em 2026-11-23 com `etl/validacao/explorar_municipios.py`, depois da escolha da opção F (`decisoes.md`). A pergunta era se as fontes sustentam a comparação de Porto Alegre com os outros municípios do RS. Não mexeu no banco. Os detalhes dos arquivos estão em `dados.md`, e as origens em `FONTES.md`.

### Resumo

| Pergunta | Resposta |
|---|---|
| O SINASC tem os nascimentos de todos os municípios do RS? | Sim. Os `DNRS` são por residência: são 1.025.303 nascimentos de 2017 a 2024, e todos os 497 municípios têm nascimentos no triênio 2021–2023. |
| O município do SINASC casa com o do IBGE? | Sim, 100%, pelos 6 primeiros dígitos do código. Não é preciso casar nomes. |
| O Censo 2022 tem os indicadores sociais por município? | Sim. O IBGE publica os mesmos 17 temas dos bairros por município, com as mesmas variáveis, inclusive a renda mediana. Nenhum valor vem marcado. |
| Os números de POA por município batem com os do banco? | Sim, idênticos: população, mulheres de 15–19, favelas, alfabetização e entorno. A taxa de POA continua 25,59 por mil. |
| Existe a regionalização escolhida? | Sim. A região imediata e a concentração urbana vêm no próprio arquivo básico por município. Há malha oficial dos municípios e das regiões. |
| Algum problema? | Dois arquivos do download de 2026-10-18 foram republicados com outro nome. A malha traz as duas lagoas como se fossem municípios. |

### Prévia dos indicadores

Calculada em Python, direto dos arquivos. As views vão refazer a conta no banco.

**Proporção de nascidos de mães de 10–19 anos (%):**

| Ano | Porto Alegre | Concentração urbana sem POA (28 municípios) | Resto do RS |
|---|---|---|---|
| 2017 | 11,83 | 13,00 | 12,97 |
| 2018 | 10,07 | 12,47 | 12,13 |
| 2019 | 9,86 | 11,40 | 11,22 |
| 2020 | 9,33 | 10,36 | 10,59 |
| 2021 | 7,96 | 9,29 | 9,98 |
| 2022 | 6,89 | 8,52 | 8,99 |
| 2023 | 6,41 | 8,42 | 8,89 |
| 2024 | 5,96 | 7,58 | 8,17 |

Os três grupos caem no período, e Porto Alegre fica abaixo dos outros dois em todos os anos.

**Triênio 2021–2023:**

- **Taxa de fecundidade de 15–19 anos:** 25,59 por mil em POA e 32,48 por mil no RS.
- **Municípios com 300 ou mais nascimentos:** são 166. Eles têm 89,0% dos nascimentos e 87,7% da população do RS.
- **Variação entre esses 166:**
  - a proporção vai de 4,1% (Ivoti) a 23,5% (Redentora);
  - a taxa vai de 13,6 a 100,5 por mil;
  - POA, com 7,09%, é a 33ª menor.
- **Correlação com a proporção de 10–19** (Pearson / Spearman, nos 166):

| Eixo social | Correlação |
|---|---|
| Renda mediana do responsável | −0,66 / −0,68 |
| Renda média do responsável | −0,57 / −0,58 |
| Alfabetização de 15+ | −0,67 / −0,71 |
| População em favelas (%) | −0,04 / −0,05 |
| Moradores em face sem pavimentação (%) | +0,40 / +0,47 |

- **Renda e alfabetização:** são as relações mais fortes. Quanto menor a renda e a alfabetização do município, maior a proporção de mães adolescentes.
- **Favelas:** quase não se relacionam com a proporção, porque só 53 municípios têm favela. Por bairro, em POA, o eixo fazia sentido; entre municípios, ele mede outra coisa.

### Pendências da etapa 40

1. **Versões republicadas do Censo:** trocar para o dicionário de 2026-11-13 e o `caracteristicas_domicilio1` de 2026-10-21. Em aberto em `decisoes.md`.
2. **Eixo das favelas entre municípios:** manter na correlação ou só como dado descritivo. Em aberto em `decisoes.md`.

