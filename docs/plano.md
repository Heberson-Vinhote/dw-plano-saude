# Plano do projeto: Data Warehouse "Vida Plena Saúde"

> Documento do **gerente de projeto**. É a régua do engenheiro (o que construir) e do revisor (o que cobrar).
> Tudo aqui é fictício: a operadora, as pessoas, as empresas, os prestadores e os códigos de procedimento.
> Padrões públicos do setor (ANS/TISS/TUSS) servem só de inspiração para que o modelo pareça real.

| Item | Decisão |
|---|---|
| Operadora | **Vida Plena Saúde** (fictícia), operadora regional com sede em Manaus/AM, carteira concentrada na Região Norte |
| Período analisado | **01/01/2024 a 31/12/2025** (24 competências) |
| Data de corte da extração | **31/01/2026** (último dia em que algo pode ter sido apresentado ou pago na origem) |
| Stack | Python 3.13 + Faker + pandas (gerador) · DuckDB (warehouse em arquivo) · dbt-core 1.12 + dbt-duckdb 1.11 · pytest + ruff · Make |
| Restrições | Sem internet em tempo de execução, **sem pacotes dbt externos** (nada de `dbt deps`/dbt_utils), seed fixa (`42`) |
| Pasta do projeto | `/mnt/project-files/portfolio/dw-plano-saude/` |

---

## 1. Problema de negócio e perguntas

### 1.1 Problema

A diretoria da Vida Plena Saúde não tem uma visão única e confiável de **quanto custa cuidar da carteira em relação ao que ela arrecada**. Os dados de cadastro (beneficiários, contratos), de contas médicas (guias TISS) e de faturamento (mensalidades) vivem em sistemas separados, com duplicatas e inconsistências. Cada área calcula a sinistralidade de um jeito, e ninguém sabe dizer com segurança quais planos, faixas etárias e prestadores puxam o custo para cima, nem quanto da receita fica em aberto.

O DW precisa entregar **uma fonte única, testada e documentada** para responder às perguntas abaixo, com regras de negócio explícitas e rastreabilidade do que foi rejeitado ou ajustado na carga.

### 1.2 Perguntas de negócio (12)

Definições usadas em todas as perguntas:
- **Receita (contraprestação emitida)** = soma de `valor_emitido` das mensalidades válidas da competência.
- **Despesa assistencial** = soma de `valor_aprovado` (= `valor_apresentado − valor_glosado`) dos itens de guia válidos, **pela competência do atendimento** (regime de competência, pago ou ainda a pagar).
- **Sinistralidade** = despesa assistencial ÷ receita, na mesma competência e recorte.
- **Vidas-mês** = número de linhas em `fct_carteira_mensal` (cada beneficiário ativo em uma competência conta 1).

| # | Pergunta | Métrica / fórmula | Fonte principal |
|---|---|---|---|
| Q01 | Qual a sinistralidade mensal da operadora e de cada plano em 2024 e 2025? | despesa ÷ receita por `competencia` × `plano` | `agg_sinistralidade_mensal` |
| Q02 | Como a sinistralidade varia entre as 10 faixas etárias da RN 63 em 2025? | despesa ÷ receita por faixa (idade na data do evento) | `agg_sinistralidade_mensal` |
| Q03 | Qual o custo per capita mensal por plano e por tipo de contratação? | despesa ÷ vidas-mês | `fct_utilizacao` + `fct_carteira_mensal` |
| Q04 | Como evoluiu a carteira ativa mês a mês (entradas, saídas, churn)? | ativos no mês; entradas; saídas; churn = saídas ÷ ativos do mês anterior | `fct_carteira_mensal` |
| Q05 | Quais prestadores têm a maior taxa de glosa (com volume relevante)? | Σ glosado ÷ Σ apresentado, só prestadores com ≥ R$ 50 mil apresentados no período; top 10 | `fct_utilizacao` |
| Q06 | Quais os 10 procedimentos e os grupos TUSS de maior custo? Quanto a internação representa do total? | Σ valor_aprovado por procedimento e por grupo; % do total | `fct_utilizacao` |
| Q07 | Quanto a carteira utiliza o plano? | consultas por beneficiário-ano; exames por consulta; % de beneficiários com ≥ 1 guia no ano | `fct_utilizacao` + `fct_carteira_mensal` |
| Q08 | Qual a taxa de inadimplência por competência e tipo de contratação? | Σ valor em aberto de mensalidades inadimplentes ÷ Σ valor emitido | `fct_mensalidades` |
| Q09 | Quão concentrado é o custo assistencial (Pareto)? | % da despesa de 2025 nos top 1% e top 5% beneficiários | `fct_utilizacao` |
| Q10 | Qual o ticket médio por guia e a taxa de internação? | Σ aprovado ÷ nº de guias por tipo de guia e caráter; internações por 1.000 vidas-ano | `fct_utilizacao` + `fct_carteira_mensal` |
| Q11 | Qual o prazo médio de pagamento aos prestadores por tipo de prestador? | média de `data_pagamento − data_apresentacao` (dias) dos itens pagos | `fct_utilizacao` |
| Q12 | Qual a qualidade dos dados de origem? | % de registros rejeitados por fonte e motivo; nº e valor de pagamentos indevidos | `audit_registros_rejeitados` + `fct_utilizacao` |

Cada pergunta vira um arquivo `analyses/q01_...sql` … `analyses/q12_...sql` e uma seção do README com a consulta e o resultado (ver §6 e §7).

---

## 2. Entidades e regras de negócio

### 2.1 Arquivos de origem (gerados pelo Python em `data/raw/`)

Todos em CSV, UTF-8, separador vírgula, cabeçalho na primeira linha, datas em `AAAA-MM-DD`. Os dados **chegam "sujos" de propósito** (ver §2.4).

