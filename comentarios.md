Parecer:Apresente fatores positivos e negativos da proposta para o trabalho. Apresente sugestões de melhorias para o trabalho final.:

A proposta foi muito bem descrita, destacando-se pela sua relevância prática para a saúde pública em Porto Alegre, pela arquitetura técnica sólida e reprodutível (PostgreSQL, PostGIS, Docker e ETL em Python com testes automatizados) e pela modelagem dos dados. Por outro lado, apresenta restrições como a dependência crítica da liberação de dados pela Secretaria Municipal de Saúde para viabilizar as análises territoriais, a impossibilidade de identificar a mãe para analisar reincidências e o uso estático dos dados sociais do Censo 2022 para cobrir todo o período de 2017 a 2024. Sugere-se elaborar um plano de contingência para as análises espaciais, caso a SMS atrase novas entregas, ou incorporar estimativas populacionais anuais para refinar o cálculo temporal dos indicadores, uma vez que eles dependem do Censo de 2022.

Parecer:Apresente fatores positivos e negativos da proposta para o trabalho. Apresente sugestões de melhorias para o trabalho final.:

De maneira geral eu achei a proposta muito bem desenvolvida e documentada, talvez a única sugestão que poderia dar seria detalhar um pouco mais o resultado esperado da análise de correlação, de resto está muito bom!!.

Parecer:Apresente fatores positivos e negativos da proposta para o trabalho. Apresente sugestões de melhorias para o trabalho final.:

RESUMO
muito detalhado e longo -> dificulta entendimento claro e conciso do tema do trabalho
linguagem casual -> "o problema é que", sugiro reescrita
explica todos os desafios, metodologias e fontes -> precisa ser condensado no que é realmente essencial

INTRODUÇÃO
"que se situa na área de banco de dados [...]" -> recomendação de reeescrita
"uma política pública precisa" -> se não estivermos falando de uma política pública específica, o melhor seria usar 'precisaria'; caso fosse um projeto de lei específico, deve ser mencionado
"o problema prático [...] é difícil de fazer." -> frase redundante e casual, pode ser retirada, já que o parágrafo seguinte explica melhor a mesma coisa sem repetir a frase anterior
"como exemplo" -> novo parágrafo para isolar o exemplo, o que também serve como explicação para a motivação do trabalho e aprofundamento dos desafios
a adequação do trabalho a disciplina deveria vir em uma seção própria, visto que não é parte da introdução do universo contextual do trabalho -> parágrafo seguinte retoma o propósito da introdução
não há necessidade de objetivos específicos serem delimitados na introdução. é melhor deixá-los para a seção de metodologia, para não alongar desnecessariamente o artigo e prevenir redundâncias. tecnologias utilizadas podem ser mencionadas, mas suas justificativas não cabem na introdução, e sim na metodologia junto com detalhes específicos do desenvolvimento do trabalho
"a contribuição do trabalho é dupla [...]" -> está fraseado como em conclusão, não introdução. reescrita ou retirada desse parágrafo é necessário
não há necessidade de explicação por extenso do sumário do resto das sessões

DESCRIÇÃO DETALHADA DA BASE DE DADOS
"uma decisão importante de modelagem [...]" -> precisa de parágrafo próprio, para facilitar identificação dessa questão no contexto do trabalho. recomendo que também seja iniciado um novo parágrafo para falar sobre a questão territorial
notação de Heuser não deveria ser justificada como "sendo da disciplina", e sim pelas propriedades que a fazem útil ao modelo em questão. também é desnecessário explicar a notação em si, visto que ela já está devidamente referenciada e que seu estudo não faz parte do contexto do trabalho. explicações devem vir apenas de detalhes e usos não genéricos da notação, como a parte a partir de "O Nascimento [...]", que fala da aplicação da notação no domínio do trabalho
"os códigos de ignorado [...]" -> 'ignorado' deveria aparecer entre aspas ou grifado de alguma forma, visto que é termo específico ao sistema do SINASC. essa mudança evita desentendimento e releitura da frase
"porque medianas não se somam." -> relativamente irrelevante, pois é conhecimento matemático trivial
"94 oficiais mais o registro [...]" -> recomendo trocar o 'mais' por 'e' e o 'para onde vão' logo após para algo como 'que contém', pela frase tratar de dados e não de entidades

