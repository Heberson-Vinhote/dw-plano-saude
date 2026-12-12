{#-
    Fato transacional de utilização. Grão: uma linha por item de guia válido
    (um procedimento cobrado em uma guia), identificado por numero_guia + seq_item.
-#}
with itens as (
    select * from {{ ref('int_utilizacao__validada') }}
    where fl_valido
),

contratos as (
    select contrato_sk, id_contrato from {{ ref('dim_contrato') }}
),

final as (
    select
        {{ gerar_sk(['i.numero_guia', 'i.seq_item']) }} as utilizacao_sk,
        i.beneficiario_sk,
        {{ gerar_sk(['i.cod_plano']) }} as plano_sk,
        coalesce(c.contrato_sk, '-1') as contrato_sk,
        case when i.fl_prestador_desconhecido then '-1' else {{ gerar_sk(['i.id_prestador']) }} end as prestador_sk,
        case when i.fl_procedimento_desconhecido then '-1' else {{ gerar_sk(['i.cod_tuss']) }} end as procedimento_sk,
        {{ gerar_sk(['i.codigo_faixa']) }} as faixa_etaria_sk,
        {{ data_sk('i.data_atendimento') }} as data_atendimento_sk,
        {{ data_sk('i.data_apresentacao') }} as data_apresentacao_sk,
        {{ data_sk('i.data_pagamento') }} as data_pagamento_sk,
        i.numero_guia,
        i.seq_item,
        i.id_beneficiario,
        i.tipo_guia,
        i.carater_atendimento,
        i.motivo_glosa,
        i.status_item,
        i.quantidade,
        cast(i.valor_apresentado as decimal(14, 2)) as valor_apresentado,
        cast(i.valor_glosado as decimal(14, 2)) as valor_glosado,
        cast(i.valor_aprovado as decimal(14, 2)) as valor_aprovado,
        cast(i.valor_pago as decimal(14, 2)) as valor_pago,
        cast(i.valor_apresentado / i.quantidade as decimal(14, 2)) as valor_unitario_apresentado,
        cast(date_diff('day', i.data_apresentacao, i.data_pagamento) as integer) as dias_ate_pagamento,
        i.fl_atendimento_fora_vigencia,
        i.fl_sem_cobertura,
        i.fl_pagamento_indevido,
        i.fl_prestador_descredenciado,
        i.fl_prestador_desconhecido,
        i.fl_procedimento_desconhecido
    from itens as i
    left join contratos as c
        on i.id_contrato = c.id_contrato
)

select * from final
