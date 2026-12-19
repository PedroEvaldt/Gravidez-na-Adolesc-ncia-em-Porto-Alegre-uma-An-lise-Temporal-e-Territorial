# Roteiro

**Projeto:** Gravidez na Adolescência em Porto Alegre: uma Análise Temporal e Territorial
**Execução:** Claude Code, com as decisões tomadas pelo Pedro Evaldt

Marque `[x]` ao concluir cada etapa. As decisões do projeto estão em `docs/decisoes.md`, e o que se sabe de cada arquivo está em `docs/dados.md`.

## Como trabalhamos

Uma etapa por vez, sempre neste ciclo:

1. **Claude** escreve o código da etapa, roda e confere o resultado.
2. **Claude** monta os testes, quando a etapa pede, e roda a suíte inteira.
3. Se aparecer uma dúvida sobre o rumo dos dados (escopo, tratamento, modelo), **Claude** para e pergunta. A decisão é discutida e tomada pelo **Pedro**.
4. **Claude** registra em `docs/` o que a etapa descobriu ou decidiu.
5. A caixa é marcada e as mudanças são commitadas.
6. Ao fim de cada fase, **Claude** explica de forma simples e didática o que o código faz e para que serve.

Regras para todo script:
- ler de `data/raw` e nunca alterar o dado bruto;
- rodar de novo do zero com o mesmo resultado;
- montar os caminhos com `pathlib`.

## Situação atual

Os arquivos públicos do SINASC não têm bairro, e em 2026-11-23 o Pedro informou que a SMS não vai fornecê-lo. No mesmo dia ele escolheu a **opção F** (`decisoes.md`, "Decididas em 2026-11-23"): Porto Alegre continua no centro, e os municípios do RS servem de comparação. A Fase 8 foi cancelada, e o trabalho segue pela Fase 10.

---

## Fase 0 — Exploração inicial do SINASC

- [x] 0. Baixar o RS de 2017 a 2024, filtrar Porto Alegre, conferir volume e completude, confirmar que 2024 é definitivo e examinar o `CODBAIRES`. Resultado: a coluna não existe nos arquivos públicos. Detalhes em `dados.md`.

## Fase 1 — Arrumação e ambiente

- [x] 1. **Dependências e `.gitignore`**
  - declarar no `pyproject.toml` o que os scripts usam (`pandas`, `dbfread`, `pyreaddbc`), e o `pytest` como dependência de desenvolvimento;
  - apagar o `main.py` gerado pelo `uv init`;
  - acrescentar `.venv/` ao `.gitignore` e conferir se `claude/` devia ser `.claude/`;
  - commitar a mudança dos PDFs para `docs/apresentacao/`.
  - **Pronto quando:** `uv sync` instala tudo, e o `git status` está limpo.
- [x] 2. **Corrigir o `baixar_sinasc.py`**
  - criar a pasta de destino certa: hoje o script cria `data/raw`, e não `data/raw/sinasc`;
  - não deixar arquivo pela metade quando o download cair;
  - só baixar dentro de `if __name__ == "__main__":`.
  - **Pronto quando:** baixar para uma pasta vazia gera os 8 arquivos com os mesmos hashes de `FONTES.md`.
- [x] 3. **Docker Compose**
  - `docker-compose.yml` com a imagem `postgis/postgis` em versão fixa, um volume nomeado, `sql/ddl` montado em `/docker-entrypoint-initdb.d` e a senha lida do `.env`;
  - `.env.example` versionado e `.env` local.
  - **Pronto quando:** `docker compose up -d` sobe o banco, e `SELECT postgis_full_version();` responde.
  - **2026-10-18:** feito com `postgis/postgis:18-3.6` (Postgres 18.6, PostGIS 3.6.4) na porta 5435, porque a 5432 estava ocupada na máquina do Pedro. Montar `sql/ddl` substitui o script da imagem que criaria o PostGIS, então foi preciso criar o `00_extensoes.sql`. Testados: a persistência depois de `down`/`up` e o reset com `down -v`.
