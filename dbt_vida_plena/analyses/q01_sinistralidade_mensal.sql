-- Q01. Qual a sinistralidade mensal da operadora e de cada plano em 2024 e 2025?
-- Sinistralidade = Σ despesa assistencial ÷ Σ receita emitida (recalculada a partir das somas).
-- Uma linha por plano + a operadora; também mostra o pior e o melhor mês de 2025.
with base as (
    select
        cod_plano,
        competencia,
        cast(left(competencia, 4) as integer) as ano,
        sum(receita_emitida) as receita,
        sum(despesa_assistencial) as despesa
    from {{ ref('agg_sinistralidade_mensal') }}
    group by cod_plano, competencia
),

com_total as (
    select cod_plano, competencia, ano, receita, despesa from base
    union all
    select 'OPERADORA' as cod_plano, competencia, ano, sum(receita), sum(despesa)
    from base
    group by competencia, ano
),

mensal as (
    select
        cod_plano,
        competencia,
        ano,
        receita,
        despesa,
        despesa / nullif(receita, 0) as sinistralidade
    from com_total
)

select
    cod_plano,
    round(100 * sum(despesa) filter (where ano = 2024) / sum(receita) filter (where ano = 2024), 1) as sinistralidade_2024_pct,
    round(100 * sum(despesa) filter (where ano = 2025) / sum(receita) filter (where ano = 2025), 1) as sinistralidade_2025_pct,
    round(100 * min(sinistralidade) filter (where ano = 2025), 1) as menor_mes_2025_pct,
    round(100 * max(sinistralidade) filter (where ano = 2025), 1) as maior_mes_2025_pct,
    round(sum(receita) filter (where ano = 2025), 2) as receita_2025,
    round(sum(despesa) filter (where ano = 2025), 2) as despesa_2025
from mensal
group by cod_plano
order by cod_plano = 'OPERADORA' desc, cod_plano