| Arquivo | Chave natural | Conteúdo / colunas principais |
|---|---|---|
| `planos.csv` | `cod_plano` | nome_plano, registro_ans (9 dígitos fictícios), segmentacao (`AMBULATORIAL`, `AMB_HOSP_OBST`), acomodacao (`NAO_SE_APLICA`, `ENFERMARIA`, `APARTAMENTO`), abrangencia (`MUNICIPAL`, `ESTADUAL`, `NACIONAL`), tipo_contratacao (`INDIVIDUAL`, `COLETIVO_EMPRESARIAL`, `COLETIVO_ADESAO`), data_inicio_comercializacao |
| `tabela_precos.csv` | `cod_plano + faixa_etaria + vigencia_inicio` | valor_mensalidade por faixa RN 63, vigencia_inicio, vigencia_fim (reajuste anual em maio) |
| `empresas.csv` | `cnpj` | razao_social, nome_fantasia, porte (`MEI`,`PEQUENA`,`MEDIA`,`GRANDE`), setor, uf, municipio |
| `contratos.csv` | `id_contrato` | tipo_contratacao, cnpj_contratante (nulo no individual), data_inicio, data_fim, status |
| `beneficiarios.csv` | `id_beneficiario` | cpf, nome, sexo, data_nascimento, uf, municipio, tipo_vinculo (`TITULAR`/`DEPENDENTE`), id_titular, grau_parentesco, id_contrato, data_adesao, data_cancelamento, motivo_cancelamento, **data_atualizacao** (usada para deduplicar) |
| `movimentacoes_plano.csv` | `id_movimentacao` | id_beneficiario, cod_plano, data_inicio_vigencia, tipo_movimento (`INCLUSAO`, `MUDANCA_PLANO`) — histórico que alimenta a SCD 2 |
| `prestadores.csv` | `id_prestador` | cnpj_cpf, nome, tipo_prestador (`HOSPITAL`,`CLINICA`,`LABORATORIO`,`CENTRO_DIAGNOSTICO`,`MEDICO`), especialidade, uf, municipio, data_credenciamento, data_descredenciamento |
| `procedimentos.csv` | `cod_tuss` | descricao, grupo (`CONSULTA`,`EXAME`,`TERAPIA`,`INTERNACAO`,`CIRURGIA`), subgrupo, valor_referencia |
| `guias.csv` | `numero_guia` | id_beneficiario, id_prestador, tipo_guia (`CONSULTA`,`SP_SADT`,`INTERNACAO`,`HONORARIO`), carater_atendimento (`ELETIVO`,`URGENCIA`), data_atendimento, data_alta (só internação), data_apresentacao |
| `guia_itens.csv` | `numero_guia + seq_item` | cod_tuss, quantidade, valor_apresentado, valor_glosado, motivo_glosa, status_item (`PAGO`,`A_PAGAR`), data_pagamento, valor_pago |
| `mensalidades.csv` | `id_mensalidade` | id_fatura, id_contrato, id_beneficiario, competencia (`AAAA-MM`), data_emissao, data_vencimento, valor_emitido, data_pagamento, valor_pago |
| `casos_borda_esperados.csv` | `fonte + motivo` | qtd_esperada de cada caso de borda injetado (manifesto do gerador) |
| `controle_carteira_esperada.csv` | `competencia` | qtd_ativos_esperados, qtd_entradas_esperadas, qtd_saidas_esperadas, calculados pelo gerador a partir da "verdade" dele |

Tabelas de referência estáticas ficam como **seeds do dbt** (versionadas no repositório): `seed_faixas_etarias_rn63.csv`, `seed_ufs_regioes.csv` (27 UFs + região), `seed_motivos_glosa.csv`, `seed_feriados_nacionais.csv` (2023–2026).

### 2.2 Cardinalidades

- Empresa **1 : N** contrato coletivo (no gerador, 1 contrato por empresa). Contrato individual não tem empresa.
- Contrato **1 : N** beneficiários. Um contrato individual é uma família (1 titular + 0..4 dependentes).
- Titular **1 : 0..N** dependentes (gerador: 0 a 4). Dependente tem exatamente 1 titular e **o mesmo contrato e o mesmo plano** do titular.
- Beneficiário **1 : N** movimentações de plano (1 inclusão + 0..2 mudanças de plano) → **1 : N** versões na dimensão SCD 2.
- Plano **1 : N** linhas de tabela de preços (10 faixas × 3 vigências).
- Beneficiário **1 : N** guias; guia **1 : 1..N** itens; prestador **1 : N** guias; procedimento **1 : N** itens.
- Beneficiário **1 : N** mensalidades (no máximo 1 por competência); fatura (`id_fatura` = contrato + competência) **1 : N** mensalidades.

### 2.3 Regras de validade

| Código | Regra |
|---|---|
| R01 | **Movimentação cadastral mensal**: adesão e mudança de plano valem a partir do **dia 1** do mês; cancelamento vale no **último dia** do mês. Assim, um beneficiário está ativo no mês inteiro ou não está. |
| R02 | **Ativo na competência M**: `data_adesao ≤ primeiro dia de M` e (`data_fim_efetiva` nula ou `≥ último dia de M`). |
| R03 | **`data_fim_efetiva` do dependente** = menor valor entre a própria `data_cancelamento` e a `data_cancelamento` do titular. Dependente nunca fica ativo sem titular ativo. |
| R04 | **Plano do beneficiário na data D** = plano da movimentação com maior `data_inicio_vigencia ≤ D`. Fatos ligam-se à versão da dimensão vigente na data do evento (*point-in-time*). Evento antes da adesão liga-se à primeira versão; evento depois do fim efetivo, à última. |
| R05 | **Plano compatível com o contrato**: `planos.tipo_contratacao = contratos.tipo_contratacao`. |
| R06 | **Faixa etária RN 63** (10 faixas: 0–18, 19–23, 24–28, 29–33, 34–38, 39–43, 44–48, 49–53, 54–58, 59+), calculada pela **idade completa na data do evento** (atendimento; último dia da competência para carteira e mensalidade). Data de nascimento nula → faixa `NAO_INFORMADA`. |
| R07 | **Tabela de preços (RN 63)**: preço da 10ª faixa ≤ 6 × preço da 1ª; variação acumulada entre a 7ª e a 10ª ≤ variação acumulada entre a 1ª e a 7ª. |
| R08 | **Mensalidade**: `valor_emitido` = preço do plano vigente para a faixa etária do beneficiário na competência (tolerância R$ 0,01). Vencimento no dia 10 da competência. |
| R09 | **Inadimplente**: mensalidade cujo `valor_pago` < `valor_emitido` e que, 30 dias após o vencimento, continua sem pagamento integral (`data_pagamento` nula ou `> data_vencimento + 30`). Avaliado na data de corte (31/01/2026); todas as competências do período já completaram 30 dias. |
| R10 | **Item de guia**: `0 ≤ valor_glosado ≤ valor_apresentado`; `valor_apresentado > 0`; `quantidade ≥ 1`. `valor_aprovado = valor_apresentado − valor_glosado`. |
| R11 | **Pagamento**: se `status_item = PAGO`, `valor_pago = valor_aprovado` (tolerância R$ 0,01) e `data_pagamento ≥ data_apresentacao`; se `A_PAGAR`, `valor_pago = 0` e `data_pagamento` nula. |
| R12 | **Datas da guia**: `data_atendimento` dentro do período (2024-01-01 a 2025-12-31); `data_atendimento ≤ data_apresentacao ≤ 31/01/2026`; internação tem `data_alta ≥ data_atendimento`. |
| R13 | **Atendimento fora da vigência** (antes da adesão ou depois do fim efetivo) deve ter **glosa total** com motivo `BENEFICIARIO_INATIVO`. Se não tiver, é **pagamento indevido**. |
| R14 | **Plano ambulatorial não cobre internação**: item do grupo `INTERNACAO` ou `CIRURGIA` em guia de internação de beneficiário com plano `AMBULATORIAL` deve ter glosa total com motivo `SEM_COBERTURA`. Se não tiver, é **pagamento indevido**. |
| R15 | **Chave desconhecida em dimensão de apoio** (prestador ou procedimento inexistente) não descarta o fato: o item aponta para o **membro desconhecido** (`'-1'`, "Não informado"). Beneficiário inexistente **descarta** o registro (não há a quem atribuir o custo). |

