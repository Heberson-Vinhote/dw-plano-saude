{#- Itens das guias. E02: itens duplicados exatos (mesma guia + seq_item) ficam com uma linha. -#}
with importacao as (
    select * from {{ source('origem', 'guia_itens') }}
),

transformacao as (
    select
        upper(trim(numero_guia)) as numero_guia,
        try_cast(seq_item as integer) as seq_item,
        trim(cod_tuss) as cod_tuss,
        try_cast(quantidade as integer) as quantidade,
        try_cast(valor_apresentado as decimal(14, 2)) as valor_apresentado,
        try_cast(valor_glosado as decimal(14, 2)) as valor_glosado,
        nullif(upper(trim(motivo_glosa)), '') as motivo_glosa,
        upper(trim(status_item)) as status_item,
        try_cast(data_pagamento as date) as data_pagamento,
        try_cast(valor_pago as decimal(14, 2)) as valor_pago
    from importacao
),

deduplicado as (
    select
        *,
        count(*) over (partition by numero_guia, seq_item) as qtd_linhas_origem
    from transformacao
    qualify row_number() over (
        partition by numero_guia, seq_item
        order by valor_apresentado, cod_tuss
    ) = 1
),

final as (
    select
        numero_guia,
        seq_item,
        numero_guia || '-' || lpad(cast(seq_item as varchar), 3, '0') as chave_item,
        cod_tuss,
        quantidade,
        valor_apresentado,
        valor_glosado,
        motivo_glosa,
        status_item,
        data_pagamento,
        valor_pago,
        cast(qtd_linhas_origem as integer) as qtd_linhas_origem
    from deduplicado
)

select * from final
