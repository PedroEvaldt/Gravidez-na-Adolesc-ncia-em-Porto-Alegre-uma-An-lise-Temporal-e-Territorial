# Fontes

Origem de cada arquivo em `data/raw/`. Cada download novo ganha uma linha aqui. O conteúdo dos arquivos (colunas, códigos, problemas) fica em `dados.md`.

## SINASC (DATASUS)

| Arquivo | URL | Download | Observações |
|---|---|---|---|
| `sinasc/DNRS2017.dbc` … `sinasc/DNRS2024.dbc` (8 arquivos, um por ano) | `ftp://ftp.datasus.gov.br/dissemin/publicos/SINASC/1996_/Dados/DNRES/` | 2026-10-16 | Nascidos vivos por residência da mãe, RS inteiro. Baixados por `etl/validacao/baixar_sinasc.py` (`ftplib`, acesso anônimo). |
| `sinasc/doc/Estrutura_SINASC_para_CD.pdf` | `ftp://ftp.datasus.gov.br/dissemin/publicos/SINASC/1996_/Doc/` | 2026-10-18 | Dicionário oficial das variáveis, "arquivo atualizado em 12/2019". |
| `sinasc/doc/Arq_Para_Tabulacao_A_Partir_1996.zip` | `ftp://ftp.datasus.gov.br/dissemin/publicos/SINASC/1996_/Auxiliar/` | 2026-10-18 | Arquivos de tabulação do TabNet, de 2026-07-09. Os `.cnv` dão o rótulo de cada código e quais códigos o TabNet trata como ignorado. |

Os dois documentos também são baixados por `baixar_sinasc.py`.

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
9ac143d5eae6f4d2e485db95a3c70fcbc403d57300cb85b67c2bcaa1bc3ead7b  Estrutura_SINASC_para_CD.pdf
de43d0c99630e3229d0c23e00ceca7b13eb41d80b5108da769d61c248aed1ab6  Arq_Para_Tabulacao_A_Partir_1996.zip
```

## Censo 2022 (IBGE)

Agregados por setores censitários, publicados em `ftp://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/`. Baixados em 2026-10-18 por `etl/validacao/baixar_censo.py` (`ftplib`, acesso anônimo).

| Arquivo | Pasta no FTP | Observações |
|---|---|---|
| `ibge_censo2022/dicionario_de_dados_agregados_por_setores_censitarios_20260520.xlsx` | raiz | Dicionário das variáveis, versão de 2026-05-20. Vale para setor, bairro e demais recortes. |
| `ibge_censo2022/Agregados_por_bairros_*_BR*.zip` (13 arquivos) | `Agregados_por_Bairro_csv/` | Um zip por tema, cada um com um CSV do Brasil inteiro. |
| `ibge_censo2022/RS_bairros_CD2022.gpkg` | `malha_com_atributos/bairros/gpkg/UF/RS/` | Desenho dos bairros do RS usado pelo IBGE, de 2024-11-13. Serve para comparar com o shapefile oficial. |
| `ibge_censo2022/dicionario_de_dados_renda_responsavel_20260508.xlsx` | `../Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/` | Dicionário da renda, que sai numa pasta própria. |
| `ibge_censo2022/Agregados_por_bairros_renda_responsavel_BR_20260508_csv.zip` | idem | Renda média e mediana do responsável por bairro, versão de 2026-05-08. |
| `ibge_censo2022/Agregados_por_setores_basico_BR_20260520.zip` | `Agregados_por_Setor_csv/` | Tema básico por setor, versão de 2026-05-20. Baixado em 2026-10-18 só para somar a população em favelas por bairro (`CD_FCU`). |
| `ibge_censo2022/dicionarios_de_dados_entorno.zip` | `../Agregados_por_Setores_Censitarios_Caracteristicas_urbanisticas_do_entorno_dos_domicilios/` | Três dicionários do entorno (domicílios, moradores, faces), de 2025-05-07. |
| `ibge_censo2022/Agregados_por_bairros_entorno_{domicílios,faces,moradores}_BR.zip` (3 arquivos) | idem, `Agregados_por_Bairro_csv/` | Entorno por bairro, de 2025-04-17. O nome do arquivo de domicílios tem acento no próprio FTP. |