- [x] 4. **Conexão do Python com o banco**
  - escolher o driver. Sugestão: `psycopg` 3 com SQLAlchemy e GeoAlchemy2, que o geopandas usa para gravar geometria;
  - criar um módulo em `etl/` com uma função que lê o `.env` e devolve a conexão.
  - **Pronto quando:** um teste marcado `banco` conecta e roda `SELECT 1`.
  - **2026-10-18:** `etl/banco.py` (`psycopg` 3, SQLAlchemy e `python-dotenv`). O GeoAlchemy2 fica para a carga do território (etapa 23). Os testes estão em `tests/test_banco.py`, e os que precisam do banco são pulados se ele estiver desligado.

## Fase 2 — Território

Os mapas ficam na página do ObservaPOA (`prefeitura.poa.br/smpae/observapoa/mapas`), com os shapefiles hospedados no Google Drive. O download é feito por `etl/validacao/baixar_observapoa.py`, e a exploração por `etl/validacao/explorar_territorio.py`.

- [x] 5. **Bairros oficiais:** baixar o shapefile e explorar com geopandas: número de polígonos (o esperado é 94), colunas, sistema de coordenadas e nomes.
  - **2026-10-18:** são 94 bairros em 128 polígonos, no sistema TM-POA (`EPSG:10665`). O zip fica guardado como veio (`bairros_vigentes.zip`), sem extrair.
- [x] 6. **Regiões do OP:** baixar e explorar (o esperado é 17).
  - **2026-10-18:** são 17 regiões em 50 polígonos (`rop.zip`).
- [x] 7. **Bairro → região:** descobrir a região de cada bairro, por uma tabela se existir ou por junção espacial. Conferir se algum bairro cai em mais de uma região.
  - **2026-10-18:** feito por interseção de áreas. Cada bairro vai para a região onde está a maior parte da sua área. O único caso relevante é o Sarandi (97,8% na Norte). A regra está em `tratamento.md`.
- [x] 8. **Normalização de nomes:** escrever uma função que normaliza nomes de bairro (acentos, maiúsculas, espaços), num módulo reaproveitável de `etl/`. Vai ser a primeira função com testes.
  - **2026-10-18:** `etl/normalizacao.py`, testada em `tests/test_normalizacao.py`. Os 94 nomes do CSV de população casam com os do shapefile.

## Fase 3 — Censo 2022 e ObservaPOA

O Censo fica em `ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/`.

- [x] 9. **Baixar por script** o dicionário (o `.xlsx` na raiz da pasta) e os CSVs de `Agregados_por_Bairro_csv/`, para `data/raw/ibge_censo2022/`.
  - **2026-10-18:** `etl/validacao/baixar_censo.py` baixou o dicionário e os 13 temas por bairro (27 MB, zips guardados como vieram). Depois, na etapa 10, entraram a malha de bairros do IBGE e a renda, que fica numa pasta própria do FTP.
- [x] 10. **Explorar os agregados por bairro de Porto Alegre:** quais variáveis existem (mulheres de 15–19, alfabetização e escolaridade, renda, favelas) e como vêm os valores suprimidos por sigilo.
  - **2026-10-18:** feito por `etl/validacao/explorar_censo.py`.
    - **Disponíveis:** mulheres de 15–19 (`V01023`), alfabetização e renda média e mediana do responsável.
    - **Não existem por bairro:** nível de instrução e favelas. A escolaridade do bairro será medida pela alfabetização de 15 anos ou mais (`decisoes.md`).
    - **Valores marcados:** nenhum em Porto Alegre.
- [x] 11. **Comparar os bairros do Censo com os 94 oficiais**, usando a função da etapa 8. Se baterem, a tabela `setor_censitario` sai do modelo.
  - **2026-10-18:** bateram no nome (94 de 94), na população (igual à do ObservaPOA) e no desenho (99,6% de sobreposição mediana). O código do IBGE é diferente do oficial. A saída de `setor_censitario` foi confirmada pelo Pedro (`decisoes.md`).
- [x] 12. ~~**Só se a etapa 11 não fechar:** baixar os setores de 2022 (shapefile do ObservaPOA e `Agregados_por_Setor_csv/`) e planejar a agregação por bairro.~~
  - **2026-10-18:** dispensada. A etapa 11 fechou, e o Pedro confirmou a saída dos setores (`decisoes.md`).