AMBIENTE DE DESENVOLVIMENTO
sem correções ou sugestões. essa seção está bem escrita, concisa e compreensível, além de providenciar detalhes importantes de implementação e justificar as decisões feitas pelo time.

METODOLOGIA
na subseção 4.4, há redundância ao reexplicar que o banco é reconstruído por um comando, informação que já aparece na seção 3
fora esse detalhe, essa seção também está bem escrita e com detalhes relevantes

FUNCIONALIDADES
seção muito bem explicada!

CRONOGRAMA
"já está concluída" -> não há valor nessa frase sem referência a data de publicação do artigo ou outra base temporal para sustentá-la. esse parágrafo também está escrito de maneira casual, e poderia ser reescrito. a nomenclatura das subseções posteriores sofre do mesmo problema. ao leitor do artigo não interessa em que parte do projeto o aluno está - isso é uma informação que apenas interessa a professora da cadeira e a turma. escrever dessa forma torna o artigo menos compreensível para qualquer leitor não-relacionado a cadeira e especificamente no semestre de 2026/2.

CONSIDERAÇÕES FINAIS
seção um pouco longa e com redundâncias: o que já foi explicado na metodologia e ambiente de desenvolvimento não precisa ser repetido aqui. menções ao caráter acadêmico desse projeto, no que depende especificamente da maneira como a cadeira é conduzida, também são irrelevantes. essas questões estão presentes no segundo parágrafo da seção.
outros parágrafos da seção estão bem escritos e se encaixam no propósito.

RESENHA
os apontamentos e sugestões aqui feitos se concentram em melhorar o artigo enquanto artigo. o artigo está, num geral, bem escrito, mas apresenta redundâncias em algumas partes, que tornam o documento mais difícil de ler devido ao tamanho. é aparente o cuidado com a formatação e apresentação, o que é um ponto positivo. em geral, minhas constatações sobre o artigo são mais cosméticas do artigo enquanto documento em formato específico do que de sugestão ao projeto que foi desenvolvido, que aparenta estar cumprindo todos os objetivos da cadeira, bem como apresenta valor social e motivação clara. a problemática do trabalho e as propostas de resolução estão muito boas.
gostei muito desse projeto! bom trabalho!

Parecer:Apresente fatores positivos e negativos da proposta para o trabalho. Apresente sugestões de melhorias para o trabalho final.:

Apontamentos e sugestões

O resumo do artigo não deve possuir mais que 10 linhas, de acordo com o template disponibilizado pela professora.

A professora havia especificado um limite de 10 páginas para o artigo.

A figura 1 corta um parágrafo de texto ao meio.

A seção 2.3 afirma haver 10 tabelas, mas enumera 11.

Relacionar indicadores sociais do censo de 2022 com dados de diferentes anos pode gerar distorções, uma vez que as características socioeconômicas dos bairros podem variar ao longo do tempo. Mesmo que o uso do triênio 2021–2023 minimize essa defasagem, seria interessante explicitar essa limitação metodológica no artigo.

Na seção 4.5, é apresentada uma pequena diferença entre os dados de nascimentos em 2021 obtidos pelo SINASC e pela SMS. Mesmo que seja muito pequena, seria interessante apontar possíveis causas.

Algumas etapas do trabalho dependem de dados que foram requisitados à SMS. Seria interessante apresentar um plano de contingência caso esses dados não venham a ser disponibilizados.

O título do artigo cita gravidez na adolescência, porém o banco de dados do SINASC se refere a nascidos vivos. Esses dois conceitos são diferentes, pois nem toda gravidez resulta em um nascimento com vida.

Fora esses apontamentos, o trabalho aparenta estar muito bem encaminhado, apresentando ótimas fontes de dados e seleção técnica de ferramentas.