- **Os nomes mudam quando o IBGE republica.** Alguns arquivos levam a data da versão no nome: `basico` é de 2026-05-20, a renda é de 2026-05-08, e `caracteristicas_domicilio2` e `3` são de 2025-04-17. Os outros são de 2024-11-12. O script usa os nomes exatos: se o IBGE trocar um arquivo, o download falha em vez de mudar o dado sem aviso.
- **A renda não fica junto com os outros temas.** Ela está em `Censo_Demografico_2022/Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/`, publicada em 2025-04-30 e atualizada em 2026-05-08.
- **O entorno também tem pasta própria:** `Censo_Demografico_2022/Agregados_por_Setores_Censitarios_Caracteristicas_urbanisticas_do_entorno_dos_domicilios/`.
- **Não baixados:**
  - os outros temas por setor (`Agregados_por_Setor_csv/`). Só o básico foi baixado;
  - os microdados da amostra e as áreas de ponderação (`Censo_Demografico_2022/Microdados_e_Areas_de_Ponderacao/`, de 2026-09-14), único caminho para o nível de instrução;
  - os polígonos das favelas (`Censo_Demografico_2022/Favelas_e_comunidades_urbanas_Resultados_do_universo/`). A lista oficial de setores de cada favela, que fica na mesma pasta (`Anexos/FavelaseComunidadesUrbanas2022Setores_20250417.xlsx`), foi baixada só para conferência em 2026-10-18 e não está em `data/`.

```
0b8aedece57f6125d785b6aa2234cfd587e92dfb6ce5ca6ace8c67f140831344  dicionario_de_dados_agregados_por_setores_censitarios_20260520.xlsx
0bbdffdb0011182c4845173952548c29993a0832bac18fd1db7a559e0affcf2c  Agregados_por_bairros_alfabetizacao_BR.zip
c84bea0184477b8eb750948e50f87a7a57d2af4cfb71b1b061729e2f0a6b9a52  Agregados_por_bairros_basico_BR_20260520.zip
a020c3d29761cb10838ce7db90018c049515eeab400468fdab7ecf73e2d2517d  Agregados_por_bairros_caracteristicas_domicilio1_BR.zip
4a4f570003df6e9b549ca3c122713372b420cae251b5f7f0dfe8dacb5a7c186d  Agregados_por_bairros_caracteristicas_domicilio2_BR_20250417.zip
f307f0ddda961db062a81f70334c82c342d48956f0219f2f8181544cf97122a2  Agregados_por_bairros_caracteristicas_domicilio3_BR_20250417.zip
f4c1589bef59f80d3815d9fe8e2291ddce7887aa0ba7a62791eba36521e5631f  Agregados_por_bairros_cor_ou_raca_BR.zip
b2b405df497ee73edff15db569dc077861e4a46e9cee1e49acb70e23d03d81e1  Agregados_por_bairros_demografia_BR.zip
b920bd257bcd425b71d9db9944c354eb64a7111ac4b36f9c9fc162ebd77a5ca5  Agregados_por_bairros_domicilios_indigenas_BR.zip
d183f720781a683b9164f4cce9ff929edc0bf9e1cdcceda3cb99ba1f4bde188c  Agregados_por_bairros_domicilios_quilombolas_BR.zip
8b38d2403b088692c42923dc50026f55709a93188604354c5c49ad6e89d7560b  Agregados_por_bairros_obitos_BR.zip
91919e1f6bf22e281f90df9fdde4e257429565c1ca3690334b7ae03c61c53489  Agregados_por_bairros_parentesco_BR.zip
b9d41e8c2af9394a0e8e04394793859222b0565a9028bb541de30e531f656156  Agregados_por_bairros_pessoas_indigenas_BR.zip
5a2d2b7fbe7ba9658efa71d49ef485225fc12528c676d2048c706925a10ef49c  Agregados_por_bairros_pessoas_quilombolas_BR.zip
048f32a11053936630e473bc5d7fd4d00187eb99b0795bd2f1a3b0d832a5f137  RS_bairros_CD2022.gpkg
fea6e2b2439eeb167c6fa9c136ed7cb13ebcb06f4c875d634e3e2578c668a48d  dicionario_de_dados_renda_responsavel_20260508.xlsx
db2fda144b62d9badf21ac54fdf43dbba09e029fd21f27393df7c5f4ea7ac333  Agregados_por_bairros_renda_responsavel_BR_20260508_csv.zip
ec04624286233d699ebe69c7b9625744a1cfdfc8352126f30245bdef5e9bdc63  Agregados_por_setores_basico_BR_20260520.zip
eda4e2c9968e753fa2c158380ae537c284ccbddde5b74a6d5fec0b3c2250d1b4  dicionarios_de_dados_entorno.zip
056f1c2aa1d84880b6efff0af1007d7c91ff50dc2f9f0f51366dd419f53393ff  Agregados_por_bairros_entorno_domicílios_BR.zip
abfb9b9e5ba0b0e51f0df4b571b9cd5cd23851fdbfae324dcb81bf83c11a200a  Agregados_por_bairros_entorno_faces_BR.zip
979453ae120409f10933859b3b8d31275cca47c837826da327221e7c2d1637b9  Agregados_por_bairros_entorno_moradores_BR.zip
```

