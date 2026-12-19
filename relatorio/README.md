# Relatório final (template SBC)

Relatório final do projeto, no formato da SBC, com no máximo 20 páginas. Parte do artigo de resultados parciais (`../artigo/`, que fica como registro da Entrega 03) e segue a mesma estrutura de seções.

## Arquivos

- `relatorio.tex`: o texto do relatório (fonte única, com a bibliografia embutida no fim).
- `relatorio.pdf`: o PDF compilado (15 páginas, gerado em 2026-12-19).
- `sbc-template.sty` e `caption2.sty`: os mesmos do `../artigo/`.
- `titlesec.sty`: o template SBC o exige, e a imagem `texlive/texlive:latest-medium` não o traz. Vai junto para a pasta compilar sem instalar nada.
- `figuras/der_conceitual.png`: o DER, copiado de `docs/figuras/`.
- `figuras/gerar_figuras.py`: gera `series.pdf`, `municipios.pdf`, `perfil.pdf` e `bairros.pdf` a partir das views do banco.

## Como gerar

As figuras saem do banco carregado:

```bash
docker compose up -d
uv run python -m etl.reconstruir                              # se o banco estiver vazio
uv run --group relatorio python relatorio/figuras/gerar_figuras.py
```

O script não calcula nenhum indicador: só desenha o que as views devolvem. No fim, ele imprime os números que o texto cita, para conferência, e para se 2023 deixar de bater com o boletim da SMS.

O PDF compila com pdfLaTeX, em duas passadas. Sem LaTeX instalado, há duas opções:

- **Docker:**

  ```bash
  docker run --rm -v "$PWD/relatorio":/doc -w /doc texlive/texlive:latest-medium pdflatex relatorio.tex
  ```

  Rode duas vezes, por causa das referências cruzadas.
- **Overleaf:** suba a pasta inteira e compile `relatorio.tex` com pdfLaTeX.

## Limites

- O resumo tem no máximo 10 linhas.
- O relatório tem no máximo 20 páginas.

Confira os dois depois de qualquer mudança.
