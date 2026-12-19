# Fala do pitch

Texto para ensaiar em voz alta com `pitch_resultados_parciais.pdf`, em cerca de 8 minutos. Não precisa decorar palavra por palavra: guarde a primeira frase de cada slide e os números, e o resto sai. Os números exatos, as perguntas prováveis e os cuidados estão em `roteiro_de_fala.md`.

## 1. Capa (15 s)

Oi, pessoal. Eu sou o Pedro, e esse trabalho é meu, do Alexandre e do Bruno. A gente fez junto com o PET-Saúde Digital, no grupo de indicadores, e o tema é a gravidez na adolescência em Porto Alegre.

## 2. Motivação (45 s)

Esse número, 6,41%, é a parte dos bebês nascidos em Porto Alegre em 2023 que eram filhos de mães de 10 a 19 anos. Parece pouco, mas são quase 900 bebês num ano. E é exatamente o número que a Secretaria de Saúde publicou no boletim dela, o que pra gente já foi um primeiro sinal de que o banco estava certo.

Isso importa porque a gravidez na adolescência traz mais risco pra mãe e pro bebê, e costuma vir junto com menos escola e menos renda. E a cidade não é igual: a renda mediana vai de 1.200 reais num bairro a 15 mil em outro. O problema é que, pra cruzar essas coisas, hoje você precisa juntar na mão arquivo do DATASUS, planilha do IBGE e mapa, cada um num formato.

## 3. Objetivo (55 s)

Então o objetivo foi montar um banco de dados que junta tudo isso: os nascimentos do SINASC com os indicadores sociais do Censo 2022, de 2017 a 2024.

E aqui tem uma história. A ideia original era fazer tudo por bairro. Só que, quando a gente foi olhar os dados, o SINASC público não tem o bairro da mãe, só o município. A gente pediu o dado com bairro pra Secretaria, pelo PET, e ele não veio. Aí a gente mudou o recorte: os arquivos já traziam o Rio Grande do Sul inteiro, então Porto Alegre continuou no centro, e os outros municípios viraram a comparação.

Com isso, o trabalho responde três perguntas: como isso mudou ao longo dos anos, quem são essas mães, e como Porto Alegre fica em relação ao resto do estado. E usa dois indicadores. A proporção só depende do SINASC, então dá pra calcular todo ano. A taxa de fecundidade precisa saber quantas meninas de 15 a 19 anos existem, e isso só o Censo diz, por isso ela fica só em volta de 2022.

## 4. Metodologia (40 s)

O caminho foi esse: coleta, validação, modelagem, ETL, views e visualização. Só a última, o Power BI, ainda falta.

A etapa que mais pesou foi a validação, porque a gente olhou os dados antes de desenhar o banco. Foi ali que apareceu a falta do bairro, e também coisas menores, tipo a malha do IBGE trazer a Lagoa dos Patos como se fosse um município.

E teve duas regras que a gente seguiu o tempo todo: o arquivo original nunca é alterado, e um comando só reconstrói o banco inteiro do zero, em uns dois minutos, sempre com o mesmo resultado.

## 5. Modelo (45 s)

No centro do modelo está o nascimento. Cada linha é um bebê, com os dados da mãe, do pré-natal, do parto e do peso.

A mãe não virou tabela, e isso foi de propósito: o SINASC não identifica a mãe. Se a mesma mulher teve dois filhos, são dois registros sem nada que ligue um ao outro. Então os dados dela ficam no próprio nascimento.

O que liga tudo é o município. O SINASC, o Censo e o CNES usam o código do IBGE, só que o SINASC e o CNES usam seis dígitos e o Censo usa sete, então até isso teve que ser tratado. O Censo a gente guardou em formato longo, uma linha por município e variável, porque são mais de três mil e quinhentas variáveis. No total são 15 tabelas e 14 chaves estrangeiras, na terceira forma normal.

## 6. Tecnologias (25 s)

Rapidinho sobre as ferramentas. PostgreSQL com PostGIS, que guarda os mapas. Docker, porque no grupo tem gente no Linux e gente no Windows, e assim o banco é igual pra todo mundo. O ETL é em Python, e os testes em pytest. E o Power BI só vai ler as views: nenhuma conta fica dentro dele, tudo é calculado no banco.

## 7. O banco (45 s)

Hoje o banco tem pouco mais de um milhão de nascimentos, de 2017 a 2024, sendo 122 mil em Porto Alegre. Tem os 497 municípios e os 94 bairros com o mapa, 2,1 milhões de valores do Censo e os 711 estabelecimentos onde os partos aconteceram.

Na prática, dá pra cruzar o perfil de cada nascimento com a renda, a alfabetização e o entorno do lugar onde a mãe mora. E os números conferem: 2023 bate exatamente com o boletim da Secretaria, e tem 200 testes automáticos conferindo cada indicador.

## 8. Série temporal (50 s)

Esse é o primeiro resultado. Em 2017, quase 12% dos bebês de Porto Alegre eram de mães adolescentes. Em 2024, menos de 6%. Caiu pela metade.

