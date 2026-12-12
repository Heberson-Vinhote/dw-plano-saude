-- Q12. Qual a qualidade dos dados de origem?
-- % de registros rejeitados por fonte e motivo (sobre as linhas da origem) e
-- número e valor dos pagamentos indevidos (R13/R14) que chegaram a ser pagos.
with linhas_origem as (
    select 'beneficiarios' as fonte, count(*) as qtd_origem from {{ source('origem', 'beneficiarios') }}
    union all
    select 'movimentacoes_plano', count(*) from {{ source('origem', 'movimentacoes_plano') }}
    union all
    select 'guias', count(*) from {{ source('origem', 'guias') }}
    union all
    select 'guia_itens', count(*) from {{ source('origem', 'guia_itens') }}
    union all
    select 'mensalidades', count(*) from {{ source('origem', 'mensalidades') }}
),

rejeitados as (
    select
        fonte,
        motivo,
        count(*) as qtd
    from {{ ref('audit_registros_rejeitados') }}
    group by fonte, motivo
),

indevidos as (
    select
        'fct_utilizacao' as fonte,
        'PAGAMENTO_INDEVIDO (guias)' as motivo,
        count(distinct numero_guia) as qtd,
        sum(valor_pago) as valor
    from {{ ref('fct_utilizacao') }}
    where fl_pagamento_indevido
)

select
    r.fonte,
    r.motivo,
    r.qtd,
    o.qtd_origem,
    round(100.0 * r.qtd / o.qtd_origem, 3) as pct_da_origem,
    cast(null as decimal(14, 2)) as valor_pago_indevido
from rejeitados as r
inner join linhas_origem as o
    on r.fonte = o.fonte
union all
select
    i.fonte,
    i.motivo,
    i.qtd,
    o.qtd_origem,
    round(100.0 * i.qtd / o.qtd_origem, 3),
    round(i.valor, 2)
from indevidos as i
cross join (select qtd_origem from linhas_origem where fonte = 'guias') as o
-- Desempate pelo motivo: sem ele, motivos com a mesma quantidade trocam de ordem entre execuções.
order by 1, 3 desc, 2