- [x] 13. **ObservaPOA:** baixar a população por bairro do Censo 2022 e procurar a renda por bairro, verificando de que ano ela é. Casar os nomes com os bairros oficiais.
  - **2026-10-18:** a população por bairro foi baixada, e os 94 nomes casam. A renda por bairro do Censo 2022 foi encontrada no próprio IBGE (etapa 10), com média e mediana. O Pedro confirmou o IBGE como fonte dos dados por bairro (`decisoes.md`).

## Fase 4 — Fechamento da validação

- [x] 14. **Dicionário do SINASC:**
  - obter o dicionário oficial;
  - confirmar os códigos de `ESCMAE2010`, `CONSULTAS`, `RACACORMAE` e `PARTO`, e o que o 9 significa em cada um;
  - medir a completude de `PARTO`, `SERIESCMAE` e `DTNASCMAE`;
  - olhar os valores extremos de `PESO` e `CONSPRENAT`.
  - **2026-10-18:** feito por `etl/validacao/explorar_dicionario_sinasc.py`, com o dicionário de 12/2019 e os `.cnv` do TabNet.
    - Todos os códigos encontrados são válidos.
    - O `RACACORMAE` não tem código de ignorado.
    - `SERIESCMAE` vem vazia em 35% dos registros porque não se aplica a quem não tem escolaridade nem a quem tem superior.
    - Há 7 pesos implausíveis.
    - As regras de ignorado estão em `tratamento.md`.
- [x] 15. **`validacao.md` e período:** o Claude redige o `validacao.md` e o Pedro revisa. O período fica fixado em `decisoes.md`.
  - **2026-10-18:** o rascunho do `validacao.md` está pronto e aguarda a revisão do Pedro. A proporção de 2023 calculada no arquivo (6,41%) bate com o boletim da SMS. O fim do período (2024) está confirmado, e o início depende da resposta da SMS.
  - **2026-10-19:** o Pedro revisou e aprovou o `validacao.md`. O início do período continua em aberto em `decisoes.md` ("Limites do período") até a resposta da SMS, que é tratada na Fase 8.

## Fase 5 — Modelagem

- [x] 16. Listar entidades e atributos: o Pedro propõe e o Claude questiona.
  - **2026-10-18:** antes da lista, quatro decisões de escopo e de modelo foram confirmadas pelo Pedro (`decisoes.md`): favelas e entorno entram, a razão de rendimento por sexo sai, o Censo fica no formato longo, e faixa etária e atraso escolar são calculados nas views.
  - **2026-10-18:** a lista está em `modelo.md` e aguarda a aprovação do Pedro.
  - **2026-10-19:** o Pedro aprovou a lista do `modelo.md`.
- [x] 17. Montar o DER conceitual, como figura para o artigo.
  - **2026-10-19:** a figura está em `docs/figuras/der_conceitual.png` (e `.svg`), na notação de Heuser, gerada por `docs/figuras/gerar_der.py`. A leitura e as diferenças para o modelo lógico estão em `modelo.md`.
- [x] 18. Montar o modelo lógico em 3FN, com chaves, FKs e índices.
  - **2026-10-19:** antes do modelo, duas decisões confirmadas pelo Pedro (`decisoes.md`): geometrias em `EPSG:31982` e só o número de consultas (o `CONSULTAS` é a faixa do `CONSPRENAT` em 100% dos registros e feria a 3FN).
  - **2026-10-19:** o modelo lógico está em `modelo.md`, com os `CHECK`, as FKs, os índices e a justificativa da 3FN. As restrições menos comuns foram testadas no banco. Aguarda a aprovação do Pedro, e a decisão de onde gravar os valores fixos, antes do `sql/ddl`.
  - **2026-10-19:** o Pedro aprovou o modelo lógico e decidiu que os valores fixos (o "Não informado", os domínios e as faixas) são gravados pelo próprio `sql/ddl` (`decisoes.md`).
- [x] 19. Escrever `sql/ddl/01_territorio.sql` e ver o esquema subir limpo no container.
  - **2026-10-19:** o arquivo cria `regiao_op` e `bairro` e grava o "Não informado". O esquema subiu limpo no container (`docker compose down -v` e `up`). Os testes ficam em `tests/test_ddl.py` e rodam num banco temporário (`teste_ddl`), criado do zero por `criar_esquema` (`etl/banco.py`), que o comando de reconstrução da etapa 29 vai reaproveitar.
