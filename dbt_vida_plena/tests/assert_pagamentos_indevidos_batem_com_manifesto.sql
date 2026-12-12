-- B25: guias pagas indevidamente (R13/R14) = E08 + E09 não glosados do manifesto.
with observado as (
    select count(distinct numero_guia) as qtd_observada
    from {{ ref('fct_utilizacao') }}
    where fl_pagamento_indevido
),

esperado as (
    select sum(qtd_esperada) as qtd_esperada
    from {{ ref('stg_controle__casos_borda_esperados') }}
    where motivo in ('ATENDIMENTO_FORA_VIGENCIA_PAGO_INDEVIDAMENTE', 'SEM_COBERTURA_PAGO_INDEVIDAMENTE')
)

select
    e.qtd_esperada,
    o.qtd_observada
from esperado as e
cross join observado as o
where e.qtd_esperada <> o.qtd_observada
