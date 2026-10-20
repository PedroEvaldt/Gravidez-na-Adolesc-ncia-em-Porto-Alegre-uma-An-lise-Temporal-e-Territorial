# Gravidez na Adolescência em Porto Alegre

Banco relacional que integra os nascimentos do SINASC a indicadores sociais por bairro e região de Porto Alegre, de 2017 a 2024. É o trabalho de INF01006 (Projeto de Banco de Dados, UFRGS), feito junto com o GAT05 do PET-Saúde Digital.

## Como rodar

Você precisa de [uv](https://docs.astral.sh/uv/) e Docker (no Windows, Docker Desktop). Os comandos são os mesmos no Linux e no Windows.

```bash
uv sync                    # instala o Python e as dependências
cp .env.example .env       # no Windows: copy .env.example .env  (depois troque a senha)
docker compose up -d       # sobe o PostgreSQL + PostGIS na porta 5435
uv run pytest              # roda os testes
```

Os testes marcados `banco` precisam do banco no ar e são pulados se ele estiver desligado. Para rodar só os outros: `uv run pytest -m "not banco"`. As checagens de qualidade (`tests/test_qualidade.py`) também precisam do banco carregado (`uv run python -m etl.reconstruir`) e são puladas se ele estiver vazio.

O código Python se conecta ao banco por `etl/banco.py`, que lê as credenciais do `.env`.

### Banco

| Comando | O que faz |
|---|---|
| `docker compose up -d` | sobe o banco |
| `docker compose down` | desliga o banco e **mantém** os dados |
| `docker compose down -v` | desliga e **apaga** os dados; no próximo `up`, os scripts de `sql/ddl/` rodam de novo |

Os arquivos de `sql/ddl/` só rodam quando o volume do banco está vazio. Depois de mudar um deles, use `docker compose down -v` e suba de novo. Se você esquecer, o teste `test_banco_do_compose_tem_o_esquema_atual` avisa.

Os testes do esquema e da carga não mexem no banco do projeto: eles criam bancos temporários (`teste_ddl` e `teste_carga`) no mesmo servidor, aplicam o `sql/ddl/` do zero e os apagam no fim.

### Carga

Com os arquivos em `data/raw/`, um comando monta o banco inteiro do zero, em cerca de 1 minuto:

```bash
uv run python -m etl.reconstruir   # apaga o banco, cria o esquema, carrega as fontes e cria as views
```

Ele derruba quem estiver conectado ao banco (o Power BI, um cliente SQL). Rodar de novo dá exatamente o mesmo banco.

Cada fonte também tem um módulo próprio em `etl/`, que lê de `data/raw/` e grava no banco sem duplicar nada. Rodados à mão, eles vão na ordem da tabela:

| Comando | O que carrega |
|---|---|
| `uv run python -m etl.territorio` | as 17 regiões do OP e os 94 bairros, com os mapas e o código do IBGE |
| `uv run python -m etl.cnes` | os 157 estabelecimentos de saúde citados pelos nascimentos (precisa do território) |
| `uv run python -m etl.sinasc` | os 122.621 nascimentos de mães residentes em POA, de 2017 a 2024 (cerca de 40 s; precisa do CNES) |
| `uv run python -m etl.censo` | os 17 temas do Censo 2022 por bairro e a população em favelas (precisa do território) |
| `uv run python -m etl.banco` | cria ou atualiza as views de `sql/views/`, que o Docker não cria sozinho |

## Organização

| Pasta | Conteúdo |
|---|---|
| `data/raw/` | dado bruto, nunca editado (fora do Git) |
| `data/processed/` | saídas intermediárias (fora do Git) |
| `etl/` | scripts de carga; `etl/validacao/` tem a exploração inicial das fontes |
| `sql/ddl/` | criação das tabelas, em arquivos numerados |
| `sql/views/` | views usadas nas análises e no Power BI |
| `tests/` | testes (pytest) |
| `docs/` | roteiro, decisões, fontes, descrição dos dados e modelo do banco; `docs/figuras/` tem o DER |

Comece por `docs/roteiro.md`.