### Por município e malha municipal (opção F, etapa 40)

Baixados em 2026-11-23 pelo mesmo `etl/validacao/baixar_censo.py`, para a opção F (`decisoes.md`, 2026-11-23).

| Arquivo | Pasta no FTP | Observações |
|---|---|---|
| `ibge_censo2022/Agregados_por_municipios_*_BR*.zip` (13 arquivos) | `Agregados_por_Setores_Censitarios/Agregados_por_Municipio_csv/` | Os mesmos 13 temas dos bairros, agregados por município. O `caracteristicas_domicilio1` já vem na versão de 2026-10-21. |
| `ibge_censo2022/Agregados_por_municipios_renda_responsavel_BR_20260508_csv.zip` | `../Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/` | Renda média e mediana do responsável por município, publicadas pelo IBGE. |
| `ibge_censo2022/Agregados_por_municipios_entorno_{domicílios,faces,moradores}_BR.zip` (3 arquivos) | `../Agregados_por_Setores_Censitarios_Caracteristicas_urbanisticas_do_entorno_dos_domicilios/Agregados_por_Municipio_csv/` | Entorno por município, de 2025-04-17. |
| `ibge_censo2022/dicionario_de_dados_agregados_por_setores_censitarios_20261113.xlsx` | raiz | Versão republicada do dicionário, de 2026-11-13. A de 2026-05-20 sumiu do FTP. |
| `ibge_censo2022/Agregados_por_bairros_caracteristicas_domicilio1_BR_20261021.zip` | `Agregados_por_Bairro_csv/` | Versão republicada, de 2026-10-21. A versão sem data no nome sumiu do FTP. |
| `ibge_censo2022/RS_Municipios_2022.zip` | `ftp://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_municipais/municipio_2022/UFs/RS/` | Malha municipal do RS de 2022 (shapefile, `EPSG:4674`), de 2023-03-28. |
| `ibge_censo2022/RS_RG_Imediatas_2022.zip` | idem | Regiões geográficas imediatas do RS (shapefile), de 2023-03-28. |

- **A malha fica noutro servidor:** `geoftp.ibge.gov.br`, e não `ftp.ibge.gov.br`.
- **Dois arquivos do download de 2026-10-18 não existem mais no FTP com o mesmo nome:** o dicionário de 2026-05-20 e o `Agregados_por_bairros_caracteristicas_domicilio1_BR.zip`. Numa máquina sem esses arquivos, o `baixar_censo.py` falha neles. A troca para as versões novas está em aberto em `decisoes.md`.