### 2.4 Casos de borda que o gerador DEVE produzir

Quantidades aproximadas sobre o volume da §3. O gerador grava a quantidade **exata** de cada caso em `casos_borda_esperados.csv` (`fonte`, `motivo`, `qtd_esperada`), e o pipeline precisa chegar ao mesmo número (teste de reconciliação). Tratamento possível: **REJEITAR** (sai do fato e vai para `audit_registros_rejeitados` com o motivo), **AJUSTAR** (corrige com regra explícita e registra em `audit_ajustes`), **SINALIZAR** (fica no fato com uma flag) ou **PADRONIZAR** (limpeza no staging, sem registro).

| # | Caso | Fonte | Qtd. aprox. | Tratamento | Motivo / flag |
|---|---|---|---|---|---|
| E01 | Beneficiário duplicado (mesmo `id_beneficiario`, `data_atualizacao` diferente; a mais recente traz endereço novo) | beneficiarios | 1% (~50) | AJUSTAR: fica a linha de `data_atualizacao` mais recente (`row_number`) | `DUPLICATA_BENEFICIARIO` |
| E02 | Item de guia duplicado exato (mesma `numero_guia + seq_item`, mesmo conteúdo) | guia_itens | 0,5% | AJUSTAR: mantém 1 linha | `DUPLICATA_ITEM` |
| E03 | Guia duplicada exata | guias | 0,3% | AJUSTAR: mantém 1 linha | `DUPLICATA_GUIA` |
| E04 | Dependente com titular cancelado, mas com cancelamento nulo na origem | beneficiarios | ~20 dependentes | AJUSTAR por R03 (`data_fim_efetiva` = cancelamento do titular); as mensalidades e guias desses dependentes após o fim efetivo entram como E06 e E07/E08 | `DEPENDENTE_SEM_TITULAR_ATIVO` |
| E05 | Dependente cujo `id_titular` não existe (órfão) | beneficiarios | ~5 | REJEITAR o beneficiário (`DEPENDENTE_ORFAO`) e, em cascata, as guias e mensalidades dele (`BENEFICIARIO_REJEITADO`) | `DEPENDENTE_ORFAO`, `BENEFICIARIO_REJEITADO` |
| E06 | Mensalidade emitida depois do fim efetivo (inclui as do E04, que a origem continuou cobrando) | mensalidades | ~0,3% | REJEITAR | `MENSALIDADE_FORA_VIGENCIA` |
| E07 | Atendimento depois do cancelamento ou antes da adesão, **com** glosa total correta | guias/itens | ~1% das guias | SINALIZAR | `fl_atendimento_fora_vigencia = true` |
| E08 | Igual ao E07, mas **sem** glosa (erro da operadora) | guias/itens | ~30 guias | SINALIZAR | `fl_atendimento_fora_vigencia` e `fl_pagamento_indevido = true` |
| E09 | Internação para beneficiário de plano ambulatorial (glosada corretamente em ~80%, paga indevidamente em ~20%) | guias/itens | ~40 guias | SINALIZAR por R14 | `fl_sem_cobertura`; `fl_pagamento_indevido` quando não glosado |
| E10 | Glosa maior que o valor apresentado | guia_itens | 0,2% | REJEITAR (R10 **impede** que chegue ao fato) | `GLOSA_MAIOR_QUE_APRESENTADO` |
| E11 | Valor apresentado zero ou negativo | guia_itens | 0,1% | REJEITAR | `VALOR_APRESENTADO_INVALIDO` |
| E12 | `data_atendimento` fora do período (dez/2023 ou 2026) ou data impossível (`2025-02-30`) | guias | 0,2% | REJEITAR a guia e seus itens | `DATA_FORA_DO_PERIODO` / `DATA_INVALIDA` |
| E13 | `data_apresentacao` anterior à `data_atendimento` | guias | 0,1% | REJEITAR | `APRESENTACAO_ANTES_ATENDIMENTO` |
| E14 | Guia de beneficiário inexistente | guias | 0,1% | REJEITAR | `BENEFICIARIO_INEXISTENTE` |
| E15 | Item com `cod_tuss` inexistente; guia com `id_prestador` inexistente | itens/guias | 0,1% cada | SINALIZAR: aponta para o membro `'-1'` (R15) | `fl_procedimento_desconhecido`, `fl_prestador_desconhecido` |
| E16 | Atendimento em prestador já descredenciado na data | guias | ~0,2% | SINALIZAR | `fl_prestador_descredenciado` |
| E17 | Texto sujo: sexo em `M`, `m`, `Masculino`, `F`, `fem`; UF minúscula e com espaços; CPF/CNPJ com e sem máscara; nomes com espaços duplos | beneficiarios, empresas, prestadores | ~5% das linhas | PADRONIZAR no staging (`M`/`F`, UF maiúscula de 2 letras, só dígitos) | — |
| E18 | `data_nascimento` nula | beneficiarios | ~0,2% | SINALIZAR: faixa `NAO_INFORMADA` | — |
| E19 | Mensalidade paga parcialmente, paga com atraso e paga em duplicidade (`valor_pago > valor_emitido`) | mensalidades | 2% / 8% / 0,2% | Fica no fato; parcial e atrasado entram na regra R09; duplicidade gera `fl_pago_a_maior` | `fl_pago_a_maior` |
| E20 | Mensalidade nunca paga (inadimplência real) | mensalidades | ~4% | Fica no fato, `fl_inadimplente = true` | — |

---

## 3. Volumes e período

