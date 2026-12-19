# Roteiro de fala do pitch

Apoio para apresentar `pitch_resultados_parciais.pdf` (12 slides, cerca de 8 minutos). Todos os números saem do banco, pelas views, e foram conferidos em 2026-11-23. Se o banco mudar, rode `uv run python docs/apresentacao/pitch/gerar_pitch.py` e confira os números deste arquivo com o PDF novo.

A fala completa, em texto corrido para ensaiar, está em `fala.md`. Este arquivo é o apoio: números exatos, tempos, perguntas prováveis e cuidados.

## A história em quatro frases

1. Em Porto Alegre, a proporção de bebês filhos de mães de 10 a 19 anos caiu à metade entre 2017 e 2024.
2. Para entender essa queda, montamos um banco que junta os nascimentos do SINASC, o Censo 2022 do IBGE, os mapas e os hospitais do CNES, fontes que não conversam entre si.
3. Como o dado público não tem o bairro da mãe, comparamos Porto Alegre com os outros 496 municípios do RS.
4. O resultado: a capital está abaixo do resto do estado, e, entre os municípios, há mais mães adolescentes onde a renda e a escolaridade são menores.

## Slide a slide

| # | Slide | O que dizer | Tempo |
|---|---|---|---|
| 1 | Capa | Apresentar o grupo e a parceria com o PET-Saúde Digital (GAT05). | 15 s |
| 2 | Motivação | Em 2023, 6,41% dos bebês de POA eram filhos de mães adolescentes, número igual ao do boletim da SMS. É um problema de saúde pública, os territórios são desiguais, e os dados estão espalhados em formatos que não conversam. | 45 s |
| 3 | Objetivo | Um banco relacional e geográfico, com POA no centro e o RS como comparação. Três perguntas: quando, quem e onde. Dois indicadores: a proporção, na série inteira, e a taxa de fecundidade, no triênio do Censo. Explicar a mudança de rota numa frase: o plano era o bairro, mas o dado público só traz o município e a SMS não forneceu o bairro, então POA passou a ser comparada com o RS, sem perder nenhum número já conferido. | 55 s |
| 4 | Metodologia | Seis etapas, da coleta à visualização. Só falta o Power BI. Destacar as garantias: o dado bruto nunca é alterado, e um comando reconstrói tudo em 2 minutos, sempre igual. | 40 s |
| 5 | Modelo | O nascimento está no centro, e o município liga as fontes: SINASC, Censo e CNES usam o mesmo código do IBGE. A mãe não é entidade, porque o SINASC não a identifica. São 15 tabelas, 14 chaves estrangeiras, em 3FN. | 45 s |
| 6 | Tecnologias | PostgreSQL com PostGIS, Docker para o grupo usar Linux e Windows, Python para o ETL e Power BI só lendo as views. Passar rápido. | 25 s |
| 7 | O banco | 1.025.303 nascimentos, 497 municípios e 94 bairros, 2,1 milhões de valores do Censo e 711 estabelecimentos. À direita, o que dá para cruzar: os dados de cada nascimento, os indicadores de cada município e bairro, e o mapa de cada território. Fechar com a conferência: os números de POA batem com o boletim da SMS, e 200 testes protegem cada indicador. | 45 s |
| 8 | Série | POA caiu de 11,83% para 5,96%, e os nascimentos de mães adolescentes caíram 65%. Os três grupos caem, mas a capital fica abaixo da Grande POA e do resto do RS em todos os anos. | 50 s |
| 9 | Fecundidade e escola | A taxa de POA é de 25,59 por mil, e a do RS, 32,48. O atraso escolar das mães de 10–19 caiu de 67% para 51%, mas ainda atinge mais da metade. | 45 s |
| 10 | Território | O mapa mostra a proporção por município, e a dispersão mostra a renda contra a proporção. Quanto menor a renda e a alfabetização, maior a proporção (−0,66 e −0,67). POA é a 33ª menor de 166. **Avisar que é correlação entre municípios, não sobre cada mãe.** | 60 s |
| 11 | Perfil | Em POA, as mães adolescentes são mais pretas e pardas (42,5% contra 28,5%) e fazem menos pré-natal completo (66,9% contra 79,7%). A cesárea é a metade (26,7% contra 51,9%). Prematuridade e baixo peso ficam parecidos. | 50 s |
| 12 | Encerramento | Repetir as três mensagens (feito, resultado e próximo passo: o Power BI) e abrir para perguntas. | 20 s |

**Se o tempo for de 5 minutos:** passe direto pelos slides 4 e 6 e encurte o 5. O coração do pitch são os slides 7 a 11.

## Números para ter na ponta da língua

