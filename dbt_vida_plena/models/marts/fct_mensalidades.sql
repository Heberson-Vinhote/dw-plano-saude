{#- Fato transacional de mensalidades. Grão: uma linha por mensalidade válida de um beneficiário em uma competência. -#}
with mensalidades as (
    select * from {{ ref('int_mensalidades__validada') }}
    where fl_valida
),

contratos as (
    select contrato_sk, id_contrato from {{ ref('dim_contrato') }}
),

final as (
    select
        {{ gerar_sk(['m.id_mensalidade']) }} as mensalidade_sk,
        m.beneficiario_sk,
        {{ gerar_sk(['m.cod_plano']) }} as plano_sk,
        coalesce(c.contrato_sk, '-1') as contrato_sk,
        {{ gerar_sk(['m.codigo_faixa']) }} as faixa_etaria_sk,
        {{ data_sk('m.data_competencia') }} as competencia_sk,
        {{ data_sk('m.data_vencimento') }} as data_vencimento_sk,
        {{ data_sk('m.data_pagamento') }} as data_pagamento_sk,
        m.id_mensalidade,
        m.id_fatura,
        m.id_beneficiario,
        cast(m.valor_emitido as decimal(14, 2)) as valor_emitido,
        cast(m.valor_pago as decimal(14, 2)) as valor_pago,
        cast(m.valor_em_aberto as decimal(14, 2)) as valor_em_aberto,
        m.dias_atraso,
        m.fl_pago,
        m.fl_pago_com_atraso,
        m.fl_inadimplente,
        m.fl_pago_a_maior
    from mensalidades as m
    left join contratos as c
        on m.id_contrato_vigente = c.id_contrato
)

select * from final