| Entidade | Volume alvo | Observação |
|---|---|---|
| Planos | 8 | 3 individuais, 3 coletivos empresariais, 2 coletivos por adesão; 1 deles ambulatorial |
| Tabela de preços | 240 linhas | 8 planos × 10 faixas × 3 vigências (mai/2023, mai/2024, mai/2025) com reajuste fictício de ~6% a 9% ao ano |
| Empresas / contratos coletivos | ~120 | ~70% dos beneficiários no coletivo empresarial, ~12% no adesão, ~18% no individual |
| Contratos individuais | ~400 famílias | |
| Beneficiários distintos | **~5.000** (≈ 3.500 titulares + 1.500 dependentes) | carteira ativa entre ~3.800 e ~4.300 por mês; ~70% AM, restante PA/RR/RO/AC/AP e outras UFs |
| Movimentações de plano | ~5.400 | ~8% dos beneficiários mudam de plano ao menos uma vez (fonte da SCD 2) |
| Prestadores | ~600 | 20 hospitais, 80 clínicas, 40 laboratórios, 20 centros de diagnóstico, ~440 médicos |
| Procedimentos | ~250 códigos TUSS fictícios de 8 dígitos | prefixo por grupo: `1` consulta, `2` terapia, `3` cirurgia, `4` exame, `6` internação (diárias e taxas) |
| Guias | **~70.000** | utilização maior para idosos, mulheres de 24–38 anos e crianças de 0–4 anos |
| Itens de guia | **~150.000 a 200.000** | consulta = 1 item; SP/SADT = 1–6; internação = 3–15 (diárias, taxas, cirurgia) |
| Mensalidades | ~95.000 | 1 por beneficiário ativo por competência |

Metas de calibração (checadas no README, não como teste rígido): sinistralidade geral de **70% a 90%**; taxa de glosa geral entre **3% e 8%**; inadimplência entre **3% e 7%** do valor emitido; internação entre **35% e 50%** da despesa.

Metas de desempenho: gerador em **< 60 s**; `dbt build` completo em **< 90 s**; `make all` do zero em **< 3 min**.

---

## 4. Modelagem dimensional (estrela)

### 4.1 Chaves e convenções

- **Chave substituta (`*_sk`)** = `md5` da chave natural (mais `valido_de` na SCD 2), gerada pela macro `gerar_sk([...])`, sem dbt_utils. Ex.: `md5(concat_ws('|', id_beneficiario, cast(valido_de as varchar)))`.
- **Membro desconhecido**: `dim_prestador`, `dim_procedimento` e `dim_contrato` têm uma linha `sk = '-1'`, "Não informado".
- **Datas** nos fatos são chaves inteiras `AAAAMMDD` para `dim_tempo` (`data_sk`). Competência = `data_sk` do dia 1 do mês.
- Valores monetários em `decimal(14,2)`; nada de `double` para dinheiro.

### 4.2 Fatos

**`fct_utilizacao`** — fato transacional
- **Grão: uma linha por item de guia válido (um procedimento cobrado em uma guia), identificado por `numero_guia + seq_item`.**
- Chaves: `utilizacao_sk`; `beneficiario_sk` (versão SCD 2 vigente na `data_atendimento`), `plano_sk`, `contrato_sk`, `prestador_sk`, `procedimento_sk`, `faixa_etaria_sk`, `data_atendimento_sk`, `data_apresentacao_sk`, `data_pagamento_sk` (nula se a pagar).
- Dimensões degeneradas: `numero_guia`, `seq_item`, `id_beneficiario` (para contagem distinta), `tipo_guia`, `carater_atendimento`, `motivo_glosa`, `status_item`.
- Medidas **aditivas**: `quantidade`, `valor_apresentado`, `valor_glosado`, `valor_aprovado`, `valor_pago`. **Não aditivas**: `valor_unitario_apresentado` (= apresentado ÷ quantidade), `dias_ate_pagamento`. Taxa de glosa e sinistralidade são razões calculadas na consulta, **nunca armazenadas por linha para serem somadas**.
- Flags: `fl_atendimento_fora_vigencia`, `fl_sem_cobertura`, `fl_pagamento_indevido`, `fl_prestador_descredenciado`, `fl_prestador_desconhecido`, `fl_procedimento_desconhecido`.

**`fct_mensalidades`** — fato transacional
- **Grão: uma linha por mensalidade (contraprestação) válida de um beneficiário em uma competência.**
- Chaves: `mensalidade_sk`; `beneficiario_sk` (versão vigente no 1º dia da competência), `plano_sk`, `contrato_sk`, `faixa_etaria_sk`, `competencia_sk`, `data_vencimento_sk`, `data_pagamento_sk`.
- Degeneradas: `id_mensalidade`, `id_fatura`, `id_beneficiario`.
- **Aditivas**: `valor_emitido`, `valor_pago`, `valor_em_aberto` (= max(emitido − pago, 0)). **Não aditiva**: `dias_atraso`.
- Flags: `fl_pago`, `fl_pago_com_atraso`, `fl_inadimplente` (R09), `fl_pago_a_maior`.

**`fct_carteira_mensal`** — snapshot periódico
- **Grão: uma linha por beneficiário ativo (R02) por competência.**
- Chaves: `beneficiario_sk` (versão vigente no mês), `plano_sk`, `contrato_sk`, `faixa_etaria_sk` (idade no último dia do mês), `competencia_sk`; chave única = `id_beneficiario + competencia_sk`.
- Medidas: `qtd_vidas` (= 1) — **semiaditiva**: soma entre beneficiários, planos e faixas, mas **não entre meses** (para um período, use média ou o último mês; somar meses dá *vidas-mês*, que é a exposição usada no per capita). `fl_entrada` (adesão no mês), `fl_saida` (último mês ativo), `valor_mensalidade_emitida`, `valor_despesa_assistencial`, `qtd_guias` (aditivas, pré-agregadas do mês para facilitar o per capita).

**`agg_sinistralidade_mensal`** — agregado para consumo (Power BI / README)
- **Grão: uma linha por competência × plano × faixa etária × tipo de contratação.**
- Medidas: `qtd_vidas`, `receita_emitida`, `despesa_assistencial`, `valor_glosado` (aditivas) e `sinistralidade`, `custo_per_capita` (não aditivas, recalcular ao agregar).

### 4.3 Dimensões

