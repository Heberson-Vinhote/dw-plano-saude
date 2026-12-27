{# Blocos de documentação reutilizados nas descrições dos modelos (B27). #}

{% docs regra_r01 %}
**R01.** **Movimentação cadastral mensal**: adesão e mudança de plano valem a partir do **dia 1** do mês; cancelamento vale no **último dia** do mês. Assim, um beneficiário está ativo no mês inteiro ou não está.
{% enddocs %}

{% docs regra_r02 %}
**R02.** **Ativo na competência M**: `data_adesao ≤ primeiro dia de M` e (`data_fim_efetiva` nula ou `≥ último dia de M`).
{% enddocs %}

{% docs regra_r03 %}
**R03.** **`data_fim_efetiva` do dependente** = menor valor entre a própria `data_cancelamento` e a `data_cancelamento` do titular. Dependente nunca fica ativo sem titular ativo.
{% enddocs %}

{% docs regra_r04 %}
**R04.** **Plano do beneficiário na data D** = plano da movimentação com maior `data_inicio_vigencia ≤ D`. Fatos ligam-se à versão da dimensão vigente na data do evento (*point-in-time*). Evento antes da adesão liga-se à primeira versão; evento depois do fim efetivo, à última.
{% enddocs %}

{% docs regra_r05 %}
**R05.** **Plano compatível com o contrato**: `planos.tipo_contratacao = contratos.tipo_contratacao`.
{% enddocs %}

{% docs regra_r06 %}
**R06.** **Faixa etária RN 63** (10 faixas: 0–18, 19–23, 24–28, 29–33, 34–38, 39–43, 44–48, 49–53, 54–58, 59+), calculada pela **idade completa na data do evento** (atendimento; último dia da competência para carteira e mensalidade). Data de nascimento nula → faixa `NAO_INFORMADA`.
{% enddocs %}

{% docs regra_r07 %}
**R07.** **Tabela de preços (RN 63)**: preço da 10ª faixa ≤ 6 × preço da 1ª; variação acumulada entre a 7ª e a 10ª ≤ variação acumulada entre a 1ª e a 7ª.
{% enddocs %}

{% docs regra_r08 %}
**R08.** **Mensalidade**: `valor_emitido` = preço do plano vigente para a faixa etária do beneficiário na competência (tolerância R$ 0,01). Vencimento no dia 10 da competência.
{% enddocs %}

{% docs regra_r09 %}
**R09.** **Inadimplente**: mensalidade cujo `valor_pago` < `valor_emitido` e que, 30 dias após o vencimento, continua sem pagamento integral (`data_pagamento` nula ou `> data_vencimento + 30`). Avaliado na data de corte (31/01/2026); todas as competências do período já completaram 30 dias.
{% enddocs %}

{% docs regra_r10 %}
**R10.** **Item de guia**: `0 ≤ valor_glosado ≤ valor_apresentado`; `valor_apresentado > 0`; `quantidade ≥ 1`. `valor_aprovado = valor_apresentado − valor_glosado`.
{% enddocs %}

{% docs regra_r11 %}
**R11.** **Pagamento**: se `status_item = PAGO`, `valor_pago = valor_aprovado` (tolerância R$ 0,01) e `data_pagamento ≥ data_apresentacao`; se `A_PAGAR`, `valor_pago = 0` e `data_pagamento` nula.
{% enddocs %}

{% docs regra_r12 %}
**R12.** **Datas da guia**: `data_atendimento` dentro do período (2024-01-01 a 2025-12-31); `data_atendimento ≤ data_apresentacao ≤ 31/01/2026`; internação tem `data_alta ≥ data_atendimento`.
{% enddocs %}

{% docs regra_r13 %}
**R13.** **Atendimento fora da vigência** (antes da adesão ou depois do fim efetivo) deve ter **glosa total** com motivo `BENEFICIARIO_INATIVO`. Se não tiver, é **pagamento indevido**.
{% enddocs %}

{% docs regra_r14 %}
**R14.** **Plano ambulatorial não cobre internação**: item do grupo `INTERNACAO` ou `CIRURGIA` em guia de internação de beneficiário com plano `AMBULATORIAL` deve ter glosa total com motivo `SEM_COBERTURA`. Se não tiver, é **pagamento indevido**.
{% enddocs %}

{% docs regra_r15 %}
**R15.** **Chave desconhecida em dimensão de apoio** (prestador ou procedimento inexistente) não descarta o fato: o item aponta para o **membro desconhecido** (`'-1'`, "Não informado"). Beneficiário inexistente **descarta** o registro (não há a quem atribuir o custo).
{% enddocs %}

{% docs decisao_scd2 %}
**SCD tipo 2 por vigência, não por `dbt snapshot`.** A origem já traz o histórico de plano em `movimentacoes_plano`
(uma linha por mudança, com `data_inicio_vigencia`). Cada movimentação válida vira uma versão: `valido_de` = início
da vigência e `valido_ate` = véspera do início da versão seguinte (ou 9999-12-31 na versão aberta). Um snapshot só
captaria mudanças a partir da primeira execução, perdendo os dois anos de histórico. Os fatos ligam-se à versão
vigente na data do evento (*point-in-time*, R04); evento anterior à primeira versão liga-se à versão 1. O teste
`assert_fatos_ligam_versao_vigente_do_beneficiario` confere isso nos três fatos.
{% enddocs %}

{% docs formula_sinistralidade %}
**Sinistralidade** = Σ despesa assistencial (valor aprovado dos itens atendidos na competência) ÷ Σ receita de
contraprestações emitidas na competência. É uma razão: para qualquer recorte, some numerador e denominador e só
depois divida — nunca some ou tire média de sinistralidades já calculadas.
{% enddocs %}

{% docs formula_per_capita %}
**Custo per capita** = Σ despesa assistencial ÷ Σ vidas-mês. Vidas-mês = soma de `qtd_vidas` da
`fct_carteira_mensal` ao longo dos meses do recorte (exposição). Para um único mês, vidas-mês = vidas ativas.
{% enddocs %}

{% docs formula_inadimplencia %}
**Taxa de inadimplência** = Σ `valor_em_aberto` das mensalidades com `fl_inadimplente` ÷ Σ `valor_emitido` das
mensalidades da competência, avaliada na data de corte (31/01/2026).
{% enddocs %}

{% docs formula_despesa %}
**Despesa assistencial** = Σ `valor_aprovado` (apresentado − glosado) dos itens válidos, pela competência do
**atendimento** (regime de competência), independentemente de já estarem pagos.
{% enddocs %}