- [x] 20. Escrever `sql/ddl/02_dominios.sql`.
  - **2026-10-19:** cria e grava os 3 domínios e as 2 faixas. Os testes conferem os valores, que cada idade de 10 a 65 e cada número de consultas de 0 a 98 cai em uma faixa só, e que uma faixa sobreposta ou invertida é recusada.
- [x] 21. Escrever `sql/ddl/03_nascimento.sql`, com a FK para `bairro`, que aponta para o "Não informado" quando não há bairro.
  - **2026-10-19:** os testes conferem que um nascimento sem bairro vai para o 0, que o `ano` sai da data e não pode ser gravado à mão, que `(ano, contador)` não se repete, que cada código de ignorado é recusado e que os extremos reais de POA são aceitos.
  - **Para a etapa 26:** o `id_nascimento` é numerado pelo banco na ordem de inserção. A carga deve inserir em ordem de `(ano, contador)`, para o banco reconstruído sair igual.
- [x] 22. Escrever `sql/ddl/04_indicadores.sql`, para os indicadores do Censo por bairro (IBGE).
  - **2026-10-19:** cria `variavel_censo` e `censo_bairro`. Os tamanhos foram conferidos nos 17 temas: o maior código tem 6 caracteres (o `FCU_V0001` tem 9) e o maior tema, 26. O banco do container sobe com as 10 tabelas e as 7 FKs do modelo lógico, e a suíte tem 62 testes passando.

## Fase 6 — ETL

- [x] 23. Carregar o território: regiões e bairros com geometria. O registro "Não informado" já vem do `sql/ddl` (`decisoes.md`, 2026-10-19).
  - **2026-10-19:** `etl/territorio.py` (`uv run python -m etl.territorio`). Une as partes, converte para `EPSG:31982`, escolhe a região pela maior área e casa o código do IBGE pelo nome. O resultado é igual ao da validação: 17 regiões, 94 bairros, 471,91 km², Sarandi na Norte e a mesma contagem de bairros por região da etapa 7. Rodar duas vezes deu o mesmo conteúdo.
  - O GeoAlchemy2 previsto na etapa 4 não foi preciso: a geometria vai em WKB, como parâmetro comum do `INSERT`.
  - O espaço duplo de `VILA  ASSUNÇÃO` é tirado na carga (`tratamento.md`).
- [x] 24. Conferir os domínios e as faixas, que o `sql/ddl` já grava (`decisoes.md`, 2026-10-19).
  - **2026-10-19:** o banco do container tem os mesmos valores que `test_dominios_vem_gravados` confere num banco novo. Eles cobrem todos os códigos válidos que aparecem no SINASC de POA (`dados.md`, etapa 14), e as faixas de consultas têm os códigos e os limites do `CONSULTAS`. Um código fora do domínio é recusado pela FK na carga (etapa 26).
- [x] 25. SINASC: escrever as funções de transformação da carga (código de ignorado → ausente) e definir a regra do atraso escolar, escrita em SQL numa view. A faixa etária e a faixa de consultas também são calculadas em view, e o `CONSPRENAT` vazio vira 0 (`decisoes.md`, 2026-10-18 e 2026-10-19).
  - **2026-10-19:** as funções estão em `etl/sinasc.py`, testadas em `tests/test_sinasc.py`. Aplicadas aos 122.621 nascimentos, deram os mesmos números de ausentes do `dados.md`, e todos os valores cabem nos `CHECK` do banco.
  - **2026-10-19:** o Pedro decidiu o atraso escolar pela distorção idade-série do INEP e manteve os pesos implausíveis (`decisoes.md`).
  - **2026-10-19:** a view `vw_nascimento` (`sql/views/01_vw_nascimento.sql`) calcula a faixa etária, a faixa de consultas e o atraso. Os testes de `tests/test_views.py` comparam com casos feitos à mão. As views são criadas por `uv run python -m etl.banco`, porque o Docker só roda o `sql/ddl` ao subir.
  - Na junção com as faixas, o `<@` exige `integer`, e as colunas são `smallint`: a view converte com `::int`. O teste da etapa 20 não pegou isso porque usava números `integer`.