| Dimensão | Grão | Atributos principais | SCD |
|---|---|---|---|
| `dim_tempo` | 1 dia, de 2023-01-01 a 2026-12-31 | `data_sk` (AAAAMMDD), data, ano, trimestre, mes, nome_mes, ano_mes (`AAAA-MM`), dia_semana, nome_dia_semana, fl_fim_de_semana, fl_feriado_nacional, primeiro_dia_mes, ultimo_dia_mes, dias_no_mes | Tipo 0 (gerada por `generate_series`) |
| `dim_beneficiario` | 1 versão de beneficiário (muda quando muda o plano ou o contrato) | `beneficiario_sk`, `id_beneficiario`, nome, cpf_mascarado (`***.456.789-**`), sexo, data_nascimento, tipo_vinculo, id_titular, grau_parentesco, uf, municipio, regiao, data_adesao, data_fim_efetiva, motivo_cancelamento, **cod_plano, id_contrato** (rastreados), `valido_de`, `valido_ate` (`9999-12-31` na versão aberta), `fl_versao_atual` | **Tipo 2** para `cod_plano`/`id_contrato`; tipo 1 (sobrescreve em todas as versões) para nome, endereço e demais |
| `dim_plano` | 1 plano | `plano_sk`, cod_plano, nome_plano, registro_ans, segmentacao, acomodacao, abrangencia, tipo_contratacao, data_inicio_comercializacao | Tipo 1 |
| `dim_contrato` | 1 contrato (empresa desnormalizada — estrela, não floco de neve) | `contrato_sk`, id_contrato, tipo_contratacao, data_inicio, data_fim, status, cnpj_contratante, razao_social, porte, setor, uf_contratante | Tipo 1 + membro `-1` |
| `dim_prestador` | 1 prestador | `prestador_sk`, id_prestador, nome, tipo_prestador, especialidade, uf, municipio, regiao, data_credenciamento, data_descredenciamento, fl_ativo_na_rede | Tipo 1 + membro `-1` |
| `dim_procedimento` | 1 código TUSS fictício | `procedimento_sk`, cod_tuss, descricao, grupo, subgrupo, valor_referencia | Tipo 1 + membro `-1` |
| `dim_faixa_etaria` | 1 faixa RN 63 (10 + `NAO_INFORMADA`) | `faixa_etaria_sk`, codigo_faixa (1–10, 0), descricao (`0 a 18`, …, `59 ou mais`), idade_min, idade_max, ordem | Tipo 0 (seed) |

**Por que a faixa etária não fica em `dim_beneficiario`**: a idade muda com o tempo sem que nada mude no cadastro. Ela é calculada na data de cada evento e gravada como chave no fato (R06). Isso evita criar versões SCD 2 só por aniversário.

**Implementação da SCD 2**: a origem já traz o histórico em `movimentacoes_plano.csv`, e o período é retroativo (2024–2025). Por isso a SCD 2 é construída por **lógica de vigência** no `int_beneficiarios__historico_plano` (`valido_ate = lead(valido_de) − 1 dia`), e não por `dbt snapshot`, que só captura mudanças a partir da primeira execução. Essa decisão vai para o README. A versão aberta tem `valido_ate = 9999-12-31`; a saída da carteira é controlada por `data_fim_efetiva`, não pela vigência da versão.

### 4.4 Diagrama (Mermaid)

```mermaid
erDiagram
    DIM_TEMPO ||--o{ FCT_UTILIZACAO : "data_atendimento_sk"
    DIM_TEMPO ||--o{ FCT_MENSALIDADES : "competencia_sk"
    DIM_TEMPO ||--o{ FCT_CARTEIRA_MENSAL : "competencia_sk"
    DIM_BENEFICIARIO ||--o{ FCT_UTILIZACAO : "beneficiario_sk"
    DIM_BENEFICIARIO ||--o{ FCT_MENSALIDADES : "beneficiario_sk"
    DIM_BENEFICIARIO ||--o{ FCT_CARTEIRA_MENSAL : "beneficiario_sk"
    DIM_PLANO ||--o{ FCT_UTILIZACAO : "plano_sk"
    DIM_PLANO ||--o{ FCT_MENSALIDADES : "plano_sk"
    DIM_PLANO ||--o{ FCT_CARTEIRA_MENSAL : "plano_sk"
    DIM_CONTRATO ||--o{ FCT_UTILIZACAO : "contrato_sk"
    DIM_CONTRATO ||--o{ FCT_MENSALIDADES : "contrato_sk"
    DIM_CONTRATO ||--o{ FCT_CARTEIRA_MENSAL : "contrato_sk"
    DIM_FAIXA_ETARIA ||--o{ FCT_UTILIZACAO : "faixa_etaria_sk"
    DIM_FAIXA_ETARIA ||--o{ FCT_MENSALIDADES : "faixa_etaria_sk"
    DIM_FAIXA_ETARIA ||--o{ FCT_CARTEIRA_MENSAL : "faixa_etaria_sk"
    DIM_PRESTADOR ||--o{ FCT_UTILIZACAO : "prestador_sk"
    DIM_PROCEDIMENTO ||--o{ FCT_UTILIZACAO : "procedimento_sk"

    FCT_UTILIZACAO {
        string utilizacao_sk PK
        string numero_guia "degenerada"
        int seq_item "degenerada"
        string beneficiario_sk FK
        string plano_sk FK
        string contrato_sk FK
        string prestador_sk FK
        string procedimento_sk FK
        string faixa_etaria_sk FK
        int data_atendimento_sk FK
        int data_pagamento_sk FK
        int quantidade
        decimal valor_apresentado
        decimal valor_glosado
        decimal valor_aprovado
        decimal valor_pago
        boolean fl_pagamento_indevido
    }
    FCT_MENSALIDADES {
        string mensalidade_sk PK
        string id_fatura "degenerada"
        string beneficiario_sk FK
        string plano_sk FK
        string contrato_sk FK
        string faixa_etaria_sk FK
        int competencia_sk FK
        int data_vencimento_sk FK
        decimal valor_emitido
        decimal valor_pago
        decimal valor_em_aberto
        int dias_atraso
        boolean fl_inadimplente
    }
    FCT_CARTEIRA_MENSAL {
        string id_beneficiario PK
        int competencia_sk PK
        string beneficiario_sk FK
        string plano_sk FK
        string contrato_sk FK
        string faixa_etaria_sk FK
        int qtd_vidas "semiaditiva"
        boolean fl_entrada
        boolean fl_saida
        decimal valor_mensalidade_emitida
        decimal valor_despesa_assistencial
    }
    DIM_BENEFICIARIO {
        string beneficiario_sk PK
        string id_beneficiario "chave natural"
        string tipo_vinculo
        string cod_plano "SCD2"
        string id_contrato "SCD2"
        date valido_de
        date valido_ate
        boolean fl_versao_atual
    }
    DIM_PLANO {
        string plano_sk PK
        string cod_plano
        string segmentacao
        string tipo_contratacao
    }
    DIM_CONTRATO {
        string contrato_sk PK
        string id_contrato
        string razao_social
        string porte
    }
    DIM_PRESTADOR {
        string prestador_sk PK
        string id_prestador
        string tipo_prestador
        string uf
    }
    DIM_PROCEDIMENTO {
        string procedimento_sk PK
        string cod_tuss
        string grupo
    }
    DIM_FAIXA_ETARIA {
        string faixa_etaria_sk PK
        int codigo_faixa
        string descricao
    }
    DIM_TEMPO {
        int data_sk PK
        date data
        string ano_mes
        boolean fl_feriado_nacional
    }
```

