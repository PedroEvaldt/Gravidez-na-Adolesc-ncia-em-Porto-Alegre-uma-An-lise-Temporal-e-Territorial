# Roteiro do vídeo: teleprompter

Vídeo de apresentação do relatório final (`relatorio/relatorio.pdf`), para os três integrantes, em cerca de 8 minutos e meio a 9 minutos.

Cada parte diz quem fala, o tempo aproximado e o que aparece na tela. As linhas são curtas para ler em voz alta, e os números estão arredondados para a fala. Todos foram conferidos no banco em 2026-12-19 e batem com o relatório.

## Divisão

| Parte | Quem | Assunto | Tempo |
|---|---|---|---|
| 1 a 3 | Pedro | Abertura, motivação e mudança de rota | 2:10 |
| 4 e 5 | Alexandre | Base de dados, modelo, ambiente e testes | 2:35 |
| 6 a 8 | Bruno | Funcionalidades e resultados | 2:35 |
| 9 | Alexandre | Contexto dos bairros | 0:25 |
| 10 | Pedro | Encerramento | 0:55 |

A divisão é uma sugestão: troquem as partes à vontade. Cada parte termina passando a palavra para a próxima pessoa.

## Antes de gravar

- **O que mostrar:** as indicações `[TELA: ...]` apontam as figuras e tabelas do relatório. As figuras também estão em PDF em `relatorio/figuras/`.
- **Gravação separada:** se cada um gravar a sua parte em separado, na Parte 1 o Pedro usa a versão entre parênteses.
- **Leitura:** leiam devagar, com uma pausa em cada linha em branco. Em ritmo de conversa, as 1.100 palavras do roteiro dão de 8 minutos e meio a 9 minutos, contando as trocas de tela.

---

## Parte 1: Pedro, abertura (0:00 a 0:20)

`[TELA: Pedro na câmera; depois, a capa do relatório]`

Oi! Eu sou o Pedro,

este é o Alexandre,

e este é o Bruno.

(Gravando separado: "Eu sou o Pedro, e este trabalho é meu, do Alexandre e do Bruno.")

O nosso trabalho de Projeto de Banco de Dados

é sobre a gravidez na adolescência em Porto Alegre,

de 2017 a 2024.

A gente fez junto com o PET-Saúde Digital,

no grupo de indicadores.

## Parte 2: Pedro, motivação e objetivo (0:20 a 1:30)

Em 2023,

6,4% dos bebês nascidos em Porto Alegre

eram filhos de mães de 10 a 19 anos.

São quase 900 bebês num ano.

A gravidez na adolescência traz mais risco para a mãe e para o bebê,

e costuma andar junto com menos escola e menos renda.

Só que, para estudar isso, os dados estão espalhados.

Os nascimentos vêm do DATASUS, num arquivo compactado.

Os indicadores sociais vêm do Censo do IBGE, em dezenas de planilhas.

E os mapas vêm em outro formato.

Cada fonte usa a sua própria chave.

Então o nosso objetivo foi montar um banco de dados

relacional e geográfico,

que junta tudo isso num lugar só.

E, com ele, responder três perguntas:

como o indicador mudou ao longo dos anos,

como Porto Alegre fica em relação ao resto do estado,

e quem são essas mães.

## Parte 3: Pedro, mudança de rota (1:30 a 2:10)

O plano original era analisar por bairro.

Mas o SINASC público não traz o bairro da mãe,

só o município.

A gente pediu esses dados à Secretaria Municipal de Saúde, pelo PET,

e eles não vieram.

Então a gente adotou um plano B, só com dados públicos.

Como os arquivos já traziam o Rio Grande do Sul inteiro,

Porto Alegre continuou no centro,

e os outros 496 municípios viraram a comparação.

Os bairros ficaram no banco, como o contexto social da cidade.

Agora o Alexandre mostra como o banco foi construído.

## Parte 4: Alexandre, a base de dados (2:10 a 3:35)

`[TELA: Figura 1, o DER]`

O banco junta quatro fontes públicas:

os nascimentos do SINASC,

o Censo 2022 do IBGE,

os mapas dos bairros, do ObservaPOA,

e o cadastro de estabelecimentos de saúde, o CNES.

No centro do modelo está o nascimento.

Cada linha é um bebê nascido vivo,

com os dados da mãe, da gestação e do parto.

A mãe não é uma entidade separada,

porque o SINASC não identifica a mãe:

dois filhos da mesma mulher são dois registros sem ligação.

O nascimento se liga ao município onde a mãe mora,

e o município é o ponto onde todas as fontes se encontram.

Ele pertence a uma região do IBGE

e guarda os indicadores do Censo:

renda, alfabetização, favelas e as condições da rua.

São 15 tabelas e 14 chaves estrangeiras,

normalizadas até a terceira forma normal.

O Censo fica num formato longo:

uma linha por território e por variável.

Assim, dá para incluir qualquer indicador novo sem mudar o esquema.

`[TELA: Tabela 3, o volume]`

No total, são mais de um milhão de nascimentos,

122 mil deles em Porto Alegre,

e mais de dois milhões de valores do Censo.

## Parte 5: Alexandre, ambiente, carga e testes (3:35 a 4:45)

`[TELA: Figura 2, o fluxograma]`

O banco é PostgreSQL com PostGIS,

a extensão que guarda os mapas e faz as junções espaciais.

Ele roda num contêiner Docker,

porque o grupo usa Linux e Windows,

