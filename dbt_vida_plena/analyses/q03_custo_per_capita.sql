-- Q03. Qual o custo per capita mensal por plano e por tipo de contratação (2024–2025)?
-- Per capita = Σ despesa assistencial ÷ Σ vidas-mês (linhas da fct_carteira_mensal).
with vidas as (
    select
        plano_sk,
        sum(qtd_vidas) as vidas_mes
    from {{ ref('fct_carteira_mensal') }}
    group by plano_sk
),

despesa as (
    select
        plano_sk,
        sum(valor_aprovado) as despesa
    from {{ ref('fct_utilizacao') }}
    group by plano_sk
),

por_plano as (
    select
        p.tipo_contratacao,
        p.cod_plano,
        p.segmentacao,
        coalesce(v.vidas_mes, 0) as vidas_mes,
        coalesce(d.despesa, 0) as despesa
    from {{ ref('dim_plano') }} as p
    left join vidas as v
        on p.plano_sk = v.plano_sk
    left join despesa as d
        on p.plano_sk = d.plano_sk
)

select
    coalesce(tipo_contratacao, 'TOTAL') as tipo_contratacao,
    coalesce(cod_plano, '(subtotal)') as cod_plano,
    sum(vidas_mes) as vidas_mes,
    round(sum(despesa), 2) as despesa,
    round(sum(despesa) / nullif(sum(vidas_mes), 0), 2) as custo_per_capita_mes
from por_plano
group by grouping sets ((tipo_contratacao, cod_plano), (tipo_contratacao), ())
order by tipo_contratacao is null, tipo_contratacao, cod_plano is null, cod_plano