---

## 5. Arquitetura, pastas e convenções

### 5.1 Fluxo

```mermaid
flowchart LR
    subgraph G["Gerador Python (seed 42)"]
        PY["gerador/gerar_dados.py<br/>Faker + pandas"]
    end
    subgraph R["data/raw (CSV)"]
        CSV["11 arquivos de origem<br/>+ 2 manifestos de controle"]
    end
    subgraph DBT["dbt-duckdb → warehouse/vida_plena.duckdb"]
        SEED["seeds<br/>faixas RN63, UFs, motivos de glosa, feriados"]
        SRC["sources (raw)<br/>read_csv all_varchar"]
        STG["staging (stg_)<br/>views: tipos, padronização, dedupe"]
        INT["intermediate (int_)<br/>views: vigências, SCD2, validações, flags"]
        MARTS["marts (dim_, fct_, agg_)<br/>tabelas com contrato"]
        AUD["audit (audit_)<br/>rejeitados e ajustes"]
        TST["testes: genéricos, customizados,<br/>singulares, unit tests, reconciliação"]
    end
    subgraph OUT["Consumo"]
        AN["analyses/q01..q12.sql"]
        RES["scripts/responder_perguntas.py<br/>→ docs/resultados.md"]
        DOCS["dbt docs"]
        BI["Power BI (opcional)"]
    end
    PY --> CSV --> SRC --> STG --> INT --> MARTS
    SEED --> INT
    INT --> AUD
    MARTS --> TST
    AUD --> TST
    MARTS --> AN --> RES
    MARTS --> DOCS
    MARTS -.-> BI
```

### 5.2 Estrutura do repositório

```
dw-plano-saude/
├── README.md                     # README de portfólio (ver §7)
├── Makefile                      # ponto único de execução
├── requirements.txt              # versões fixadas (as instaladas no ambiente)
├── Dockerfile                    # reprodutibilidade (não precisa ser executado aqui)
├── .gitignore                    # data/raw/*.csv, warehouse/*.duckdb, dbt target/, logs/
├── docs/
│   ├── plano.md                  # este documento
│   ├── entrega.md                # registro do engenheiro (o que fez, desvios, resultado dos testes)
│   ├── revisao.md                # achados do revisor
│   └── resultados.md             # gerado: respostas das 12 perguntas
├── gerador/
│   ├── __init__.py
│   ├── config.py                 # seed, volumes, período, data de corte, proporções
│   ├── referencias.py            # planos, preços RN63, empresas, prestadores, procedimentos
│   ├── cadastro.py               # contratos, beneficiários, movimentações
│   ├── assistencial.py           # guias e itens
│   ├── financeiro.py             # mensalidades
│   ├── casos_borda.py            # injeção E01–E20 + manifesto
│   └── gerar_dados.py            # CLI: python -m gerador.gerar_dados --seed 42 --saida data/raw
├── tests_gerador/                # pytest do gerador
├── scripts/
│   ├── responder_perguntas.py    # roda analyses/ compiladas no DuckDB e escreve docs/resultados.md
│   └── checar_documentacao.py    # falha se algum modelo/coluna de marts não tiver descrição
├── data/raw/                     # CSVs gerados (fora do git)
├── warehouse/                    # vida_plena.duckdb (fora do git)
└── dbt_vida_plena/
    ├── dbt_project.yml
    ├── profiles.yml              # usado via DBT_PROFILES_DIR=dbt_vida_plena
    ├── seeds/  (seed_*.csv + _seeds.yml)
    ├── models/
    │   ├── staging/      _sources.yml, _stg__models.yml, stg_<fonte>__<entidade>.sql
    │   ├── intermediate/ _int__models.yml, int_<entidade>__<verbo>.sql
    │   ├── marts/        _marts__models.yml, dim_*.sql, fct_*.sql, agg_*.sql
    │   └── audit/        _audit__models.yml, audit_*.sql
    ├── macros/           gerar_sk.sql, faixa_etaria.sql, data_sk.sql
    ├── tests/
    │   ├── generic/      test_valor_entre.sql, test_vigencias_sem_sobreposicao.sql, test_uma_versao_atual.sql
    │   └── (singulares)  assert_*.sql
    └── analyses/         q01_sinistralidade_mensal.sql … q12_qualidade_dados.sql
```

### 5.3 Convenções

- **Nomes em português**, `snake_case`, sem acento em identificadores. Booleanos com prefixo `fl_`; datas com `data_`; valores com `valor_`; contagens com `qtd_`; chaves substitutas com `_sk`; chaves naturais com `id_`/`cod_`.
- **Prefixos de modelo**: `stg_<fonte>__<entidade>` (ex.: `stg_origem__beneficiarios`), `int_<entidade>__<transformacao>` (ex.: `int_utilizacao__validada`), `dim_`, `fct_`, `agg_`, `audit_`, `seed_`.
- **Materializações**: seeds e sources → tabela / leitura externa; `staging` → `view`; `intermediate` → `view`; `marts` e `audit` → `table`. Schemas no DuckDB: `raw`, `staging`, `intermediate`, `marts`, `audit` (via `+schema` e macro `generate_schema_name` que usa o nome puro).
- **Sources**: `meta.external_location` com `read_csv('<caminho>/{name}.csv', header=true, all_varchar=true)`. Toda conversão de tipo acontece no staging com `try_cast`; valor que não converte vira nulo e é tratado (ex.: `DATA_INVALIDA`).
- **Staging** só renomeia, tipa, padroniza e deduplica. **Nada de join** no staging. Regras de negócio e joins ficam no intermediate.
- **SQL**: CTEs nomeadas (`importacao` → `transformacao` → `final`), `select` explícito no `final` (sem `select *`), palavras-chave em minúsculas, uma coluna por linha.
- **Contratos dbt** (`contract: {enforced: true}`) em todos os modelos de `marts`, com `data_type` declarado por coluna.
- Python: type hints, funções pequenas por entidade, `ruff check` sem erros, `logging` em vez de `print`, nenhum acesso à internet.

---

## 6. Backlog

Ordem de execução de cima para baixo. Cada item só é dado como pronto quando **todos** os critérios de aceite forem verificados com a saída real dos comandos.

### Fase 0 — Fundação

**B01. Esqueleto do repositório.** Criar a estrutura da §5.2, `.gitignore`, `requirements.txt` com as versões instaladas (Faker, pandas, duckdb, dbt-core, dbt-duckdb, pytest, ruff).
- Aceite: árvore igual à §5.2; `make help` lista os alvos com uma linha de descrição cada.