- [x] 26. SINASC: carregar 2017–2024, com todos os nascimentos em "Não informado" até a resposta da SMS, inserindo em ordem de `(ano, contador)` (ver a nota da etapa 21).
  - **2026-10-19:** `etl/sinasc.py` (`uv run python -m etl.sinasc`, cerca de 40 s). A leitura do `.dbc` saiu de `etl/validacao/explorar_sinasc.py` para cá, e os scripts de exploração passaram a importá-la. A gravação usa `COPY` numa tabela temporária e um `INSERT ... ON CONFLICT`, que atualiza quem já existe sem mexer no `id_bairro`.
  - **Conferência:** os 122.621 nascimentos batem com o total de cada ano do `dados.md`. Em 2023 são 13.663 nascimentos e 6,41% de mães de 10–19, como no boletim da SMS. O atraso escolar pela view dá 64,4%, igual à conta feita em Python. Duas cargas seguidas deram o mesmo conteúdo, e o `id_nascimento` segue a ordem de `(ano, contador)`.
- [x] 27. Censo: carregar por bairro (os temas, a renda e o entorno) e a população em favelas somada dos setores, com os valores marcados (`X` ou `.`) virando `NULL` e os decimais com vírgula ou com ponto. O tema vem do nome do arquivo, e o de `entorno_domicílios` precisa perder o acento; 9 códigos vêm em minúsculas (`v0001`) e são gravados em maiúsculas.
  - **2026-10-19:** `etl/censo.py` (`uv run python -m etl.censo`, cerca de 10 s). Grava 3.512 variáveis (as 3.511 dos 17 temas e a das favelas) e 330.128 valores, um por bairro e variável. As descrições vêm dos dicionários do IBGE, que cobrem os 3.511 códigos sem repetição. Os valores vão por `COPY` como texto, para o `numeric` não passar por `float`.
  - **Conferência:** nenhum valor `NULL`, como o `dados.md` previa. População de 1.332.845, 37.105 mulheres de 15–19, 175.519 pessoas em favelas em 38 bairros (Serraria com 70,3%), 98,26% de alfabetização de 15+ e 10,93% de moradores em face sem pavimentação, todos iguais aos da exploração. Duas cargas seguidas deram o mesmo conteúdo.
- [x] 28. ~~ObservaPOA: carregar os indicadores por bairro.~~
  - **2026-10-18:** dispensada. Os dados por bairro vêm do IBGE, e o ObservaPOA fornece só os mapas, carregados na etapa 23 (`decisoes.md`).
- [x] 29. Criar um comando único, em Python, que reconstrói o banco do zero.
  - **2026-10-19:** `uv run python -m etl.reconstruir` (`etl/reconstruir.py`), em cerca de 55 s. Apaga e cria de novo o banco (`recriar_banco`, em `etl/banco.py`), aplica o `sql/ddl`, carrega território, SINASC e Censo, nessa ordem, e cria as views. Os testes usam a mesma função para montar os bancos temporários.
  - **Conferência:** o conteúdo de cada tabela e da `vw_nascimento` (comparado por um hash de todas as linhas) foi o mesmo no banco carregado etapa por etapa e em duas reconstruções seguidas.
- [x] 30. **Checagens de qualidade:**
  - total por ano contra a referência (14.149 em 2021);
  - nenhuma FK órfã;
  - população do Censo igual à do CSV do ObservaPOA em cada bairro (na etapa 11, as duas eram idênticas);
  - soma da população dos setores igual à publicada em cada bairro.
  - **2026-10-19:** as quatro checagens estão em `tests/test_qualidade.py` e passam. Elas rodam no banco do projeto já carregado, e são puladas se ele estiver vazio ou se faltar o dado bruto. Entraram mais três:
    - os totais de 2023 do boletim da SMS (13.663 nascimentos e 6,41% de mães de 10–19), além dos 14.149 de 2021, com tolerância de 0,1% para os 4 registros a mais do arquivo;
    - as 7 FKs do modelo lógico existem e estão validadas, além de não terem órfãs;
    - o Censo está completo: cada um dos 94 bairros tem um valor para cada uma das 3.512 variáveis.

## Fase 7 — Views que já funcionam sem o bairro

