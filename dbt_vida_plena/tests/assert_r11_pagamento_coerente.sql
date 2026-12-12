-- R11: item PAGO tem valor_pago = valor_aprovado (tolerância R$ 0,01) e pagamento depois da apresentação;
-- item A_PAGAR tem valor_pago = 0 e data de pagamento nula.
{{ config(severity = 'error') }}

with itens as (
    select
        f.numero_guia,
        f.seq_item,
        f.status_item,
        f.valor_aprovado,
        f.valor_pago,
        f.data_apresentacao_sk,
        f.data_pagamento_sk
    from {{ ref('fct_utilizacao') }} as f
)

select
    numero_guia,
    seq_item,
    status_item,
    valor_aprovado,
    valor_pago
from itens
where (
        status_item = 'PAGO'
        and (
            abs(valor_pago - valor_aprovado) > 0.01
            or data_pagamento_sk is null
            or data_pagamento_sk < data_apresentacao_sk
        )
    )
    or (
        status_item = 'A_PAGAR'
        and (valor_pago <> 0 or data_pagamento_sk is not null)
    )