**B02. Projeto dbt configurado.** `dbt_project.yml`, `profiles.yml` (DuckDB em `warehouse/vida_plena.duckdb`), schemas por camada, macro `generate_schema_name`.
- Aceite: `make dbt-debug` (ou `dbt debug`) termina com "All checks passed!".

### Fase 1 — Gerador de dados

**B03. Referências.** Planos (8), tabela de preços (240 linhas, 3 vigências), empresas, prestadores, procedimentos TUSS fictícios.
- Aceite: os CSVs existem com as colunas da §2.1; teste pytest confirma R07 (RN 63) para cada plano e vigência; todo CNPJ/CPF gerado tem 14/11 dígitos depois de limpo.

**B04. Cadastro.** Contratos, beneficiários (titulares e dependentes) e movimentações de plano seguindo R01, R03, R05 e as cardinalidades da §2.2.
- Aceite: pytest confirma que dependentes válidos têm o mesmo contrato e plano do titular, que adesões caem no dia 1 e cancelamentos no último dia do mês, e que ~8% (±3 p.p.) mudam de plano.

**B05. Assistencial.** Guias e itens com glosas (motivos do seed), pagamentos (R10, R11) e utilização calibrada por idade e sexo.
- Aceite: volumes dentro das faixas da §3; sinistralidade geral calculada no próprio gerador entre 70% e 90%; nenhum item válido viola R10/R11 antes da injeção de casos de borda.

**B06. Financeiro.** Mensalidades por R08, com pagamentos em dia, atrasados, parciais, duplicados e não pagos (E19, E20).
- Aceite: 1 mensalidade por beneficiário ativo por competência (antes da injeção); `valor_emitido` bate com a tabela de preços.

**B07. Casos de borda e manifestos.** Injeção de E01–E20 e escrita de `casos_borda_esperados.csv` e `controle_carteira_esperada.csv`.
- Aceite: cada caso da §2.4 aparece com quantidade > 0 no manifesto; `make verificar-reprodutibilidade` gera os dados duas vezes com seed 42 e os `sha256` de todos os CSVs são idênticos; gerador termina em < 60 s; `ruff check gerador tests_gerador` sem erros; `pytest` verde.

### Fase 2 — Raw e staging

**B08. Sources e seeds.** `_sources.yml` com as 13 tabelas (descrição de cada uma) e os 4 seeds com `_seeds.yml`.
- Aceite: `dbt seed` carrega os 4 seeds; `dbt run -s staging` lê todas as sources; `seed_faixas_etarias_rn63` tem 11 linhas.

**B09. Modelos de staging.** Um `stg_` por source: renomear, `try_cast`, padronização (E17) e deduplicação (E01–E03).
- Aceite: `unique` + `not_null` na chave natural de cada `stg_`; `accepted_values` em sexo, UF (27), tipo_vinculo, tipo_contratacao, segmentacao, tipo_guia, grupo TUSS, status_item; nenhum `select *` no `final`.

**B10. Unit tests do staging** (recurso `unit_tests` do dbt ≥ 1.8).
- Aceite: ao menos 2 unit tests verdes: (a) deduplicação mantém a linha de `data_atualizacao` mais recente; (b) padronização de sexo (`m`, `Masculino`, `fem` → `M`/`F`) e UF (`' am '` → `AM`).

### Fase 3 — Intermediate

**B11. `int_beneficiarios__vigencia`.** Calcula `data_fim_efetiva` (R03), separa órfãos (E05) e registra ajustes (E04).
- Aceite: nenhum dependente com `data_fim_efetiva` maior que a do titular (teste singular `assert_dependente_nao_sobrevive_ao_titular`).

**B12. `int_beneficiarios__historico_plano` (SCD 2).** Intervalos `valido_de`/`valido_ate` a partir das movimentações.
- Aceite: teste genérico customizado `vigencias_sem_sobreposicao` e `uma_versao_atual` passam; cada beneficiário válido tem ≥ 1 versão; nº de versões = nº de movimentações válidas.

**B13. Macro `faixa_etaria` + unit test.** Idade completa na data do evento → código da faixa RN 63.
- Aceite: unit test verde cobrindo as fronteiras 18/19, 58/59, aniversário no próprio dia do evento, 29 de fevereiro e data de nascimento nula (`NAO_INFORMADA`).

**B14. `int_utilizacao__validada`.** Junta guia + item, aplica R10–R15, classifica cada linha como válida ou rejeitada (com motivo) e calcula as flags E07–E09, E15, E16. Liga *point-in-time* ao plano vigente (R04).
- Aceite: unit test do *point-in-time* (atendimento um dia antes e no dia da mudança de plano cai em versões diferentes); toda linha tem exatamente um destino (válida xor rejeitada).

**B15. `int_mensalidades__validada`.** Aplica R08, R09, E06, E19, E20.
- Aceite: toda linha tem exatamente um destino; `dias_atraso` nunca negativo.

**B16. `int_carteira__beneficiario_mes`.** Expande cada beneficiário válido nos meses em que está ativo (R02), com plano do mês.
- Aceite: chave `id_beneficiario + competencia` única; nenhuma competência fora de jan/2024–dez/2025.

### Fase 4 — Marts e auditoria

**B17. `dim_tempo`.** 2023-01-01 a 2026-12-31 com feriados do seed.
- Aceite: 1.461 linhas; `data_sk` único e não nulo; `fl_feriado_nacional` verdadeiro em 2025-12-25.

**B18. Dimensões tipo 1 e 0.** `dim_plano`, `dim_contrato`, `dim_prestador`, `dim_procedimento`, `dim_faixa_etaria`, com membro `-1` onde a §4.3 manda.
- Aceite: `unique` + `not_null` em todas as `_sk` e chaves naturais (exceto o membro `-1`); contrato enforced; descrições em todas as colunas.

**B19. `dim_beneficiario` (SCD 2).** Cadastro + histórico de plano; `cpf_mascarado` (o CPF completo não chega ao mart).
- Aceite: `unique` em `beneficiario_sk`; `uma_versao_atual` por `id_beneficiario`; `vigencias_sem_sobreposicao`; nenhuma coluna `cpf` sem máscara em `marts`.

**B20. `fct_utilizacao`.**
- Aceite: `relationships` de **todas** as `_sk` para suas dimensões (e das datas para `dim_tempo`); `unique` em `utilizacao_sk`; `valor_entre` (0 a 1.000.000) nos valores; teste singular R10 (glosa ≤ apresentado) e R11 (pago = aprovado quando `PAGO`) com severidade `error`.

**B21. `fct_mensalidades`.**
- Aceite: `relationships` completas; `unique` em `id_beneficiario + competencia_sk` (teste singular); `valor_em_aberto ≥ 0`.