E não é só porque está nascendo menos criança. O total de nascimentos caiu uns 30%, mas os de mães adolescentes caíram 65%, de 2.188 pra 766.

As outras duas linhas mostram que a queda acontece no estado todo, então não é uma coisa só da capital. Mas Porto Alegre fica abaixo do resto da Grande Porto Alegre e do resto do RS em todos os anos. E a distância até aumentou: em relação ao resto do estado, era de um ponto e passou pra dois.

## 9. Fecundidade e escola (45 s)

A taxa confirma o que a proporção mostrou. Em Porto Alegre, a cada mil meninas de 15 a 19 anos, umas 26 têm um bebê por ano. No estado todo são 32.

Do lado direito está a escola. A gente considerou atrasada a mãe que está dois anos ou mais atrás da série esperada pra idade dela, que é o critério do INEP. Em 2017 eram 67% das mães adolescentes, e em 2024, 51%. Melhorou, mas mais da metade ainda está atrasada.

## 10. Território (60 s)

Aqui a gente sai de Porto Alegre e olha o estado. No mapa, quanto mais escuro, maior a proporção. Os cinzas são municípios pequenos, com menos de 300 nascimentos em três anos. Neles, um bebê a mais já muda muito a conta, então ficaram de fora. Mesmo assim, os 166 que sobraram têm quase 90% dos nascimentos.

Os mais claros estão na Serra e no Vale do Sinos: Ivoti, por exemplo, tem 4%. Os mais escuros passam de 13%, e o que eles costumam ter em comum é a renda mais baixa. O ponto mais alto, com 23%, é Redentora, onde mais de 40% da população é indígena, então é um caso com um contexto bem próprio.

No gráfico, cada ponto é um município. Quanto maior a renda, menor a proporção, com uma correlação de −0,66, e com a alfabetização é praticamente igual. Porto Alegre é o ponto laranja: tem uma das rendas mais altas e fica com 7%, a 33ª menor. Ou seja, a renda pesa, mas não explica tudo.

E um cuidado: essa é uma relação entre municípios. Ela não diz nada sobre cada mãe, e não dá pra dizer que a pobreza causa a gravidez.

## 11. Perfil (50 s)

Voltando pra Porto Alegre: quem são essas mães? Comparando com as de 20 anos ou mais, aparecem três diferenças.

Elas são mais pretas e pardas: 42% contra 28%. Fazem menos pré-natal completo, com sete consultas ou mais: 67% contra 80%. E têm metade das cesáreas, 27% contra 52%. Isso a gente ainda não explicou. Uma hipótese é que elas usem mais a rede pública, onde o parto normal é mais comum, e dá pra testar isso trazendo do CNES se o hospital é público ou privado.

Já a prematuridade e o baixo peso ficaram parecidos nos dois grupos.

## 12. Encerramento (20 s)

Pra fechar: a gente tem um banco que junta quatro fontes, conferido com a Secretaria e reconstruído com um comando. O resultado principal é que a proporção de mães adolescentes em Porto Alegre caiu pela metade e ficou abaixo do resto do estado, e que, entre os municípios, ela acompanha a renda e a escolaridade. O próximo passo são os painéis no Power BI.

Obrigado. Se tiverem perguntas, fiquem à vontade.

## Se perguntarem

**"Então a pobreza causa gravidez na adolescência?"**
Não dá pra dizer isso com esse dado. O que a gente mostra é que os municípios mais pobres e com menos escola têm mais mães adolescentes. Mas é uma comparação entre lugares, não entre pessoas, e tem outras coisas no meio, como o acesso à saúde e à escola.

**"Por que não fizeram por bairro?"**
Porque o dado público não tem o bairro. A gente pediu pra Secretaria, e ele não veio. Os bairros continuam no banco, com os dados do Censo, então, se esse dado vier um dia, dá pra retomar a análise por bairro.

**"Por que os pontos do gráfico formam colunas?"**
Porque a renda mediana cai em valores redondos, tipo 1.500 ou 2.000 reais, ou no salário mínimo, que era 1.212 em 2022. Muito município fica com o mesmo valor. Por isso a gente também calculou o Spearman, que compara só a ordem dos municípios, e deu praticamente igual.

**"Porto Alegre tem uma das maiores rendas. Por que não tem a menor proporção?"**
Porque a renda não explica tudo. E Porto Alegre é muito desigual por dentro: entre os bairros, a renda vai de 1.200 a 15 mil reais. A média da cidade esconde isso.

**"Por que cortar em 300 nascimentos?"**
Num município com 30 nascimentos em três anos, um bebê a mais muda a proporção em mais de três pontos. Abaixo de 300 o número fica instável demais. E os 166 que ficaram somam quase 90% dos nascimentos do estado.

## Dicas

- Fale os números arredondados, como "quase 12%" e "menos de 6%". Os exatos estão no slide.
- Se der branco, olhe o título do slide: ele resume o que precisa ser dito.
- No mapa e no gráfico, aponte para o que está falando: Ivoti, Redentora, o ponto laranja.