| O quê | Valor |
|---|---|
| Nascimentos no banco | 1.025.303 no RS, 122.621 em POA (2017–2024) |
| Proporção de mães de 10–19 em POA | 11,83% em 2017 → 5,96% em 2024 |
| Nascimentos de mães de 10–19 em POA | 2.188 → 766 (−65%); o total caiu 31% |
| Comparação em 2024 | POA 5,96%; resto da Grande POA 7,58%; resto do RS 8,17% |
| Taxa de fecundidade 15–19 (2021–2023) | POA 25,59 por mil; RS 32,48 por mil |
| Atraso escolar das mães de 10–19 em POA | 67,39% em 2017 → 51,11% em 2024 |
| Municípios analisáveis | 166 (300 ou mais nascimentos no triênio), com 89% dos nascimentos |
| Proporção entre eles | 4,1% (Ivoti) a 23,5% (Redentora); POA 7,09%, a 33ª menor |
| Correlação com a proporção | renda mediana −0,66; alfabetização −0,67; face sem pavimentação +0,40 |
| Perfil (10–19 × 20+) | pretas ou pardas 42,5% × 28,5%; 7+ consultas 66,9% × 79,7%; cesárea 26,7% × 51,9% |
| Banco | 15 tabelas, 14 FKs, 3FN, 10 views, 200 testes, reconstrução em cerca de 2 min |

## Perguntas prováveis

**Por que trocaram o bairro pelo município?**
Os arquivos públicos do SINASC não trazem o bairro, só o município de residência. Pedimos o dado com bairro à SMS pelo PET-Saúde, e ela não forneceu. Em outro pedido, de 2025, sobre óbitos, a SMS informou que só libera microdados com projeto aprovado no Comitê de Ética da Prefeitura. Os arquivos do DATASUS já trazem todos os nascimentos do RS por residência. Então mantivemos POA no centro e passamos a compará-la com os outros municípios. Os bairros continuam no banco, com o Censo, como retrato social da cidade.

**Então pobreza causa gravidez na adolescência?**
O banco não mostra causa. A correlação é entre municípios (correlação ecológica): mostra que os municípios mais pobres e menos escolarizados têm proporções maiores, mas não diz nada sobre cada mãe. Outros fatores podem estar por trás, como o acesso a serviços de saúde e a escola.

**Por que só os municípios com 300 ou mais nascimentos?**
Por causa dos números pequenos. Num município com 30 nascimentos em três anos, um nascimento a mais muda a proporção em mais de 3 pontos. Os 166 municípios acima do corte reúnem 89% dos nascimentos do estado.

**Por que dois indicadores?**
A proporção usa só o SINASC, então existe para todos os anos. A taxa de fecundidade precisa saber quantas mulheres de 15–19 anos existem, e esse número só vem do Censo 2022. Por isso ela é calculada só no triênio 2021–2023, com a média anual dos nascimentos.

**Por que a proporção caiu tanto?**
Porque os nascimentos de mães adolescentes caíram 65%, bem mais que o total de nascimentos (31%). O banco mostra o que aconteceu; explicar o porquê exige outros estudos, e está fora do escopo do trabalho.

**Como vocês sabem que os números estão certos?**
Por três tipos de conferência:
- **contra fontes oficiais:** 2023 é idêntico ao boletim da SMS (13.663 nascimentos e 6,41%), e 2021 difere em 4 nascimentos (0,03%);
- **entre as próprias fontes:** POA por município é idêntica à soma dos 94 bairros;
- **testes:** 200 testes automatizados, inclusive um que confere que as views de POA não contam nascimentos de outros municípios. Reconstruir o banco do zero dá exatamente o mesmo conteúdo.

**Por que a cesárea é menor entre as adolescentes?**
O banco mostra a diferença, mas ainda não separa hospital público e privado. O boletim da SMS mostra que a cesárea predomina nos hospitais privados e o parto vaginal na rede pública. Uma hipótese é que as adolescentes usem mais a rede pública, e isso dá para testar com o tipo de estabelecimento do CNES.

**O que é a "concentração urbana" de Porto Alegre?**
Uma divisão do IBGE: os 29 municípios integrados à capital, como Canoas, Gravataí, Viamão, Novo Hamburgo e São Leopoldo. Ela faz o papel da "Grande POA" na comparação, e o próprio Censo informa a concentração de cada município.

**Por que o modelo está em 3FN e não em BCNF?**
O `ano` depende da data de nascimento, mas faz parte da chave candidata `(ano, contador)`, e a 3FN aceita essa dependência. Ele é uma coluna gerada pelo próprio banco, então nunca discorda da data. A disciplina pede a 3FN.

**Por que o Censo está em "formato longo"?**
São 3.511 variáveis. Uma tabela com 3.511 colunas mudaria a cada variável nova. No formato longo, cada linha é um território, uma variável e um valor. As views viram as variáveis usadas em colunas.

**Por que a lógica fica no banco, e não no Power BI?**
Para ficar num lugar só, testada e reprodutível. O Power BI só exibe as views, e qualquer outra ferramenta veria os mesmos números.

**Por que PostGIS?**
Os municípios, as regiões e os bairros têm geometria. O PostGIS guarda os polígonos, faz a junção espacial que liga cada bairro à sua região do OP e entrega os mapas prontos.

**E o Power BI?**
É o próximo passo. As views já estão prontas para o mapa, as séries, a dispersão e o perfil.

## Cuidados ao falar

- Diga "proporção de nascidos vivos de mães de 10 a 19 anos", e não "taxa de gravidez": o SINASC registra nascimentos vivos, não gestações.
- Diga "está associado a" ou "acompanha", e não "causa".
- A falta do bairro não foi falha do trabalho: o dado não é público, e a SMS não o forneceu. A mudança de recorte foi uma decisão documentada (`docs/decisoes.md`, 2026-11-23).