**B22. `fct_carteira_mensal`.**
- Aceite: `relationships` completas; teste singular `assert_dependente_ativo_tem_titular_ativo` retorna 0 linhas; soma de `valor_despesa_assistencial` = soma de `valor_aprovado` de `fct_utilizacao` dentro da vigência (tolerância R$ 1,00).

**B23. `agg_sinistralidade_mensal`.**
- Aceite: soma de receita e de despesa do agregado = soma dos fatos (teste singular); teste `valor_entre`: sinistralidade geral **por mês** entre 0,40 e 1,30 (`error`); por plano × mês com ≥ 100 vidas entre 0 e 3 (`warn`).

**B24. Auditoria.** `audit_registros_rejeitados` (fonte, chave, motivo, data_carga) e `audit_ajustes`.
- Aceite: `accepted_values` em `motivo` com a lista da §2.4.

**B25. Testes de reconciliação** (singulares, severidade `error`):
- `assert_carteira_bate_com_controle`: ativos, entradas e saídas por competência em `fct_carteira_mensal` = `controle_carteira_esperada` (diferença 0). Inclui **dez/2025**.
- `assert_rejeitados_batem_com_manifesto`: contagem por fonte e motivo em `audit_registros_rejeitados` + `audit_ajustes` = `casos_borda_esperados`.
- `assert_pagamentos_indevidos_batem_com_manifesto`: nº de guias com `fl_pagamento_indevido` = soma de E08 + E09 indevidos.
- `assert_precos_respeitam_rn63`: R07 sobre `stg_origem__tabela_precos`.
- Aceite: todos verdes no `dbt build`.

### Fase 5 — Consumo, documentação e empacotamento

**B26. Análises Q01–Q12.** Um arquivo em `analyses/` por pergunta, usando `ref()`.
- Aceite: `dbt compile` gera as 12; `scripts/responder_perguntas.py` executa as SQL compiladas no DuckDB e escreve `docs/resultados.md` com uma tabela de resultado por pergunta (≤ 15 linhas cada).

**B27. Documentação dbt.** Descrição em todo modelo e em toda coluna de `marts` e `audit`; `doc` blocks para as regras R01–R15 e para as fórmulas de sinistralidade, per capita e inadimplência.
- Aceite: `scripts/checar_documentacao.py` (lê `target/manifest.json`) termina com código 0; `dbt docs generate` sem erros.

**B28. Execução única e Docker.** Alvos do Makefile: `help`, `instalar` (só documenta, não roda aqui), `gerar`, `dbt-build`, `analises`, `docs`, `lint`, `testar-gerador`, `verificar-reprodutibilidade`, `limpar`, **`all`** (= limpar → gerar → dbt seed/build → análises → docs). `Dockerfile` baseado em `python:3.13-slim` que roda `make all`.
- Aceite: `make limpar && make all` termina com código 0 em < 3 min, a partir de uma pasta sem `data/raw`, `warehouse` nem `target`; o resumo do `dbt build` mostra `ERROR=0` e o número de testes.

**B29. README de portfólio** (conteúdo na §7).
- Aceite: todos os itens da §7 presentes; os números citados no README são os de `docs/resultados.md` da última execução.

**B30. Registro do engenheiro** em `docs/entrega.md`: o que foi feito, comandos, saída resumida de `make all` (contagem de modelos/testes/PASS/WARN/ERROR), desvios do plano com justificativa.
- Aceite: arquivo existe e cada desvio do plano está listado.

Fora do escopo desta versão (próximos passos no README): DAG de Airflow orquestrando `make` por etapa, carga incremental de `fct_utilizacao`, versão em BigQuery/GCP, painel Power BI sobre `agg_sinistralidade_mensal`, IBNR (sinistros ocorridos e não avisados).

---

## 7. Definição de pronto

O projeto só está **pronto** quando tudo abaixo for verdade, verificado numa execução do zero (`make limpar && make all`):

1. **Pipeline**: `make all` termina com código 0; `dbt build` com `ERROR=0` (warnings permitidos só nos testes marcados `warn` na §6 e explicados no README).
2. **Testes dbt**:
   - genéricos: `unique` + `not_null` em todas as chaves de dimensão e de fato; `relationships` de todo fato para todas as suas dimensões; `accepted_values` em todos os domínios da §2.1;
   - genéricos customizados (em `tests/generic/`): `valor_entre`, `vigencias_sem_sobreposicao`, `uma_versao_atual`;
   - singulares: R10, R11, dependente × titular, unicidade de `fct_mensalidades` e `fct_carteira_mensal`, RN 63, reconciliações da B25, agregado × fatos, sinistralidade em faixa;
   - unit tests: dedupe, padronização, faixa etária e *point-in-time* (≥ 4 no total);
   - total esperado: **≥ 80 testes**.
3. **Testes do gerador**: `pytest` verde; `ruff check` sem erros; reprodutibilidade por `sha256` comprovada.
4. **Documentação dbt**: 100% dos modelos com descrição; 100% das colunas de `marts`/`audit` com descrição; `dbt docs generate` sem erros; regras e fórmulas em `doc` blocks.
5. **README de portfólio** (em português, voltado a recrutador), com:
   - problema de negócio em 1 parágrafo e as 12 perguntas;
   - diagrama de arquitetura e diagrama do modelo em estrela (Mermaid);
   - grão de cada fato e tipo de SCD de cada dimensão em tabela;
   - como rodar (pré-requisitos, `make all`, `docker build/run`, onde fica o `.duckdb`, como abrir com o CLI do DuckDB);
   - decisões técnicas e trade-offs (DuckDB local × BigQuery; SCD 2 por vigência × `dbt snapshot`; faixa etária no fato; membro desconhecido × rejeição; regime de competência na sinistralidade; dados fictícios e casos de borda injetados com manifesto);
   - estratégia de qualidade de dados (tabela dos casos E01–E20 com o tratamento e o teste que os cobre);
   - as 12 perguntas respondidas, cada uma com a consulta SQL e o resultado (copiados de `docs/resultados.md`) e 1 frase de leitura de negócio;
   - números da execução (linhas por tabela, nº de testes, tempo total);
   - próximos passos e aviso de que todos os dados são fictícios.
6. **Script único**: `make all` reproduz tudo do zero, sem internet e sem intervenção manual.
7. **Registros**: `docs/entrega.md` (engenheiro) preenchido; `docs/revisao.md` (revisor) sem achados **bloqueantes** em aberto.
8. **Higiene**: nada de dados gerados, `.duckdb`, `target/` ou `logs/` versionados; nenhum CPF completo fora do staging; nenhum `select *` no CTE final dos modelos.

O gerente confere a entrega contra este plano e emite **APROVADO** ou **REPROVADO** com a lista do que falta.
