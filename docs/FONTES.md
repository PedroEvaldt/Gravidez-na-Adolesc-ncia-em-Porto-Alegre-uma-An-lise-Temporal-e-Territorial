# Fontes

Origem de cada arquivo em `data/raw/`. Cada download novo ganha uma linha aqui. O conteúdo dos arquivos (colunas, códigos, problemas) fica em `dados.md`.

## SINASC (DATASUS)

| Arquivo | URL | Download | Observações |
|---|---|---|---|
| `sinasc/DNRS2017.dbc` … `sinasc/DNRS2024.dbc` (8 arquivos, um por ano) | `ftp://ftp.datasus.gov.br/dissemin/publicos/SINASC/1996_/Dados/DNRES/` | 2026-10-16 | Nascidos vivos por residência da mãe, RS inteiro. Baixados por `etl/validacao/baixar_sinasc.py` (`ftplib`, acesso anônimo). |

- **2024 é definitivo.** Em 2026-10-17, `DNRS2024` estava na pasta `DNRES` (consolidados), e a pasta `PRELIM/DNRES/` só trazia 2025 e 2026.
- **Por que não o PySUS:** a API antiga (`SINASC().load()`) não existe no PySUS 2.x, e o catálogo dele só tem o RS até 2022.

Hashes SHA-256, para saber se o DATASUS republicou algum arquivo. Num novo download de conferência em 2026-10-18, os 8 arquivos vieram idênticos.

```
4feb0730a75b2e0a0696bfe4a8f1f12d545221eb85dd0e399dd35accd8aada4f  DNRS2017.dbc
163fd8dbd77d1b43c3f1f4dde4b5e438e23914060f1189c8e54a6b769e3a3c3d  DNRS2018.dbc
10bcb14df033be6e8af0b7993a964ae5b151ef06a16de6a7d13ba6cb5c0c7dc7  DNRS2019.dbc
fa3198cedbbad419c0e7dff4acab43d944587305722720d7787de04edefa4985  DNRS2020.dbc
6eff8462df09ad9ece5e4dad13607538d6d708e7c6119326e63cf66072c08bce  DNRS2021.dbc
21d160971419a6c69fc44e155f5c69f404fdb1656e39d7020ea9c9e7b212384c  DNRS2022.dbc
cd90645b1fc4e2fb55c5aea91dc18d65edff1d1ed937af8ba27530982b410b9d  DNRS2023.dbc
72efcc8f2e4ed17c4932479658b2a09a4dbb1d9bf19a49227610c5b24315a4c8  DNRS2024.dbc
```

## Censo 2022 (IBGE)

Ainda não baixado (etapas 9–12 do roteiro).

## ObservaPOA

Os links vêm da página de mapas do ObservaPOA (`prefeitura.poa.br/smpae/observapoa/mapas`), atualizada em 2024-11-28. Os arquivos foram baixados por `etl/validacao/baixar_observapoa.py`.

| Arquivo | URL | Download | Observações |
|---|---|---|---|
| `observapoa/bairros_vigentes.zip` | Google Drive, id `1uv0Gi4oU51K9akQCg5NX087EsXTv-V5D` ("Bairros Oficiais – SHP") | 2026-10-18 | Shapefile dos 94 bairros oficiais. Arquivos internos de 2023-08-16; os polígonos têm data de edição de 2016-10-20. |
| `observapoa/rop.zip` | Google Drive, id `1AFBiIhs1qL1pfJqO-i2JMNllyi_7pG7K` ("Regiões do OP – SHP") | 2026-10-18 | Shapefile das 17 regiões do Orçamento Participativo. Arquivos internos de 2023-09-01. |
| `observapoa/Pop_Bairro_Censo_2022.csv` | `https://prefeitura.poa.br/sites/default/files/usu_doc/hotsites/smpae/observapoa/Pop_Bairro_Censo_2022.csv` | 2026-10-18 | População residente por bairro, Censo 2022 (fonte IBGE, elaboração SMPAE/PMPA). |

Os arquivos do Google Drive são baixados por `https://drive.usercontent.google.com/download?export=download&confirm=t&id=<id>`.

```
e0caf5c468210409dfa3b5359a06dd8f876e940e95c05882f2848a6ed98f9864  bairros_vigentes.zip
78b0ddd002ed005b60b5c40bbd40aa6cafcf932affb4a4e82bbe4cf7e6e751f9  rop.zip
2a2f639c4f3e1a92b99a8c13e7d908f8211498c22278f62a193c948e526fe3c2  Pop_Bairro_Censo_2022.csv
```

Ainda não baixados: os setores censitários de 2022 (etapa 12, só se necessário) e a renda por bairro (etapa 13).

## CNES

Ainda não baixado (etapa 37 do roteiro).
