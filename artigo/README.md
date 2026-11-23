# Artigo — Entrega 03 (template SBC)

Artigo científico do projeto, no formato da SBC, para envio pelo JEMS.

## Arquivos

- `artigo.tex` — o texto do artigo (fonte única).
- `sbc-template.sty` — template oficial da SBC (de `uefs/sbc-template-latex`).
- `caption2.sty` — pacote que o template exige e que foi removido das distribuições
  LaTeX recentes; vai junto para a pasta compilar sozinha.
- `figuras/` — figuras do artigo (o DER vem de `docs/figuras/`).
- `referencias` — por enquanto a bibliografia está embutida no fim do `artigo.tex`
  (ambiente `thebibliography`), então não é preciso BibTeX nem `sbc.bst`.

## Como gerar o PDF (Overleaf, recomendado)

Não há LaTeX instalado nas máquinas do grupo. O caminho mais simples:

1. Em [overleaf.com](https://www.overleaf.com), crie um projeto em branco.
2. Suba `artigo.tex`, `sbc-template.sty`, `caption2.sty` e a pasta `figuras/`.
3. Defina `artigo.tex` como documento principal e compile (pdfLaTeX).
4. Baixe o PDF e envie pelo JEMS.

## Pendências antes do envio

- Preencher os e-mails dos três integrantes no `\address` (há um `TODO`).
- Seções 2 a 7 ainda a redigir (ver os `TODO` no `artigo.tex`).