- [x] 31. View da proporção de nascidos vivos de mães de 10–19 anos, por ano, na cidade (2017–2024).
  - **2026-10-19:** `vw_proporcao_cidade` (`sql/views/02_vw_proporcao_cidade.sql`), com as contagens e as proporções de 10–19, 10–14 e 15–19. O denominador inclui a idade ignorada, como faz a SMS. Testada com um caso feito à mão e com os números reais: 6,41% em 2023, como no boletim da SMS.
  - **Resultado:** a proporção cai de 11,83% em 2017 para 5,96% em 2024, quase à metade.
- [x] 32. View da taxa de fecundidade de 15–19 anos na cidade, no triênio 2021–2023.
  - **2026-10-19:** o Pedro confirmou a média anual dos nascimentos do triênio (`decisoes.md`). A view é `vw_taxa_fecundidade_cidade` (`sql/views/03_vw_taxa_fecundidade_cidade.sql`), testada com um caso feito à mão e com os números reais: **25,59 por mil** (2.848 nascimentos em 3 anos sobre 37.105 mulheres), igual à prévia do `validacao.md`.
- [x] 32a. View dos eixos sociais por bairro, do Censo 2022 (etapa acrescentada em 2026-10-20, a pedido do Pedro).
  - **2026-10-20:** `vw_indicadores_bairro` (`sql/views/04_vw_indicadores_bairro.sql`): uma linha por bairro oficial, com a região, a população, as mulheres de 15–19, a renda média e mediana do responsável, a alfabetização de 15+, a população em favelas e os quatro itens do entorno, em contagem e em %. Vai ser juntada aos nascimentos por bairro na etapa 36.
  - **Conferência:** um caso feito à mão e os números reais do `dados.md`: alfabetização de 93,26% a 99,83%, renda mediana de R$ 1.212 a R$ 15.000, Serraria com 70,3% em favelas e os máximos do entorno. Somando as contagens, a view recompõe os percentuais da cidade (98,26% de alfabetização, 10,93% sem pavimentação e 13,17% em favelas).
- [x] 32b. View do atraso escolar das mães de 10–19 anos, por ano, na cidade (etapa acrescentada em 2026-10-20, a pedido do Pedro).
  - **2026-10-20:** `vw_atraso_escolar_cidade` (`sql/views/05_vw_atraso_escolar_cidade.sql`), com as contagens e a proporção em atraso para 10–19, 10–14 e 15–19. O denominador são as mães com o atraso conhecido, e as sem informação vão numa coluna à parte. Testada com um caso feito à mão e com os totais da etapa 25 (6.915 em atraso de 10.733 mães com informação).
  - **Resultado:** o atraso das mães de 10–19 cai de 67,39% em 2017 para 51,11% em 2024. Na faixa de 10–14 são de 24 a 68 mães por ano, e a proporção oscila de 0% a 36,76%: esse número só serve somado em vários anos.

## Fase 8 — Quando chegar o dado da SMS (cancelada)

**Cancelada em 2026-11-23:** a SMS não vai fornecer o bairro dos nascimentos. O trabalho segue pela Fase 10.

- [ ] 33. Explorar o arquivo recebido: formato, códigos de bairro e completude.
- [ ] 34. Montar a tabela que traduz o código da SMS para o bairro oficial.
- [ ] 35. Ligar os nascimentos aos bairros e refazer as checagens.
- [ ] 36. Criar as views por região do OP (série temporal) e por bairro (triênio 2021–2023).

## Fase 9 — Fechamento

- [x] 37. **CNES, se der tempo:** baixar os estabelecimentos de Porto Alegre e associar cada um a um bairro. Há duas fontes possíveis: a base completa do site do CNES, que costuma trazer bairro, CEP e coordenadas, e os arquivos mensais `STRS{aamm}` do PySUS.
  - **2026-10-20:** feita com a base completa de 2026-09 (`etl/validacao/baixar_cnes.py`), porque os arquivos `STRS` não trazem o nome do estabelecimento. A exploração (`etl/validacao/explorar_cnes.py`) está em `dados.md`.
  - **2026-10-20:** duas decisões do Pedro (`decisoes.md`). O bairro do estabelecimento vem do texto do CNES, com as coordenadas de reserva, porque as duas fontes erram. E os 3 códigos citados que não existem no CNES (98 nascimentos) viram `NULL`.
  - **2026-10-20:** `sql/ddl/05_estabelecimento.sql` cria a tabela e a FK do nascimento, e `etl/cnes.py` (`uv run python -m etl.cnes`) carrega os 157 estabelecimentos, 25 com bairro em POA. O CNES passou a ser carregado antes do SINASC, por causa da FK, e o `etl.reconstruir` lê o SINASC uma vez só para as duas cargas.
  - **Conferência:** duas reconstruções seguidas deram o mesmo conteúdo, e `tests/test_qualidade.py` confere os 157 estabelecimentos, os 918 nascimentos sem estabelecimento e o bairro do Moinhos de Vento e da Santa Casa.
