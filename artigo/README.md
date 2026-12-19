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

## Versões

- **Entrega 03 (2026-10-26):** a versão enviada está guardada em `../artigo.zip`, com o PDF. Ela descreve o plano por bairro.
- **Opção F (2026-11-23):** reescrita para a opção F (commit `f072652`). A SMS não forneceu o bairro dos nascimentos, e o território passou a ser o município, com Porto Alegre no centro (`docs/decisoes.md`). O texto traz os resultados da comparação com o RS, da correlação e do perfil das mães. O DER em `figuras/` é o de `docs/figuras/`, gerado de novo.
- **Resultados parciais (2026-11-29):** a versão desta pasta. Parte da versão da opção F e atende aos pareceres dos colegas sobre a Entrega 03 (`revisao_entrega03.md`): resumo em 10 linhas, 10 páginas, nova subseção de limitações e a Seção 5 renomeada para "Funcionalidades e Resultados Parciais".
- **Compilação:** o PDF desta pasta foi compilado com pdfLaTeX (duas passadas). Também compila no Overleaf.
- **Limites do template:** o resumo pode ter no máximo 10 linhas (template SBC), e o artigo, no máximo 10 páginas (limite da professora). Confira os dois depois de qualquer mudança.

## Pendências

- Os painéis do Power BI, quando ficarem prontos, entram na Seção 5.
- Revisão final do texto pelo grupo.