```
62179c6643bc8f52d33281833cb7effa580c4daa9fffc9e91013e65cd442bb46  Agregados_por_municipios_alfabetizacao_BR.zip
0adc228eba0869dfbc2487e19481b96acabe5c2537a2837f1d5235a8dc0232c5  Agregados_por_municipios_basico_BR_20260520.zip
ba0ea6b004302312bd5e56b33a56cc3851e054cfb9bf2f3d211686dc9b5b2cad  Agregados_por_municipios_caracteristicas_domicilio1_BR_20261021.zip
eb42836f120f4614ac991b59f64429e51e7a0096d4de15d2143d09e9becbfc8b  Agregados_por_municipios_caracteristicas_domicilio2_BR_20250417.zip
1b96b1e327945129f4967ffeac0e873053e6d7d80278feb92bcc791a57de945c  Agregados_por_municipios_caracteristicas_domicilio3_BR_20250417.zip
656eb81fed248bdaa110c926a4fa7b9133d13a300b2fdc11acebfd1eab0fc28a  Agregados_por_municipios_cor_ou_raca_BR.zip
a680cd67c930ca0ad07c8b566719fb606346aca6c5b2f456e3ce9ceb488e0602  Agregados_por_municipios_demografia_BR.zip
89ba45a46e69a93990554637342356d9446279f16a6f498b383da8d3a85ae174  Agregados_por_municipios_domicilios_indigenas_BR.zip
9f70c914bce20b9f4f092131cfcb957084530cb1ac8a89367f27ac97b5b3208c  Agregados_por_municipios_domicilios_quilombolas_BR.zip
f421b8199f99597e4edfd1efeb1f86ba2c00edc14694d9730f34a2c739ad3d06  Agregados_por_municipios_entorno_domicílios_BR.zip
066bf8be22256d26906a35b2ef6724fe178ffa6c4593c39cf906c5bf02736096  Agregados_por_municipios_entorno_faces_BR.zip
438dcaffe0ce5e59eea46d2837a59f69564725974f2380a8d4188bebaca48863  Agregados_por_municipios_entorno_moradores_BR.zip
fda970bc39c7620cafd14e4e06fb7cee8b6586ec78b35c8dd76719e41a78fb94  Agregados_por_municipios_obitos_BR.zip
874cd16dcb0bdc05c2beba245e074ffdef7ce589edc34746c449d793e4470af4  Agregados_por_municipios_parentesco_BR.zip
b413ca02d78376cb2588198920b671431ee8df0908433458d0f370b3805edf4d  Agregados_por_municipios_pessoas_indigenas_BR.zip
88385591d65f8b5dc841cce7f5c5816ea49e7965b24f401dc83c13a20d85ef3f  Agregados_por_municipios_pessoas_quilombolas_BR.zip
ad52b9e9fe7bf67d45250799d6926e4f13752cfddc5f0f96a7147f9b5fb909fe  Agregados_por_municipios_renda_responsavel_BR_20260508_csv.zip
c2630e685e1156e4bd3a62c79c62b93a83d8a41bfa0da75f6e21b9404619c3f0  dicionario_de_dados_agregados_por_setores_censitarios_20261113.xlsx
ca2dfdf950a7550beaaf63b61332a7aed650e4dc1ab77ca460506da10543c500  Agregados_por_bairros_caracteristicas_domicilio1_BR_20261021.zip
93051c815e4451a60187ed25ab412e507a0504142c0c381f6f2a6cd5cf93eed7  RS_Municipios_2022.zip
39761194234fc04089ce2eae7a1024bcea4e7cc4b974807aab5f6593ab1b3cee  RS_RG_Imediatas_2022.zip
```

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

Não baixado: o shapefile dos setores censitários de 2022 (a etapa 12 foi dispensada). A renda por bairro foi encontrada no IBGE (ver acima), então não foi procurada no ObservaPOA.

## CNES (DATASUS)

Bases completas do CNES, em `ftp://ftp.datasus.gov.br/cnes/`, com uma por mês de 2017-01 a 2026-09. Baixadas por `etl/validacao/baixar_cnes.py` (`ftplib`, acesso anônimo).

| Arquivo | Download | Observações |
|---|---|---|
| `cnes/BASE_DE_DADOS_CNES_202609.ZIP` | 2026-10-20 | Base mais recente, 745 MB, publicada em 2026-10-15. É a que a carga usa. |
| `cnes/BASE_DE_DADOS_CNES_201806.ZIP` | 2026-10-20 | 365 MB. Baixada só para procurar os 3 códigos que faltavam na de 2026-09; não tinha nenhum. Apagada no mesmo dia, a pedido do Pedro, porque a carga não a usa. O hash abaixo serve para conferir, caso alguém baixe de novo. |

```
cd74a6be52427028ffa13f586266b38510e1a63ff51190b4b371bbb14ef99208  BASE_DE_DADOS_CNES_202609.ZIP
051b02a85ff0b9bcb0d2ea63d47d9f5aed4b953584b8f040dd52cb8d3f665fac  BASE_DE_DADOS_CNES_201806.ZIP
```

Também foram consultados, e não guardados, os arquivos mensais do RS `STRS1706`, `STRS1806`, `STRS1906`, `STRS2106` e `STRS2306.dbc`, de `ftp://ftp.datasus.gov.br/dissemin/publicos/CNES/200508_/Dados/ST/`. Eles não trazem o nome do estabelecimento, então não servem para a carga, mas confirmaram que os 3 códigos nunca existiram no RS.