- [x] 38. Revisar o `tratamento.md`, que vira a seção de tratamento de dados do artigo.
  - **2026-10-20:** revisado. Entraram a visão geral da carga, a seleção dos registros, as variáveis que ficaram de fora, a data e a chave natural, os nascimentos sem bairro, as faixas, as escolhas de cálculo dos indicadores e um quadro das conferências. Saíram a regra da `ESCMAEAGR1`, que não é carregada, e os textos que ainda diziam "será decidido". Os números novos foram conferidos no banco.
  - **Depois da Fase 8:** acrescentar como o código de bairro da SMS foi traduzido e atualizar "Nascimentos sem bairro".
- [x] 39. **Pitch dos resultados parciais** (etapa acrescentada em 2026-11-23, a pedido do Pedro): motivação, objetivo, metodologia, tecnologias e resultados parciais, em PDF 16:9.
  - **2026-11-23:** `docs/apresentacao/pitch/gerar_pitch.py` lê as views e as tabelas do banco, desenha os gráficos e os mapas em SVG (os contornos saem do PostGIS por `ST_AsSVG`) e imprime o PDF com um navegador Chromium. São 12 slides, e o texto fica em `modelo.html`. O script para se 2023 deixar de bater com o boletim da SMS.
  - **2026-11-23:** refeito para a opção F (etapa 45): 13 slides, com a comparação com o RS, o mapa dos municípios e o perfil das mães.
  - **2026-11-23:** revisado a pedido do Pedro: 12 slides. Saíram o "(líder)" da capa, os nomes das views nos slides e o slide de mudança de rota e próximos passos (a mudança agora é falada no slide 3). O slide 7 trocou a lista de conferências pelo que o banco permite cruzar. As palavras cortadas vinham da fonte: a Inter do Google Fonts é variável, e o Chromium a embute como Type 3, que alguns leitores de PDF recortam. O modelo passou a usar a Inter estática, o DER entra em PNG, e o gerador avisa se o PDF sair com fonte Type 3.

## Fase 10 — Porto Alegre no centro, municípios do RS como comparação (opção F)

Decidida em 2026-11-23 (`decisoes.md`). Os números de Porto Alegre já conferidos têm de continuar idênticos em todas as etapas.

- [x] 40. **Validação das fontes por município**, sem mexer no banco:
  - de onde vem cada variável do Censo por município (população, mulheres de 15–19, alfabetização, renda média e mediana, favelas e entorno). As contagens podem ser somadas dos setores, mas a renda mediana precisa vir publicada;
  - a malha municipal do IBGE;
  - por que o Censo tem 498 municípios no RS e o SINASC, 497 no triênio;
  - conferir se todo `CODMUNRES` do SINASC casa com um código do IBGE pelos 6 primeiros dígitos.
  - **2026-11-23:** feita por `etl/validacao/explorar_municipios.py`. O relatório está em `validacao.md`.
    - O IBGE publica os mesmos 17 temas por município, inclusive a renda mediana, sem valor marcado. Os números de POA são idênticos aos do banco.
    - São 497 municípios no Censo e no SINASC. O "498" vinha de setores com `CD_MUN = "."`.
    - O SINASC casa 100% pelos 6 dígitos.
    - A regionalização vem no próprio arquivo básico.
  - **Inesperado:**
    - o IBGE republicou dois arquivos com outro nome, e a reconstrução numa máquina limpa falharia;
    - a malha traz as lagoas Mirim e dos Patos como "municípios";
    - entre municípios, o eixo das favelas quase não se relaciona com a proporção.

    Os dois pontos que pedem decisão estão em aberto em `decisoes.md`.
