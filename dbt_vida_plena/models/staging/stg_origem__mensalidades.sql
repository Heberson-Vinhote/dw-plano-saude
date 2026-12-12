with importacao as (
    select * from {{ source('origem', 'mensalidades') }}
),

transformacao as (
    select
        upper(trim(id_mensalidade)) as id_mensalidade,
        upper(trim(id_fatura)) as id_fatura,
        upper(trim(id_contrato)) as id_contrato,
        upper(trim(id_beneficiario)) as id_beneficiario,
        trim(competencia) as competencia,
        try_cast(trim(competencia) || '-01' as date) as data_competencia,
        try_cast(data_emissao as date) as data_emissao,
        try_cast(data_vencimento as date) as data_vencimento,
        try_cast(valor_emitido as decimal(14, 2)) as valor_emitido,
        try_cast(data_pagamento as date) as data_pagamento,
        coalesce(try_cast(valor_pago as decimal(14, 2)), 0) as valor_pago
    from importacao
),

final as (
    select
        id_mensalidade,
        id_fatura,
        id_contrato,
        id_beneficiario,
        competencia,
        data_competencia,
        data_emissao,
        data_vencimento,
        valor_emitido,
        data_pagamento,
        valor_pago
    from transformacao
)

select * from final
