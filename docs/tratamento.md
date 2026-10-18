# Tratamento dos dados

Registro de cada decisão de limpeza ou transformação, com o motivo. Este arquivo vira a seção de tratamento de dados do artigo.

## Território

### Região do OP de cada bairro

- **Regra:** cada bairro pertence à região do OP onde está a **maior parte da sua área**, calculada pela interseção dos shapefiles de bairros e de regiões.
- **Motivo:** o modelo liga cada bairro a uma única região (`regiao_op` ← `bairro`). Os dois mapas foram desenhados em épocas diferentes: as regiões do OP são anteriores à Lei dos Bairros de 2016. Por isso as bordas não coincidem perfeitamente:
  - 25 dos 94 bairros tocam uma segunda região, quase sempre com menos de 0,1% da área, o que é só diferença de traçado;
  - o único caso relevante é o Sarandi: 97,8% na Norte e 2,2% na Noroeste. Ele fica na Norte.
- **Efeito:** a menor fatia na região atribuída é de 97,8%. Na prática, nenhum bairro tem população relevante fora da sua região.
- **Situação:** aplicada em 2026-10-18, aguardando confirmação do Pedro.

### Normalização de nomes de bairro

- **Regra:** `etl/normalizacao.py::normalizar_nome` gera uma chave de comparação, aplicando, nesta ordem:
  1. remove os acentos;
  2. passa tudo para maiúsculas;
  3. remove o apóstrofo sem separar a palavra;
  4. troca o resto da pontuação por espaço;
  5. reduz os espaços repetidos;
  6. escreve por extenso as abreviações conhecidas.
- **Abreviações:** só entram as que aparecem de fato nas fontes. Hoje é uma só: `CEL` → `CORONEL`.
- **Motivo:** cada fonte escreve o nome do bairro de um jeito. Os dois casos encontrados entre o shapefile e o CSV de população do ObservaPOA foram:
  - `CEL. APARÍCIO BORGES` × `Coronel Aparício Borges`;
  - `MONTSERRAT` × `Mont'Serrat`.

  Com a normalização, os 94 nomes casam.
- **Uso:** a chave serve só para casar as fontes. O nome exibido continua sendo o oficial, do shapefile.