- [x] 41. **Modelo:** DER conceitual e modelo lógico novos, com `municipio`, `regiao` e `censo_municipio`, para aprovação do Pedro.
  - **2026-11-23:** o Pedro autorizou fazer as etapas 41 a 45 direto ("pode continuar e fazer tudo"). O modelo está em `modelo.md` e aguarda a revisão dele.
    - Ganhou `municipio`, `regiao_imediata`, `concentracao_urbana` e `censo_municipio`: 15 tabelas e 14 FKs.
    - O bairro ficou ligado a Porto Alegre por uma coluna gerada, para o contexto de POA não ficar solto no DER.
    - O DER foi refeito por `docs/figuras/gerar_der.py`.
- [x] 42. **DDL:** o `nascimento` e o `estabelecimento` passam a apontar para o município, e o "Não informado" sai.
  - **2026-11-23:** `sql/ddl/01`, `03`, `04` e `05` reescritos. Um índice único sobre os 6 primeiros dígitos do código garante a ligação com o SINASC e o CNES. `tests/test_ddl.py` tem 59 testes.
- [x] 43. **ETL:** território (malha municipal e regiões), CNES (município do estabelecimento), SINASC (RS inteiro) e Censo por município.
  - **2026-11-23:** a reconstrução leva 125 s.
    - **Carga:** 497 municípios, 43 regiões imediatas, 14 concentrações urbanas, 711 estabelecimentos, 1.025.303 nascimentos e 1.745.464 valores do Censo por município, além dos 94 bairros e 330.128 valores por bairro.
    - **Censo:** a carga passou para as versões republicadas, com a lista de arquivos explícita.
    - **Idempotência:** rodar as cargas de novo, ou reconstruir do zero, deu o mesmo hash em todas as tabelas e views.
  - **Inesperado:**
    - no RS, 29 códigos de estabelecimento não existem no CNES, em 10.567 nascimentos. A regra de 2026-10-20 foi mantida, e a revisão ficou em aberto em `decisoes.md`;
    - o oeste do RS fica fora do fuso 22 da UTM (`tratamento.md`).
- [x] 44. **Views e testes:**
  - as views da cidade passam a filtrar POA;
  - entram as views de comparação (POA, concentração urbana e resto do RS), por município no triênio, de correlação e de perfil das mães de 10–19 de POA;
  - os números de POA ficam travados em teste.
  - **2026-11-23:**
    - **Views:** as 3 views da cidade passaram a filtrar POA, e entraram 5 novas (`vw_indicadores_municipio`, `vw_proporcao_grupo`, `vw_municipio_trienio`, `vw_correlacao_municipio` e `vw_perfil_maes_poa`).
    - **Testes:** a suíte passou de 166 para 200. Cada view da cidade tem um teste com um nascimento de outro município, que precisa ficar de fora, e cada view nova tem um caso feito à mão.
    - **Conferência:** os números de POA ficaram idênticos. A proporção por grupo e a correlação no banco são iguais às da validação em Python.
- [x] 45. **Documentação, artigo e pitch** atualizados para a opção F.
  - **2026-11-23:**
    - **`docs/`:** `modelo.md` (modelo, DER e DBML), `tratamento.md`, `dados.md`, `decisoes.md`, `CLAUDE.md` e `README.md` atualizados.
    - **Artigo:** reescrito para a opção F, com os resultados novos. Compila com pdfLaTeX, e a versão da Entrega 03 continua em `artigo.zip`.
    - **2026-11-29:** artigo de resultados parciais revisado a partir dos pareceres dos colegas sobre a Entrega 03 (`artigo/revisao_entrega03.md`): resumo de 17 para 10 linhas, de 12 para 10 páginas, subseção de limitações (Censo estático, nascidos vivos, correlação ecológica) e causas prováveis da diferença de 2021.
    - **Pitch:** 13 slides, com a série por grupo, o mapa dos municípios com a dispersão e a correlação, e o perfil das mães.
  - **Em aberto:** a revisão do modelo pelo Pedro, os estabelecimentos inexistentes no CNES e a justificativa do início do período (`decisoes.md`).