e assim o banco fica igual em todas as máquinas.

A carga é feita em Python, e o caminho é esse:

coleta, validação, modelagem,

extração, transformação e carga,

views e visualização.

Na transformação, por exemplo,

os códigos de "ignorado" do SINASC viram nulo,

e os nomes dos bairros, que vêm escritos de jeitos diferentes, são padronizados para casar.

Duas regras valeram para o projeto inteiro.

O arquivo original nunca é alterado.

E um único comando reconstrói o banco do zero,

em poucos minutos, sempre com o mesmo resultado.

Para garantir que os números estão certos,

são 200 testes automatizados.

E os números de 2023 batem exatamente com o boletim da Secretaria:

13.663 nascimentos e 6,41%.

Agora o Bruno apresenta os resultados.

## Parte 6: Bruno, funcionalidades e evolução no tempo (4:45 a 5:55)

`[TELA: Tabela 4, as views]`

Toda a lógica dos indicadores fica no banco, em views SQL.

As básicas calculam um indicador direto,

como a proporção de mães adolescentes em cada ano.

As avançadas comparam grupos e cruzam os dados com o Censo.

A correlação, por exemplo, é calculada inteira em SQL,

com funções de janela.

E os gráficos que vocês vão ver

saem de um script que só lê essas views.

`[TELA: Figura 3a]`

Em Porto Alegre, a proporção de bebês de mães de 10 a 19 anos

caiu de 11,8% em 2017

para 6% em 2024.

Caiu pela metade.

E não é só porque nascem menos bebês:

os nascimentos de mães adolescentes caíram 65%,

e o total caiu 31%.

A queda acontece no estado todo,

mas Porto Alegre fica abaixo da Grande Porto Alegre

e do resto do estado

em todos os anos.

`[TELA: Figura 3b]`

O atraso escolar dessas mães também caiu,

de 67% para 51%,

mas ainda atinge metade delas.

## Parte 7: Bruno, o território (5:55 a 6:50)

`[TELA: Figura 4]`

Aqui está o mapa do Rio Grande do Sul,

com a proporção em cada município,

no triênio de 2021 a 2023.

Em cinza estão os municípios com menos de 300 nascimentos.

Eles ficam de fora, porque ali poucos casos mudam muito a proporção.

Entre os 166 que sobram,

a proporção vai de 4% a mais de 23%.

Porto Alegre, com 7%, é a 33ª menor.

No gráfico da direita, cada ponto é um município.

Quanto maior a renda,

menor a proporção de mães adolescentes.

A correlação é de menos 0,66 com a renda

e de menos 0,67 com a alfabetização.

Mas atenção:

isso compara municípios.

Não diz nada sobre cada mãe,

e não prova causa.

## Parte 8: Bruno, o perfil das mães (6:50 a 7:20)

`[TELA: Figura 5]`

E quem são as mães adolescentes de Porto Alegre?

Comparando com as mães de 20 anos ou mais:

elas são mais vezes pretas ou pardas,

42,5% contra 28,5%;

fazem menos pré-natal completo,

67% contra 80%;

e têm metade das cesáreas.

Já a prematuridade e o baixo peso ao nascer

ficam parecidos nos dois grupos.

Agora o Alexandre volta para falar dos bairros.

## Parte 9: Alexandre, os bairros (7:20 a 7:45)

`[TELA: Figura 6]`

Os bairros não entram na análise dos nascimentos,

mas o banco guarda o Censo de cada um.

E a cidade é muito desigual:

a renda mediana vai de 1.200 a 15 mil reais,

e 38 dos 94 bairros têm população em favelas.

É aqui que a análise por bairro pode continuar,

se os dados da Secretaria vierem.

## Parte 10: Pedro, encerramento (7:45 a 8:40)

`[TELA: Pedro na câmera]`

Resumindo:

a gente construiu um banco que junta saúde, Censo e mapas num lugar só,

reprodutível e testado.

Ele mostrou que a gravidez na adolescência caiu pela metade em Porto Alegre,

que a capital fica abaixo do resto do estado,

e que, entre os municípios,

ela é maior onde a renda e a escolaridade são menores.

A maior lição foi o valor de um processo reprodutível:

quando o plano do bairro caiu,

a gente refez o banco para o estado inteiro

sem perder nenhum número já conferido.

Como próximos passos:

os dados por bairro, com aprovação do Comitê de Ética da Prefeitura,

e estimativas anuais da população,

para calcular a taxa de fecundidade ano a ano.

Obrigado!

---

## Números da fala e onde estão no relatório

| Fala | Valor exato | Onde |
|---|---|---|
| 6,4% em 2023, quase 900 bebês | 6,41%, 876 nascimentos | Seções 1 e 4.6 |
| 11,8% para 6% | 11,83% (2017), 5,96% (2024) | Seção 5.2 |
| −65% e −31% | 2.188 → 766; 18.490 → 12.850 | Seção 5.2 |
| Atraso de 67% para 51% | 67,39% → 51,11% | Seção 5.2 |
| De 4% a mais de 23%; POA com 7%, a 33ª | 4,07% a 23,48%; 7,09% | Seção 5.3 |
| −0,66 e −0,67 | Pearson com a renda mediana e com a alfabetização | Tabela 5 |
| 42,5% contra 28,5%; 67% contra 80% | 66,9% contra 79,7% | Seção 5.4 |
| Mais de 2 milhões de valores do Censo | 1.745.464 + 330.128 | Tabela 3 |
