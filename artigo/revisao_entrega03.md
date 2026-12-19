# Revisão do artigo a partir dos pareceres da Entrega 03

Os quatro pareceres dos colegas (em `../comentarios.md`) foram feitos sobre a versão enviada em 2026-10-26, que descrevia o plano por bairro. A versão de resultados parciais (2026-11-29) parte do artigo já reescrito para a opção F (`docs/decisoes.md`, 2026-11-23). Cada comentário foi conferido contra esse texto.

## Já resolvidos pela opção F

| Comentário | Situação |
|---|---|
| Dependência da SMS; pedir um plano de contingência (pareceres 1 e 4) | A SMS não forneceu o bairro, e a contingência foi adotada: comparar POA com os municípios do RS, só com dados públicos. A Seção 4.2 passou a contar isso como plano de contingência. |
| "A seção 2.3 afirma 10 tabelas, mas enumera 11" (parecer 4) | Agora são 15 tabelas, e as 15 estão enumeradas. |
| "94 oficiais mais o registro [...] para onde vão" (parecer 3) | O registro "Não informado" saiu na opção F, e a frase não existe mais. |
| Detalhar o resultado esperado da correlação (parecer 2) | A correlação já foi calculada. Foi acrescentada a leitura: Pearson e Spearman concordam, r² ≈ 0,44 com a renda, e a renda e a alfabetização andam juntas (0,76). |

## Ainda valiam e foram corrigidos

| Comentário | O que mudou |
|---|---|
| Resumo com mais de 10 linhas, longo e casual: "o problema é que" (pareceres 3 e 4) | De 17 para 10 linhas, sem a frase casual. |
| Limite de 10 páginas (parecer 4) | De 12 para 10 páginas. As tabelas de volume, ferramentas e funcionalidades repetiam o texto ao lado e viraram texto. |
| Introdução: "que se situa na área", "uma política pública precisa", "o problema prático [...] é difícil de fazer" (parecer 3) | As três frases saíram ou foram reescritas. |
| Introdução: o exemplo num parágrafo próprio (parecer 3) | O exemplo tem parágrafo próprio e agora usa o município. |
| Introdução: a adequação à disciplina não é introdução (parecer 3) | Saiu. Ficou o contexto de aplicação: a gestão municipal e o PET-Saúde. |
| Introdução: objetivos específicos e justificativa das tecnologias fora da introdução (parecer 3) | Os objetivos específicos foram para a Seção 4.1. As tecnologias só são citadas, e as justificativas ficam na Seção 3. |
| Introdução: "a contribuição é dupla" parece conclusão (parecer 3) | Reescrita como proposta, numa frase. |
| 2.1: decisão de modelagem e território em parágrafos próprios (parecer 3) | Feito. O parágrafo da mãe também traz a limitação da reincidência. |
| 2.2: Heuser justificada como "da disciplina" e explicação genérica da notação (parecer 3) | A notação passou a ser justificada pela cardinalidade mínima, com exemplos do próprio modelo: município (1,1) e estabelecimento (0,1). |
| 2.3: "ignorado" sem destaque (parecer 3) | Entre aspas. |
| "Porque medianas não se somam" (parecer 3) | Saiu da 2.3 e da 4.3. |
| 4.4 repete que o banco é reconstruído por um comando (parecer 3) | A repetição saiu da 4.4; a informação fica na Seção 3. |
| Cronograma: "já está concluída" sem data, texto casual, subseções "O que já foi feito" e "O que falta" (parecer 3) | O texto passou a citar a data ("em novembro de 2026"), e as subseções viraram um parágrafo. |
| Considerações finais longas e redundantes (parecer 3) | Quatro parágrafos curtos. A contribuição foi fundida no primeiro. |
| A Figura 1 corta um parágrafo (parecer 4) | As figuras e tabelas ficam entre parágrafos (conferido no PDF). |
| Censo 2022 estático para 2017–2024 (pareceres 1 e 4) | Nova Seção 4.6, "Limitações":<br>- a série anual usa só o SINASC;<br>- o Censo só entra no triênio 2021–2023, centrado em 2022;<br>- as estimativas anuais ficam como trabalho futuro. |
| Possíveis causas da diferença de 2021 (parecer 4) | A Seção 4.5 traz duas causas prováveis: datas de extração diferentes e nascimentos de residentes ocorridos em outros estados (o banco tem partos em 251 estabelecimentos fora do RS). |
| O título fala em gravidez, mas o SINASC registra nascidos vivos (parecer 4) | A introdução e as limitações deixam explícito que o indicador conta nascidos vivos. O título foi mantido. |
| A mãe não é identificada, então não dá para estudar reincidência (parecer 1) | Entrou como limitação na 2.1. Como trabalho futuro, o número de gestações anteriores do SINASC (`QTDGESTANT`) permitiria estimar a reincidência sem identificar a mãe. |

## Mantidos de propósito

O enunciado da Entrega 03 pede, na introdução, a organização do texto; nas considerações, o que se espera aprender; e, no cronograma, o que foi feito e o que falta. Esses trechos ficaram, mais curtos, mesmo onde o parecer 3 sugeria tirá-los.

## Em aberto

- **Título:** continua "Gravidez na Adolescência em Porto Alegre". Mudá-lo para falar em nascidos vivos é decisão do grupo.
- **Taxa anual:** usar estimativas populacionais anuais por sexo e idade mudaria a decisão de 2026-10-19, que restringe a taxa ao triênio. Por isso entrou só como trabalho futuro.

## Conferência final (2026-11-29)

Todos os números do artigo foram conferidos no banco:
- os volumes, as 15 tabelas e as 14 chaves estrangeiras;
- as proporções, a taxa, as correlações e o perfil;
- os 251 estabelecimentos fora do RS e os 53 municípios com favela.

As afirmações técnicas foram conferidas no código e na documentação:
- as colunas, as restrições e as colunas geradas;
- a imagem Docker e a versão do Python;
- os hashes registrados em `FONTES.md`.

Erros encontrados e corrigidos:

- **Python 3.13 → 3.11.** O projeto fixa o 3.11 em `.python-version`. O slide 6 do pitch tinha o mesmo erro e também foi corrigido.
- **Renda mediana máxima.** O texto dizia que Porto Alegre tem a maior. Na verdade, empata em R$ 3.000 com Pinto Bandeira, Carlos Barbosa e Coronel Pilar.
- **Reconstrução do banco.** Recriar o contêiner só refaz o esquema; os dados voltam com `etl.reconstruir`. O texto da 3.1 foi corrigido.
- **Comitê de Ética.** O texto afirmava que os microdados com bairro dependem do CEP. A exigência veio de um pedido de 2025 sobre óbitos, por isso o texto passou a dizer que eles "poderiam ser solicitados" por projeto ao CEP.
- **Etapas.** A 4.4 falava em "seis etapas" sem listá-las, e o fluxograma mostra o ETL dividido em três caixas. As seis etapas agora estão nomeadas.
- **Campos vazios.** O texto dizia que todo campo vazio vira nulo. O número de consultas vazio vira zero, e isso foi incluído.
- **Repetição.** A explicação do "ignorado" aparecia na 2.3 e na 4.3; ficou só na 4.3.
- **Outros ajustes:**
  - a URL do ObservaPOA aponta para a página de mapas;
  - as tabelas estão alinhadas à esquerda (antes, "SINASC (DATA-SUS)" aparecia hifenizado);
  - pequenos ajustes de redação.

O PDF final tem 10 páginas, o resumo tem 10 linhas, e a compilação não gera avisos.
